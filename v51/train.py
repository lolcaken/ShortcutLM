"""Sparse recurrent transfer from the cached public-language checkpoints."""

import hashlib, sys, time, gzip, struct, math, collections, string
from v51.spec import *
import torch as t, numpy as np
from torch import nn
from v4.data import data

t.set_num_threads(1)
root = Path(".cache/51")


def train(name):
    start = time.monotonic()
    d = widths[name]
    nano = name == "Nano"
    store = root / name
    store.mkdir(exist_ok=True)
    p = Path(".cache/v5") if nano else store
    v = json.loads((p / "vocab.json").read_text())
    f = p / "foundation"
    with f.open("rb") as src:
        positions, duration = struct.unpack("<qd", src.read(16))
        assert positions == (100000000 if nano else 200000000)
        public = t.from_numpy(
            np.fromfile(src, dtype="<f4", count=len(v) * 2 * d).reshape(-1, 2 * d)
        )
    out = json.loads((root / "out.json").read_text())
    output = {w: i for i, w in enumerate(out)}
    rows = [json.loads(s) for s in (root / "all.jsonl").read_text().splitlines()]
    val = [(q, a, "val") for q, a in data()[1]]
    train = []
    for i, (q, a, g) in enumerate(rows):
        if i % 149 == 10 and g == "extension":
            val.append((q, a, g))
        else:
            train.append((q, a, g))
    ix = {w: i for i, w in enumerate(v)}

    def add(w):
        if w not in ix:
            ix[w] = len(v)
            v.append(w)

    for c in string.ascii_lowercase:
        add("~" + c)
    for q, a, g in train:
        for w in words(q):
            if "qzx" not in w:
                add(w)
        for w in a.split()[:-1]:
            add("_" + w)
    # Ensure the generic unknown input participates in gradient updates.
    train.extend(
        [("🌙", "i do not know", "extension"), ("???", "i do not know", "extension")]
    )
    t.manual_seed(511 + d)
    table = t.randn(len(v), 2 * d) * 0.09
    table[:, d:] += 0.92
    table[: len(public)] = public
    mask = t.zeros_like(table, dtype=t.bool)
    mask[: len(public)] = t.from_numpy(
        np.fromfile(str(f) + ".mask", dtype="u1").reshape(-1, 2 * d)
    )
    freq = collections.Counter(a for q, a, g in train)

    def samples(rows):
        ids = []
        labels = []
        weights = []
        for q, a, g in rows:
            seq = encode(q, ix)
            for j, w in enumerate(a.split()):
                stop = j + 1 == len(a.split())
                labels.append(output[w] + 2048 * stop)
                ids.append(seq)
                weights.append(
                    (0.11 if g == "copy" else 0.17 if g == "commonsenseqa" else 1.0)
                    * freq[a] ** (-0.29)
                )
                if not stop:
                    seq = seq + [ix.get("_" + w, ix["~"])]
        arr = np.full((len(ids), max(map(len, ids))), -1, dtype=np.int64)
        for i, seq in enumerate(ids):
            arr[i, : len(seq)] = seq
        return (
            t.from_numpy(arr),
            ((t.tensor(labels)[:, None] >> t.arange(12)) & 1).float(),
            t.tensor(weights),
        )

    tr, y, wt = samples(train)
    va, vy, _ = samples(val)
    active = t.from_numpy(np.unique(tr.numpy())[1:])
    mapping = t.zeros(len(v) + 1, dtype=t.long)
    mapping[active] = t.arange(1, len(active) + 1)
    tr = mapping[tr]
    va = mapping[va]
    # Train a compact subset, using indexed Adam moments only for touched rows.
    rows = t.cat([t.zeros(1, 2 * d), table[active].clone()])
    rows[0, d:] = 1
    m = t.zeros_like(rows)
    s = t.zeros_like(rows)
    head = nn.Linear(d, 12)
    mix = nn.Parameter(t.zeros(d))
    head.register_parameter("mix", mix)
    opt = t.optim.AdamW(head.parameters(), lr=0.015, weight_decay=0.003)
    steps = {"Nano": 17000, "Micro": 21000, "Experimental": 24000}[name]
    batch = 144
    draw = t.multinomial(wt, steps * batch, replacement=True).view(steps, batch)

    def forward(x, r, quant):
        a, g = r[x].chunk(2, -1)
        if quant:
            a = a + ((a * 10).round() / 10 - a).detach()
            g = g + ((g * 70).round() / 70 - g).detach()
        h = a[:, 0]
        for j in range(1, x.shape[1]):
            h = t.addcmul(a[:, j], g[:, j], h)
        return head((h + mix * h.roll(1, 1)).relu())

    checkpoint = store / "reply.pt"
    first = 0
    best = 100.0
    processed = 0
    if checkpoint.exists():
        ck = t.load(checkpoint, weights_only=True)
        first = ck["step"]
        best = ck["best"]
        processed = ck["tokens"]
        start -= ck["elapsed"]
        elapsed = ck["elapsed"]
        snapshot = ck["snapshot"]
        rows, m, s = ck["state"]
        opt.load_state_dict(ck["opt"])
        head.load_state_dict(ck["head"])
    print(
        name,
        "starting",
        first,
        "positions",
        positions,
        "train",
        len(train),
        "validation",
        len(val),
        "rows",
        len(v),
        len(active),
        flush=True,
    )
    for i in range(first, steps):
        lr = 0.0007 + 0.014 * (1 + math.cos(math.pi * i / steps))
        opt.param_groups[0]["lr"] = lr * 0.75
        sel = draw[i]
        x = tr[sel]
        processed += int(x.ne(0).sum())
        u, inv = t.unique(x, return_inverse=True)
        sub = rows[u].requires_grad_()
        pred = forward(inv, sub, i >= steps * 0.52)
        loss = nn.functional.binary_cross_entropy_with_logits(pred, y[sel])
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
            update = lr * math.sqrt(1 - 0.999 ** (i + 1)) / (1 - 0.9 ** (i + 1))
            a, g = (rows[u] - update * m[u] / (s[u].sqrt() + 1e-7)).chunk(2, 1)
            rows[u] = t.cat([a.clamp(-4.9, 4.9), g.clamp(0, 1.4)], 1)
            if (i + 1) % 1000 == 0:
                z = forward(va, rows, True)
                ce = float(nn.functional.binary_cross_entropy_with_logits(z, vy))
                correct = int((z.gt(0) == vy.bool()).all(1).sum())
                if ce < best:
                    best = ce
                    snapshot = (
                        i + 1,
                        rows[1:].clone(),
                        s[1:].gt(0),
                        head.weight.clone(),
                        head.bias.clone(),
                        mix.clone(),
                    )
                elapsed = time.monotonic() - start
                print(
                    i + 1,
                    processed,
                    round(elapsed, 2),
                    round(ce, 7),
                    correct,
                    flush=True,
                )
                t.save(
                    dict(
                        step=i + 1,
                        best=best,
                        tokens=processed,
                        elapsed=elapsed,
                        snapshot=snapshot,
                        state=(rows, m, s),
                        opt=opt.state_dict(),
                        head=head.state_dict(),
                    ),
                    checkpoint.with_suffix(".tmp"),
                )
                checkpoint.with_suffix(".tmp").replace(checkpoint)
    step, values, seen, w, b, c = snapshot
    table[active] = values
    mask[active] |= seen
    table[:, :d].masked_fill_(~mask[:, :d], 0)
    table[:, d:].masked_fill_(~mask[:, d:], 1)
    keep = mask.any(1)
    kept = [word for word, on in zip(v, keep.tolist()) if on]
    a, g = table[keep].chunk(2, 1)
    raw = (
        t.cat([(a * 10 + 50).round().clamp(0, 99), (g * 70).round().clamp(0, 99)], 1)
        .byte()
        .numpy()
        .tobytes()
    )
    target = Path("models", name + "51")
    target.mkdir(exist_ok=True)
    encoded = gzip.compress(raw, compresslevel=6, mtime=0)
    for i, j in enumerate(range(0, len(encoded), 1600000)):
        (target / f"rows.gz.{i:02d}").write_bytes(encoded[j : j + 1600000])
    shared = 13 * d + 12
    info = dict(
        name=name,
        d=d,
        v=kept,
        out=out,
        mix=c.tolist(),
        head=w.tolist(),
        bias=b.tolist(),
        sha256=hashlib.sha256(raw).hexdigest(),
        parameters=int(mask.sum()) + shared,
        shared=shared,
        allocated=len(v) * 2 * d + shared,
        stored=len(raw) + shared,
        active=2 * d + shared,
        positions=positions,
        seconds=duration,
        qa_positions=processed,
        qa_seconds=elapsed,
        steps=steps,
        best=step,
        validation=best,
        examples=len(train),
        valid_examples=len(val),
    )
    (target / "model.json").write_text(json.dumps(info, separators=(",", ":")))
    print(name, "export", step, info["parameters"], len(encoded))


if __name__ == "__main__":
    train(sys.argv[1])
