"""Train, resume and quantize sparse diagonal recurrent students."""

import collections, math, time, sys, random
import numpy as np
import torch as t
from torch import nn
from v56.spec import *
from v56.data import split

t.set_num_threads(1)
cache = Path(".cache/56")
schedules = {"Nano": 14000, "Micro": 17000, "Experimental": 19000}


from v51 import spec as previous


def contextual(q, ix):
    words = q.split()
    return [
        route(words[i - 1][0] if i else "", word, ix) for i, word in enumerate(words)
    ]


def make(direct=None):
    data, val = split()
    out = json.loads(Path(".cache/51/out.json").read_text())
    labels = {w: i for i, w in enumerate(out)}
    soft = t.load(cache / "soft.pt", weights_only=True)
    freq = collections.Counter(a for a, g, q in data.values())
    lex = set(w for q in data for w in q.split() if "qzx" not in w and w.isascii())
    v = sorted(
        lex
        | {"~" + chr(i) for i in range(97, 123)}
        | {"~"}
        | {"_" + w for a, g, q in data.values() for w in a.split()[:-1]}
    )
    if direct:
        previous_ix = previous.load(direct)["rows"]
        v = sorted(
            set(v)
            | {
                key
                for q in data
                for key in contextual(q, previous_ix)
                if key[1:2] == "_"
            }
        )
    ix = {w: i + 1 for i, w in enumerate(v)}
    bits = ((t.arange(4096)[:, None] >> t.arange(12)) & 1).float()

    def samples(dataset):
        x = []
        y = []
        wt = []
        targets = []
        for q, (answer, group, orig) in dataset.items():
            ids = (
                [ix[k] for k in contextual(q, ix)]
                if direct
                else [ix[route("", w, ix)] for w in q.split()]
            )
            for i, w in enumerate(answer.split()):
                x.append(ids)
                last = i + 1 == len(answer.split())
                label = labels[w] + 2048 * last
                y.append(label)
                scale = {
                    "base": 1.0,
                    "extension": 1.5,
                    "lessons": 2.8,
                    "copy": 0.08,
                    "commonsenseqa": 0.20,
                }.get(group, 1.0)
                wt.append(scale * max(1, freq[answer]) ** (-0.24))
                target = bits[label].clone()
                if not i and orig in soft and group != "lessons":
                    ids_t, scores = soft[orig]
                    target[:11] = t.softmax(scores / 1.3, 0) @ bits[ids_t, :11]
                targets.append(target)
                if not last:
                    ids = ids + [ix.get("_" + w, ix["~"])]
        payload = np.zeros((len(x), max(map(len, x))), np.int32)
        for i, seq in enumerate(x):
            payload[i, : len(seq)] = seq
        return t.from_numpy(payload).long(), bits[y], t.tensor(wt), t.stack(targets)

    train = samples(data)
    valid = samples({q: (a, "val", q) for q, a in val.items()})
    t.save((train, valid, v, out), cache / ((direct or "") + "data.pt"))
    print(
        "prompts",
        len(data),
        "rows",
        len(v),
        "positions",
        train[0].ne(0).sum().item(),
        flush=True,
    )


def init(v, d, projection):
    table = t.randn(len(v) + 1, d * 2) * 0.1
    if projection:
        p = t.load(cache / "projection.pt", weights_only=True)
        codes = p["scores"][:, :d]
        codes = codes / codes.std(0).clamp_min(0.00001) * 0.15
        mapping = {w: i for i, w in enumerate(p["words"])}
        for j, w in enumerate(v, 1):
            key = w.lstrip("_")
            if key in mapping:
                table[j, :d] = codes[mapping[key]]
    table[:, d:] += 0.91
    table[0, :d] = 0
    table[0, d:] = 1
    return table


