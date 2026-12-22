"""Word-level pointer generator. Factorized input gates, shared lexical output projection."""

import math, hashlib, time, json, sys
import torch as t
from torch import nn
from torch.nn import functional as F
from p4.data import *
from p4.data import norm

C = Path(".cache/p4")
B = Path("benchmarks/p4")
t.set_num_threads(1)


def prepare(tune=False):
    train, valid, vocab, out = build()
    if tune:
        from p4.enrich import enrich

        train, valid, vocab, out = enrich(train, valid, vocab, out)
    lookup = {w: i for i, w in enumerate(vocab)}
    idx = {w: i for i, w in enumerate(out)}
    # Route by the previous emitted token only. State scores every alternative.
    groups = [set() for _ in out]
    for q, a in train:
        ids = [0] + [idx[w] for w in a.split()] + [0]
        for i, j in zip(ids, ids[1:]):
            groups[i].add(j)
    for j, g in enumerate(groups):
        if j:
            g.add(0)
        for w in ["the", "a", "is", "I", "of", "to"]:
            if len(g) >= 4:
                break
            g.add(idx[w])
    routes = [sorted(g) for g in groups]
    mask = t.zeros(len(out), len(out), dtype=t.bool)
    for i, g in enumerate(routes):
        mask[i, g] = True

    def pack(rows):
        xx = []
        rr = []
        yy = []
        pos = []
        for j, (q, a) in enumerate(rows):
            prompt = [lookup.get(w, 0) for w in tokens(q)]
            output = [idx.get(w, -1) for w in a.split()]
            assert -1 not in output, (q, a)
            xx.append(prompt + [len(vocab) + i for i in output])
            pos.append(list(range(len(prompt) - 1, len(xx[-1]))))
            rr.extend([0] + output)
            yy.extend(output + [0])
        length = max(map(len, xx))
        x = t.tensor([w + [-1] * (length - len(w)) for w in xx])
        longest = max(map(len, pos))
        p = t.tensor([v + [-1] * (longest - len(v)) for v in pos])
        prev = t.zeros_like(p)
        prev[p >= 0] = t.tensor(rr)
        y = t.full_like(p, -1)
        y[p >= 0] = t.tensor(yy)
        return x, p, prev, y

    hard = [[norm(q), a] for q, a in read("dev")]
    assert not set(q for q, a in hard) & set(q for q, a in train)
    return train, valid, vocab, out, routes, mask, pack(train), pack(valid), pack(hard)


def fq(x, k):
    return x + (t.round(x * k) / k - x).detach()


class Student(nn.Module):
    def __init__(self, d, v, o, prior=None):
        super().__init__()
        self.add = nn.Parameter(t.randn(len(v) + len(o), d) * 0.19)
        self.gate = nn.Parameter(2.3 + t.randn(len(v) + len(o), d) * 0.32)
        self.head = nn.Parameter(t.randn(len(o), d) * 0.2)
        self.bias = nn.Parameter(t.zeros(len(o)))
        if prior is not None:
            p = prior[:, :d]
            p = 0.22 * (p - p.mean(0)) / p.std(0)
            with t.no_grad():
                self.add.copy_(p)
                self.head.copy_(p[len(v) :])

    def weights(self, bits=0):
        a, g, w, b = (
            self.add.clamp(-3.96, 3.96),
            self.gate.sigmoid(),
            self.head.clamp(-3.96, 3.96),
            self.bias,
        )
        if bits:
            s, r = (32, 127) if bits == 8 else (2, 15)
            a, g, w, b = fq(a, s), fq(g, r), fq(w, s), fq(b, 1024)
        return a, g, w, b

    def forward(self, x, pos, bits=0):
        a, g, w, b = self.weights(bits)
        h = t.zeros(len(x), w.shape[1])
        state = []
        for u, v in zip(a[x].unbind(1), g[x].unbind(1)):
            h = h * v + u
            state.append(h)
        return F.linear(t.stack(state, 1)[t.arange(len(x))[:, None], pos].relu(), w, b)


