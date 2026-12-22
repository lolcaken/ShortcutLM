"""Pinned local teachers. Batched causal forward and left-aligned KV decoding."""

import os, time, json, sys, hashlib
from pathlib import Path
import torch as t
import torch.nn.functional as F
from v56.fetch import teachers, fetch, root
from v56.teacher import Teacher

P = Path("p4")
B = Path("benchmarks/p4")
C = Path(".cache/p4")
C.mkdir(exist_ok=True, parents=True)
B.mkdir(exist_ok=True, parents=True)
sources = json.loads((P / "sources.json").read_text())
teachers[:] = sources[:3]
t.set_num_threads(2)


class Talk(Teacher):
    def prompt(self, q):
        body = "<|im_start|>system\nYou are ShortcutLM. Give one short, simple English answer. Say if you do not know.<|im_end|>\n"
        return self.encode(
            body
            + "<|im_start|>user\n"
            + q.replace(" next ", "\nFollow-up: ")
            + "<|im_end|>\n<|im_start|>assistant\n"
        )

    @t.no_grad()
    def forward(self, ids, offset=0, cache=None):
        cfg = self.cfg
        x = self.emb[ids].float()
        b, l, _ = x.shape
        h = cfg["num_attention_heads"]
        r = cfg["num_key_value_heads"]
        d = x.size(-1) // h
        angles = t.outer(
            t.arange(offset, offset + l),
            cfg["rope_theta"] ** (-t.arange(0, d, 2).float() / d),
        ).repeat(1, 2)
        c, s = angles.cos(), angles.sin()

        def rot(z):
            lo, hi = z.chunk(2, -1)
            return z * c + t.cat([-hi, lo], -1) * s

        def norm(z, key):
            return (
                z
                * t.rsqrt(z.square().mean(-1, True) + cfg["rms_norm_eps"])
                * self.state[key + ".weight"].float()
            )

        for j in range(cfg["num_hidden_layers"]):
            pre = f"model.layers.{j}."

            def linear(z, key):
                a = self.state.get(pre + key + ".bias")
                return F.linear(
                    z,
                    self.state[pre + key + ".weight"].float(),
                    a.float() if a is not None else None,
                )

            y = norm(x, pre + "input_layernorm")

            def proj(k):
                return (
                    linear(y, "self_attn." + k + "_proj")
                    .view(b, l, -1, d)
                    .transpose(1, 2)
                )

            q, k, v = rot(proj("q")), rot(proj("k")), proj("v")
            if offset:
                k = t.cat([cache[j][0], k], 2)
                v = t.cat([cache[j][1], v], 2)
            if cache is not None:
                cache[j] = (k, v)
            z = F.scaled_dot_product_attention(
                q,
                k.repeat_interleave(h // r, 1),
                v.repeat_interleave(h // r, 1),
                is_causal=not offset,
            )
            x = x + linear(z.transpose(1, 2).reshape(b, l, -1), "self_attn.o_proj")
            y = norm(x, pre + "post_attention_layernorm")
            x = x + linear(
                F.silu(linear(y, "mlp.gate_proj")) * linear(y, "mlp.up_proj"),
                "mlp.down_proj",
            )
        return norm(x, "model.norm")

    def generate(self, qs, limit=24):
        # All examples in a group start decode at the shortest common length.
        prompts = [self.prompt(q) for q in qs]
        k = min(map(len, prompts))
        ids = t.tensor([p[:k] for p in prompts])
        cache = {}
        out = [[] for q in qs]
        done = [False] * len(qs)
        eos = self.cfg["eos_token_id"]
        offset = 0
        for pos in range(k, max(map(len, prompts)) + limit):
            z = self.forward(ids, offset, cache)[:, -1]
            pred = (z @ self.emb.float().T).argmax(-1).tolist()
            ids = []
            offset = pos
            for i, p in enumerate(prompts):
                w = p[pos] if pos < len(p) else pred[i]
                ids.append([w])
                if pos >= len(p) and not done[i]:
                    if w == eos:
                        done[i] = True
                    else:
                        out[i].append(w)
                    if len(out[i]) == limit:
                        done[i] = True
            if all(done):
                break
            ids = t.tensor(ids)
        return [self.tok.decode(v).strip() for v in out]


def check(i):
    m = Talk(i)
    rows = [s.split("|") for s in Path("v56/calibration.txt").read_text().splitlines()]
    z = m.prompt("hi")
    assert t.allclose(m.hidden([z]), m.forward(t.tensor([z]))[:, -1], atol=1e-4)
    cache = {}
    m.forward(t.tensor([z[:-1]]), 0, cache)
    assert t.allclose(
        m.forward(t.tensor([z[-1:]]), len(z) - 1, cache)[:, -1],
        m.hidden([z]),
        atol=0.002,
    )
    start = time.monotonic()
    ok = 0
    for j in range(0, len(rows), 4):
        q, a = zip(*rows[j : j + 4])
        ok += int((m.scores(q, a).argmax(-1) == t.arange(len(a))).sum())
    print(i, ok, flush=True)
    result = dict(
        model=m.name, ranking=ok, total=len(rows), seconds=time.monotonic() - start
    )
    (B / f"calibration{i}.json").write_text(json.dumps(result, indent=2) + "\n")


def free(i):
    m = Talk(i)
    qs = [
        s.split("|")[1]
        for fn in ("probes", "blind")
        for s in (P / (fn + ".txt")).read_text().splitlines()
    ]
    start = time.monotonic()
    answers = {}
    for j in range(0, len(qs), 12):
        q = qs[j : j + 12]
        answers.update(zip(q, m.generate(q)))
    print(i, len(answers), flush=True)
    (C / f"answers{i}.json").write_text(
        json.dumps(
            dict(model=m.name, seconds=time.monotonic() - start, answers=answers),
            indent=2,
        )
        + "\n"
    )


if __name__ == "__main__":
    for i in range(3):
        if sys.argv[1] == "fetch":
            fetch(teachers[i])
        elif sys.argv[1] == "check":
            check(i)
        else:
            free(i)
