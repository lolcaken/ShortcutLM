"""Transfer to supervised replies with cross-channel mixing and simulated quantization."""

from v4.train import *
from v5.tasks import pairs
from v5.spec import encode
import numpy as np, struct
from v4.build import load_model

root5 = cache / "v5"


def make_examples(rows, ix, out):
    seq = []
    target = []
    weights = []
    freq = collections.Counter(a for q, a in rows)
    for q, a in rows:
        ids = encode(q, ix)
        for j, w in enumerate(a.split()):
            code = out.index(w)
            seq.append(t.tensor(ids))
            target.append(
                [(code >> k) & 1 for k in range(8)] + [int(j == len(a.split()) - 1)]
            )
            weights.append(freq[a] ** (-0.34))
            if j + 1 < len(a.split()):
                ids = ids + [ix["_" + w]]
    return (
        nn.utils.rnn.pad_sequence(seq, batch_first=True, padding_value=-1),
        t.tensor(target, dtype=t.float32),
        t.tensor(weights),
    )


def quant(a, g):
    return ((a * 10).round() + 50).clamp(0, 99).sub(50) / 10, (g * 70).round().clamp(
        0, 99
    ) / 70


def train(name, second=False):
    d = 48
    rows = pairs()
    if second:
        from v5.tasks import broaden

        rows = broaden(rows)
    val = data()[1]
    out = load_model("NanoV4")["out"] + ["whale", "dog", "rose", "bee"]
    if second:
        out.extend(["car", "snake", "moon", "steam", "carrot", "apple"])
    v = json.loads((root5 / "vocab.json").read_text())
    raw = (root5 / "foundation").read_bytes()
    count, duration = struct.unpack_from("<qd", raw)
    assert count == 100000000
    pretrained = t.from_numpy(
        np.frombuffer(raw, dtype="<f4", count=len(v) * 2 * d, offset=16)
        .copy()
        .reshape(-1, 2 * d)
    )
    with t.no_grad():
        pretrained[:, d:] = (
            t.logit((pretrained[:, d:] / 1.35).clamp(0.015, 0.985)) - 1.2
        )
    ix = {w: i for i, w in enumerate(v)}
    for w in [w for q, a in rows for w in q.split()] + [
        "_" + w for q, a in rows for w in a.split()[:-1]
    ]:
        if w not in ix and (
            w.startswith("_")
            or w.isalnum()
            and w
            not in [
                "blorp",
                "norga",
                "flep",
                "zzxx",
                "zargon",
                "plonk",
                "glorp",
                "qxqw",
                "zabba",
            ]
        ):
            ix[w] = len(v)
            v.append(w)
    n = len(v)
    t.manual_seed(388)
    table = t.randn(n, 2 * d) * 0.08
    table[: len(pretrained)] = pretrained
    # Teach uncertainty on rare terms. Reserve names and task vocabulary.
    known = set(w for q, a in rows for w in q.split())
    rows.extend((w, "i do not know") for w in v[11000:12000] if w not in known)
    tr, targets, weights = make_examples(rows, ix, out)
    va, vt, _ = make_examples(val, ix, out)
    active = tr.unique()
    active = active[active >= 0]
    mapping = t.zeros(n + 1, dtype=t.long)
    mapping[active] = t.arange(1, len(active) + 1)
    tr = mapping[tr]
    va = mapping[va]
    emb = nn.Embedding(len(active) + 1, 2 * d, padding_idx=0)
    with t.no_grad():
        emb.weight[1:] = table[active] * 1.8
    head = nn.Linear(d, 9)
    mix = nn.Parameter(t.zeros(d))
    head.register_parameter("mix", mix)

    def forward(x, q):
        a, g = emb(x).chunk(2, -1)
        g = 1.35 * t.sigmoid(g + 1.2)
        if q:
            with t.no_grad():
                u, w = quant(a, g)
            a = a + (u - a).detach()
            g = g + (w - g).detach()
        g = t.where(x[:, :, None] == 0, 1.0, g)
        h = a[:, 0]
        for j in range(1, x.size(1)):
            h = h * g[:, j] + a[:, j]
        return head((h + mix * h.roll(1, 1)).relu())

    steps = 24000 if not second else 30000
    opt = t.optim.AdamW(
        [*emb.parameters(), *head.parameters()], lr=0.024, weight_decay=0.003
    )
    sched = t.optim.lr_scheduler.CosineAnnealingLR(opt, steps, eta_min=0.001)
    samples = t.multinomial(weights, steps * 224, replacement=True).view(steps, 224)
    start = time.monotonic()
    best = -1
    processed = 0
    checkpoint = root5 / (name + ("-extended.pt" if second else "-qa.pt"))
    first = 0
    if checkpoint.exists():
        state = t.load(checkpoint, weights_only=True)
        first = state["step"]
        processed = state["processed"]
        best = state["best"]
        snapshot = state["snapshot"]
        start -= state["elapsed"]
        elapsed = state["elapsed"]
        opt.load_state_dict(state["opt"])
        sched.load_state_dict(state["sched"])
        head.load_state_dict(state["head"])
        emb.load_state_dict(state["emb"])
    t.set_num_threads(1)
    for i in range(first, steps):
        idx = samples[i]
        x = tr[idx]
        y = targets[idx]
        processed += int(x.ne(0).sum())
        pred = forward(x, i >= steps * 0.60)
        loss = nn.functional.binary_cross_entropy_with_logits(pred, y)
        opt.zero_grad()
        loss.backward()
        nn.utils.clip_grad_norm_([*emb.parameters(), *head.parameters()], 1.0)
        opt.step()
        sched.step()
        if (i + 1) % 500 == 0:
            with t.no_grad():
                z = forward(va, True)
                score = int((z.gt(0) == vt.bool()).all(1).sum())
                ce = float(nn.functional.binary_cross_entropy_with_logits(z, vt))
                if score - ce > best:
                    best = score - ce
                    snapshot = [
                        emb.weight[1:].clone(),
                        head.weight.clone(),
                        head.bias.clone(),
                        i + 1,
                        score,
                        ce,
                        mix.detach().clone(),
                        opt.state[emb.weight]["exp_avg_sq"][1:].gt(0).clone(),
                        sum(
                            int(opt.state[w]["exp_avg_sq"].gt(0).sum())
                            for w in head.parameters()
                        ),
                    ]
            elapsed = time.monotonic() - start
            print(name, i + 1, score, ce, processed, elapsed, flush=True)
            t.save(
                dict(
                    step=i + 1,
                    best=best,
                    processed=processed,
                    elapsed=elapsed,
                    snapshot=snapshot,
                    opt=opt.state_dict(),
                    sched=sched.state_dict(),
                    emb=emb.state_dict(),
                    head=head.state_dict(),
                ),
                checkpoint.with_suffix(".tmp"),
            )
            checkpoint.with_suffix(".tmp").replace(checkpoint)
    table[active] = snapshot[0]
    b, g = table.chunk(2, -1)
    b, g = quant(b, 1.35 * t.sigmoid(g + 1.2))
    # Exclude parameters without evidence of learning from deployed capacity.
    # A missing gate defaults to the identity. Drop completely untrained rows.
    if len(snapshot) == 7:
        old = t.load(root5 / "steps" / str(snapshot[3]), weights_only=True)
        assert old["step"] == snapshot[3]
        moments = old["opt"]["state"]
        snapshot.extend(
            [
                moments[0]["exp_avg_sq"][1:].gt(0),
                sum(int(moments[k]["exp_avg_sq"].gt(0).sum()) for k in (1, 2, 3)),
            ]
        )
        state["snapshot"] = snapshot
        t.save(state, checkpoint.with_suffix(".tmp"))
        checkpoint.with_suffix(".tmp").replace(checkpoint)
    assert snapshot[8] == 489
    mask = t.zeros(n, 2 * d, dtype=t.bool)
    mask[: len(pretrained)] = t.from_numpy(
        np.fromfile(root5 / "foundation.mask", dtype="u1").reshape(-1, 2 * d)
    )
    mask[active] |= snapshot[7]
    b[~mask[:, :d]] = 0
    g[~mask[:, d:]] = 1
    keep = mask.any(dim=1)
    b, g = b[keep], g[keep]
    v = [word for word, use in zip(v, keep.tolist()) if use]
    folder = Path("models") / name
    folder.mkdir(exist_ok=True)
    p = folder / "rows.bin"
    p.write_bytes(
        t.cat([(b * 10 + 50).round(), (g * 70).round()], dim=1).byte().numpy().tobytes()
    )
    m = dict(
        d=d,
        name=name,
        v=v,
        out=out,
        head=snapshot[1].tolist(),
        bias=snapshot[2].tolist(),
        step=snapshot[3],
        validation=snapshot[4:6],
        mix=snapshot[6].tolist(),
        public=count,
        public_seconds=duration,
        qa=processed,
        qa_seconds=elapsed,
        steps=steps,
        parameters=int(mask.sum()) + 489,
        allocated=n * 96 + 489,
        omitted_rows=n - len(v),
        fixed_slots=len(v) * 96 - int(mask.sum()),
        active_upper_bound=96 + 489,
        qa_rows=len(active),
        digest=hashlib.sha256(p.read_bytes()).hexdigest(),
    )
    (folder / "model.json").write_text(json.dumps(m, separators=(",", ":")))
    t.set_num_threads(2)


if __name__ == "__main__":
    train("NanoV5", "--extended" in sys.argv)