def distill(v, o, data, rows, y, mask, ids):
    soft = t.zeros((*y.shape, len(o)), dtype=t.half)
    if ids:
        for id_ in ids:
            m = data[id_]
            for j, z in m["y"].items():
                logits = F.pad(z.float() / 1.4, (0, len(o) - z.size(1)), value=-1000)
                distribution = logits.masked_fill(
                    ~mask[rows[j, : len(z)]], -1e5
                ).softmax(-1)
                soft[j, : len(z)] += distribution.half() / len(ids)
    return soft


def run(d, init, steps, name, teachers=(0, 1, 2), seed=704, save=True):
    tune = name.startswith("tuned")
    robust = tune or name in ("Nano", "Micro", "Experimental")
    start = time.monotonic()
    t.manual_seed(seed)
    train, valid, v, o, routes, mask, tr, va, dev = prepare(tune)
    data = {}
    for i in set(teachers) | ({init} if init >= 0 else set()):
        src = t.load(C / f"transfer{i}.pt", weights_only=True)
        assert (
            src["vocab"] == v[: len(src["vocab"])]
            and src["outs"] == o[: len(src["outs"])]
            and src["train"]
            == hashlib.sha256((P / "train.jsonl").read_bytes()).hexdigest()
        )
        data[i] = src
    model = Student(d, v, o, None if init < 0 or tune else data[init]["x"])
    if tune:
        base = t.load(C / (name[5:] + ".pt"), weights_only=True)["beststate"]
        n = len(src["vocab"])
        m = len(src["outs"])
        with t.no_grad():
            for k in ("add", "gate"):
                mat = getattr(model, k)
                mat[:n].copy_(base[k][:n])
                mat[len(v) : len(v) + m].copy_(base[k][n:])
            model.head[:m].copy_(base["head"])
            model.bias[:m].copy_(base["bias"])
    initial = {k: v.clone() for k, v in model.state_dict().items()}
    opt = t.optim.AdamW(model.parameters(), lr=0.045, weight_decay=0.004)
    x, pos, prev, y = tr
    soft = distill(v, o, data, prev, y, mask, teachers)
    current = C / (name + ".pt")
    cfg = dict(
        d=d,
        init=init,
        steps=steps,
        teachers=list(teachers),
        seed=seed,
        corpus=hashlib.sha256((P / "train.jsonl").read_bytes()).hexdigest(),
    )
    if tune:
        cfg["recovery"] = hashlib.sha256(
            (P / "recovery.jsonl").read_bytes()
        ).hexdigest()
    sampled = list(range(len(train))) + [
        j for j in (data[teachers[0]]["y"] if teachers else []) for _ in range(4)
    ]
    pool = t.tensor(sampled)
    # Keep order identical in matched ablations with/without the KL objective.
    if not teachers and data:
        pool = t.tensor(
            list(range(len(train)))
            + [j for j in next(iter(data.values()))["y"] for _ in range(4)]
        )
    log = []
    best = float("inf")
    old = 0
    seen = 0
    used = 0
    beststate = None
    beststep = 0
    if save and current.exists():
        z = t.load(current, weights_only=True)
        assert cfg == z["cfg"]
        model.load_state_dict(z["model"])
        opt.load_state_dict(z["opt"])
        t.set_rng_state(z["rng"])
        old = z["step"]
        seen = z["seen"]
        used = z["used"]
        best = z["best"]
        log = z["log"]
        beststate = z["beststate"]
        beststep = z["beststep"]

    @t.no_grad()
    def evaluate(bits, part=va):
        X, p, r, Y = part
        z = model(X, p, bits).masked_fill(~mask[r], -1000)
        exact = ((z.argmax(-1) == Y) | (Y < 0)).all(1)
        return dict(
            loss=round(
                F.cross_entropy(z.flatten(0, 1), Y.flatten(), ignore_index=-1).item(), 6
            ),
            forced=int(exact.sum()),
            count=len(X),
        )

    for step in range(old + 1, steps + 1):
        ratio = step / steps
        lr = (
            (0.014 if tune else 0.035)
            * min(1, step / 100)
            * (0.055 + 0.945 * (1 + math.cos(math.pi * ratio)) / 2)
        )
        opt.param_groups[0]["lr"] = lr
        ix = pool[t.randint(len(pool), (80,))]
        r = prev[ix]
        target = y[ix]
        ok = target >= 0
        xx = x[ix]
        if robust:
            # Hide one occasional prompt word. No output or turn-boundary corruption.
            drop = (
                (t.rand(xx.shape) < 0.035)
                & (xx > 0)
                & (xx < len(v))
                & (xx != v.index("next"))
            )
            xx = xx.masked_fill(drop, 0)
        z = model(xx, pos[ix], 8 if tune or ratio >= 0.65 else 0)[ok]
        logits = z.masked_fill(~mask[r[ok]], -1000)
        ce = F.cross_entropy(logits, target[ok])
        loss = ce + 0.16 * F.cross_entropy(z, target[ok])
        if teachers:
            teacher = soft[ix][ok].float()
            loss = (
                loss - 0.075 * (teacher * F.log_softmax(logits / 1.4, -1)).sum(1).mean()
            )
        opt.zero_grad(set_to_none=True)
        loss.backward()
        t.nn.utils.clip_grad_norm_(model.parameters(), 2.0)
        opt.step()
        seen += int((x[ix] >= 0).sum())
        if step % 250 == 0 or step == steps:
            result = evaluate(8)
            metric = result["loss"]
            if robust:
                hard = evaluate(8, dev)
                result["dev"] = hard
                metric += 0.1 * hard["loss"]
            if metric < best and (not robust or ratio >= (0.2 if tune else 0.65)):
                best = metric
                beststate = {k: v.clone() for k, v in model.state_dict().items()}
                beststep = step
            log.append(dict(step=step, **result))
            if step % 1000 == 0 or step == steps:
                print(
                    name,
                    step,
                    result,
                    round(used + time.monotonic() - start, 2),
                    flush=True,
                )
            if save:
                t.save(
                    dict(
                        cfg=cfg,
                        model=model.state_dict(),
                        opt=opt.state_dict(),
                        rng=t.get_rng_state(),
                        step=step,
                        seen=seen,
                        used=used + time.monotonic() - start,
                        best=best,
                        beststate=beststate,
                        beststep=beststep,
                        log=log,
                    ),
                    current.with_suffix(".tmp"),
                )
                current.with_suffix(".tmp").replace(current)
    model.load_state_dict(beststate)
    rep = dict(
        **cfg,
        hard=evaluate(8, dev),
        best=beststep,
        history=log,
        train_sequences=len(train),
        train_positions=int((x >= 0).sum()),
        positions=seen,
        elapsed=(
            t.load(current, weights_only=True)["used"]
            if save
            else time.monotonic() - start
        ),
        parameters=sum(p.numel() for p in model.parameters()),
        changed=sum(int((initial[k] != v1).sum()) for k, v1 in beststate.items()),
        quantization={str(i): evaluate(i) for i in [0, 4, 8]},
    )
    (B / (name + ".json")).write_text(json.dumps(rep, indent=2) + "\n")
    if save:
        a, g, w, b = model.weights(8)

        def cast(tensor, r):
            return (tensor * r).round().int().tolist()

        doc = dict(
            format=564,
            params=rep["parameters"],
            width=d,
            outputs=o,
            inputs=v,
            routes=routes,
            add=cast(a, 32),
            gate=cast(g, 127),
            head=cast(w, 32),
            bias=cast(b, 1024),
        )
        (P / (name + ".json")).write_text(json.dumps(doc, separators=(",", ":")) + "\n")
    return rep


if __name__ == "__main__":
    if sys.argv[1] == "pilot":
        for d, init, distill_ in [
            (20, -1, 1),
            (20, 0, 1),
            (20, 1, 1),
            (20, 2, 1),
            (12, 2, 1),
            (28, 2, 1),
            (20, 2, 0),
            (36, 2, 1),
        ]:
            run(
                d,
                init,
                1000,
                f"pilot{d}_{init}_{distill_}",
                (0, 1, 2) if distill_ else (),
                save=False,
            )
    else:
        run(int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[1])
