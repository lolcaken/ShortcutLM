"""SLMForge teacher inference. Exact causal forward with a restricted final projection."""

from pathlib import Path
import json, time, hashlib, sys
import torch as t
import torch.nn.functional as F
from safetensors.torch import load_file
from tokenizers import Tokenizer
from v56.fetch import teachers, root

t.set_num_threads(2)
cache = Path(".cache/56")


class Teacher:
    def __init__(self, idx):
        self.meta = teachers[idx]
        self.name = self.meta["repo"].split("/")[-1]
        folder = root / self.name
        path = folder / "model.safetensors"
        with path.open("rb") as f:
            assert hashlib.file_digest(f, "sha256").hexdigest() == self.meta["sha256"]
        self.cfg = json.loads((folder / "config.json").read_text())
        self.tok = Tokenizer.from_file(str(folder / "tokenizer.json"))
        self.state = load_file(str(path))
        self.emb = self.state["model.embed_tokens.weight"]
        self.chat = "Instruct" in self.name

    def encode(self, s):
        return self.tok.encode(s, add_special_tokens=False).ids

    def prompt(self, q):
        if self.chat:
            return self.encode(
                "<|im_start|>user\nAnswer with one word. "
                + q
                + "<|im_end|>\n<|im_start|>assistant\n"
            )
        return self.encode("Question: " + q + "\nAnswer:")

    @t.no_grad()
    def hidden(self, batch):
        cfg = self.cfg
        b = len(batch)
        length = max(map(len, batch))
        x = self.emb[t.tensor([s + [0] * (length - len(s)) for s in batch])].float()
        heads = cfg["num_attention_heads"]
        kv = cfg["num_key_value_heads"]
        dim = cfg["hidden_size"] // heads
        freq = cfg["rope_theta"] ** (-t.arange(0, dim, 2).float() / dim)
        angles = t.outer(t.arange(length), freq).repeat(1, 2)
        cos, sin = angles.cos(), angles.sin()

        def rotate(z):
            lo, hi = z.chunk(2, -1)
            return z * cos + t.cat([-hi, lo], -1) * sin

        def norm(x, key):
            return (
                x
                * t.rsqrt(x.square().mean(-1, True) + cfg["rms_norm_eps"])
                * self.state[key + ".weight"].float()
            )

        for j in range(cfg["num_hidden_layers"]):
            pre = f"model.layers.{j}."

            def linear(z, key):
                bias = self.state.get(pre + key + ".bias")
                return F.linear(
                    z,
                    self.state[pre + key + ".weight"].float(),
                    None if bias is None else bias.float(),
                )

            y = norm(x, pre + "input_layernorm")

            def proj(k):
                return (
                    linear(y, "self_attn." + k + "_proj")
                    .view(b, length, -1, dim)
                    .transpose(1, 2)
                )

            q, k, v = rotate(proj("q")), rotate(proj("k")), proj("v")
            att = F.scaled_dot_product_attention(
                q,
                k.repeat_interleave(heads // kv, 1),
                v.repeat_interleave(heads // kv, 1),
                is_causal=True,
            )
            x = x + linear(
                att.transpose(1, 2).reshape(b, length, -1), "self_attn.o_proj"
            )
            y = norm(x, pre + "post_attention_layernorm")
            x = x + linear(
                F.silu(linear(y, "mlp.gate_proj")) * linear(y, "mlp.up_proj"),
                "mlp.down_proj",
            )
        return norm(x[t.arange(b), [len(s) - 1 for s in batch]], "model.norm")

    def scores(self, questions, choices):
        ids = [self.encode(("" if self.chat else " ") + w)[0] for w in choices]
        if len(set(ids)) != len(ids):
            raise ValueError("Answer tokens must be distinct")
        batch = [self.prompt(q) for q in questions]
        return self.hidden(batch) @ self.emb[ids].float().T

    def project(self, words):
        vectors = []
        for word in words:
            ids = self.encode(" " + word)
            vectors.append(self.emb[ids].float().mean(0))
        x = t.stack(vectors)
        x = F.normalize(x - x.mean(0))
        # PCA on the input lexicon. Save a reusable low-rank factor.
        _, axes = t.linalg.eigh(x.T @ x)
        scores = x @ axes.flip(1)[:, :96]
        t.save(dict(scores=scores, words=words), cache / "projection.pt")
        return {
            d: round(float(scores[:, :d].square().sum() / x.square().sum()), 4)
            for d in [24, 32, 48, 64, 96]
        }


def calibrate(index):
    teacher = Teacher(index)
    rows = [s.split("|") for s in Path("v56/calibration.txt").read_text().splitlines()]
    start = time.monotonic()
    result = []
    for group in range(0, len(rows), 4):
        qs, answers = zip(*rows[group : group + 4])
        scores = teacher.scores(qs, answers)
        for i, q in enumerate(qs):
            result.append([q, answers[i], answers[scores[i].argmax()]])
    record = dict(
        model=teacher.name,
        seconds=time.monotonic() - start,
        correct=sum(x == y for q, x, y in result),
        total=len(rows),
        examples=result,
    )
    Path("v56", teacher.name + ".json").write_text(json.dumps(record, indent=2) + "\n")
    print(teacher.name, record["correct"], record["seconds"], flush=True)


if __name__ == "__main__":
    for idx in sys.argv[1:]:
        calibrate(int(idx))