def run(name, mode="both", pilot=False):
    direct = name if mode == "direct" else None
    d = (previous.widths if direct else widths)[name]
    steps = 1000 if pilot else (5000 if direct else schedules[name])
    batch = 128
    seed = 5600 + d
    t.manual_seed(seed)
    prefix = cache / (name + "-" + mode + ("-pilot" if pilot else ""))
    ckpt = prefix.with_suffix(".pt")
    train, valid, v, out = t.load(
        cache / ((direct or "") + "data.pt"), weights_only=True
    )
    x, y, wt, soft = train
    va, vy = valid[:2]
    enable = mode in ("both", "distill", "direct")
    table = init(v, d, mode in ("both", "projection"))
    m = t.zeros_like(table)
    s = t.zeros_like(m)
    head = nn.Linear(d, 12)
    mix = nn.Parameter(t.zeros(d))
    head.register_parameter("mix", mix)
    if direct:
        old = previous.load(name)
        assert old["out"] == out
        with t.no_grad():
            head.weight.copy_(t.tensor(old["head"]))
            head.bias.copy_(t.tensor(old["bias"]))
            mix.copy_(t.tensor(old["mix"]))
            src = [(i, old["rows"][w]) for i, w in enumerate(v, 1) if w in old["rows"]]
            a, g = t.tensor([list(row) for i, row in src]).float().chunk(2, 1)
            table[[i for i, row in src]] = t.cat([(a - 50) / 10, g / 70], 1)
    opt = t.optim.AdamW(head.parameters(), lr=0.015, weight_decay=0.002)

    def forward(ids, rows, quant):
        a, g = rows.chunk(2, 1)
        if quant:
            a = a + ((a * 10).round() / 10 - a).detach()
            g = g + ((g * 70).round() / 70 - g).detach()
        a = a[ids]
        g = g[ids]
        h = a[:, 0]
        for j in range(1, ids.size(1)):
            h = t.addcmul(a[:, j], g[:, j], h)
        return head((h + mix * h.roll(1, 1)).relu())

    draws = t.multinomial(wt, steps * batch, replacement=True).view(-1, batch)
    history = []
    best = 100.0
    start = 0
    processed = 0
    elapsed = 0
    if ckpt.exists():
        ck = t.load(ckpt, weights_only=True)
        table, m, s = ck["state"]
        head.load_state_dict(ck["head"])
        opt.load_state_dict(ck["opt"])
        start, processed, history, best, snap, elapsed = ck["progress"]
    clock = time.monotonic()
    lengths = x.ne(0).sum(1)
    for i in range(start, steps):
        sel = draws[i]
        n = lengths[sel]
        ids = x[sel, : int(n.max())]
        processed += int(n.sum())
        lr = 0.0015 + 0.023 * (0.5 + 0.5 * math.cos(math.pi * i / steps))
        if direct:
            lr *= 0.25
        opt.param_groups[0]["lr"] = lr * 0.8
        u, idx = t.unique(ids, return_inverse=True)
        sub = table[u].requires_grad_()
        pred = forward(idx, sub, bool(direct) or i >= steps * 0.55)
        target = y[sel]
        if enable:
            target = target.lerp(soft[sel], 0.24 if i < steps * 0.75 else 0.08)
        loss = nn.functional.binary_cross_entropy_with_logits(pred, target)
        opt.zero_grad()
        loss.backward()
        nn.utils.clip_grad_norm_([sub, *head.parameters()], 1.0)
        opt.step()
        with t.no_grad():
            assert u[0] == 0
            u = u[1:]
            grad = sub.grad[1:]
            m[u] = m[u] * 0.9 + grad * 0.1
            s[u] = s[u] * 0.999 + grad.square() * 0.001
            rate = lr * math.sqrt(1 - 0.999 ** (i + 1)) / (1 - 0.9 ** (i + 1))
            a, g = (table[u] - rate * m[u] / (s[u].sqrt() + 1e-7)).chunk(2, 1)
            table[u] = t.cat([a.clamp(-4.9, 4.9), g.clamp(0, 1.4)], 1)
            if (i + 1) % 1000 == 0:
                z = forward(va, table, True)
                val = float(nn.functional.binary_cross_entropy_with_logits(z, vy))
                correct = int((z.gt(0) == vy.bool()).all(1).sum())
                if val < best:
                    best = val
                    snap = (
                        i + 1,
                        table.clone(),
                        s.gt(0),
                        head.weight.clone(),
                        head.bias.clone(),
                        mix.clone(),
                    )
                duration = elapsed + time.monotonic() - clock
                history.append([i + 1, processed, val, correct, duration])
                print(name, mode, history[-1], flush=True)
                t.save(
                    dict(
                        progress=(i + 1, processed, history, best, snap, duration),
                        state=(table, m, s),
                        head=head.state_dict(),
                        opt=opt.state_dict(),
                    ),
                    prefix.with_suffix(".tmp"),
                )
                prefix.with_suffix(".tmp").replace(ckpt)
    step, trained, mask, w, b, c = snap
    keep = mask.any(1).nonzero().flatten()
    a, g = trained[keep].chunk(2, 1)
    compact = t.cat([(a * 10 + 50).round(), (g * 70).round()], 1).byte()
    shared = d * 13 + 12
    report = dict(
        name=name,
        seed=seed,
        d=d,
        mode=mode,
        steps=steps,
        positions=processed,
        seconds=history[-1][-1],
        best=step,
        validation=best,
        validation_tokens=len(vy),
        history=history,
        stored=compact.numel() + shared,
        updated=int(mask[keep].sum()) + shared,
        active=2 * d + shared,
        shared=shared,
    )
    Path("benchmarks/56").mkdir(exist_ok=True, parents=True)
    Path("benchmarks/56", prefix.name + ".json").write_text(
        json.dumps(report, indent=2) + "\n"
    )
    if pilot:
        return
    dest = Path("models", name + "56" + ("direct" if direct else ""))
    dest.mkdir(exist_ok=True)
    obj = dict(
        d=d,
        name=name,
        parameters=report["updated"],
        out=out,
        head=w.tolist(),
        mix=c.tolist(),
        bias=b.tolist(),
        rows={v[j - 1]: r for j, r in zip(keep.tolist(), compact.tolist())},
    )
    assert "~" in obj["rows"]
    raw = json.dumps(obj, separators=(",", ":")).encode()
    write_parts(dest, gzip.compress(raw, mtime=0))


if __name__ == "__main__":
    if sys.argv[1] == "prepare":
        make(*sys.argv[2:])
    elif sys.argv[1] == "pilot":
        for name, mode in [
            ("Nano", "plain"),
            ("Nano", "projection"),
            ("Nano", "distill"),
            ("Nano", "both"),
            ("Micro", "both"),
            ("Experimental", "both"),
        ]:
            run(name, mode, True)
    else:
        run(*sys.argv[1:])
