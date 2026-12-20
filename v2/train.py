from v2.data import *
from training.model import *
from training.tokenizer import fit
import time, math, sys, functools

t.set_num_threads(2)
splits, val, test = tasks()
rows = sum(splits.values(), [])
reserved = {q for _, q, _ in test} | {q for q, a in val}


@functools.cache
def corpus():
    return [s for s in stories() if s not in reserved]


@functools.cache
def prepare(n, style):
    p = cache / f"{n}-{style}.pt"
    if p.exists():
        return t.load(p, weights_only=True)
    lines = corpus()
    storycounts = collections.Counter(w for s in lines for w in s.split())
    counts = collections.Counter(w for q, a in rows for w in (q + " " + a).split())
    for q, a in rows:
        for w in a.split():
            counts[w] += 10
    if style == "blend":
        counts.update({k: c / 120 for k, c in storycounts.items()})
    v = fit([], 5) + [w for w, _ in counts.most_common(n - 5)]
    v += [w for w, _ in storycounts.most_common() if w not in v][: n - len(v)]
    ix = {a: i for i, a in enumerate(v)}
    ids = []
    for s in lines:
        words = [ix.get(x, 4) for x in s.split()]
        if words.count(4) <= len(words) * 0.4:
            ids.extend([1] + words + [3])
    pool = t.tensor(ids)
    print(n, style, len(ids), flush=True)
    t.save((v, pool), p)
    return v, pool


def sets(v, rows):
    ix = {a: i for i, a in enumerate(v)}

    def encode(q):
        return [ix.get(w, 4) for w in q.split()]

    seq = [[1] + encode(q) + [2] + encode(a) + [3] for q, a in rows]
    return nn.utils.rnn.pad_sequence([t.tensor(x) for x in seq], batch_first=True)


def ce(model, z, qa):
    x = z[:, :-1]
    y = z[:, 1:]
    h = norm(model.blocks(model.e(x) + model.p(t.arange(x.size(1)))))
    if qa:
        mask = (x.eq(2).cumsum(1) > 0) & (y != 0)
        return nn.functional.cross_entropy(model.out(h[mask]), y[mask])
    return nn.functional.cross_entropy(model.out(h).transpose(1, 2), y, ignore_index=4)


def pilot():
    for n, d, h, l, b, lr, style, tie in [
        (256, 16, 1, 24, 1, 0.01, "task", False),
        (256, 16, 1, 24, 1, 0.01, "blend", False),
        (256, 16, 1, 24, 1, 0.01, "task", True),
        (256, 16, 1, 24, 1, 0.003, "task", False),
        (384, 16, 1, 24, 1, 0.01, "task", False),
        (384, 24, 2, 32, 1, 0.01, "task", False),
        (384, 24, 2, 32, 2, 0.01, "task", False),
    ]:
        v, _ = prepare(n, style)
        t.manual_seed(48)
        m = LM(n, d, h, l, b)
        if tie:
            m.out.weight = m.e.weight
        opt = t.optim.AdamW(m.parameters(), lr=lr)
        tr = sets(v, rows)
        va = sets(v, val)
        for i in range(140):
            opt.zero_grad()
            loss = ce(m, tr[t.randint(len(tr), (96,))], True)
            loss.backward()
            opt.step()
        print(
            n,
            d,
            h,
            l,
            b,
            lr,
            style,
            tie,
            round(ce(m, va, True).item(), 4),
            sum(p.numel() for p in m.parameters()),
            flush=True,
        )


if __name__ == "__main__" and sys.argv[1] == "pilot":
    pilot()

plans = {
    "nano2": (368, 16, 1, 24, 1, 4500000, 0.011),
    "micro2": (448, 32, 2, 40, 2, 5200000, 0.006),
    "experimental2": (704, 48, 3, 64, 2, 10200000, 0.004),
}


def train(name):
    n, d, h, l, b, budget, lr = plans[name]
    v, pool = prepare(n, "task")
    folder = Path("models") / name
    folder.mkdir(exist_ok=True)
    t.manual_seed(42)
    model = LM(n, d, h, l, b)
    va = sets(v, val)
    checkpoint = cache / (name + ".pt")
    history = []
    saved = None
    if checkpoint.exists():
        saved = t.load(checkpoint, weights_only=True)
        history = saved["history"]
        model.load_state_dict(saved["model"])
        t.set_rng_state(saved["rng"])

    def report(stage, words, step, elapsed, best, beststep):
        return dict(
            stage=stage,
            tokens=words,
            step=step,
            seconds=elapsed,
            best=best,
            beststep=beststep,
        )

    for stage, frac in enumerate([0.43, 0.10, 0.14, 0.12, 0.21], 1):
        if len(history) >= stage:
            continue
        qa = stage > 1
        if qa:
            current = splits[stage]
            mix = (
                current * 2 + sum([splits[j] for j in range(2, stage)], [])
                if stage < 5
                else rows + current
            )
            tr = sets(v, mix)
            valid = va
        else:
            valid = pool[: 128 * (l + 1)].view(128, l + 1)
            pool = pool[128 * (l + 1) :]
        opt = t.optim.AdamW(model.parameters(), lr=lr)
        words = step = stale = beststep = 0
        elapsed = 0.0
        best = 1e9
        if saved and saved["stage"] == stage:
            opt.load_state_dict(saved["opt"])
            t.set_rng_state(saved["rng"])
            words, step, elapsed, best, beststep, stale = [
                saved[k]
                for k in ("tokens", "step", "seconds", "best", "beststep", "stale")
            ]
        start = time.perf_counter()
        goal = budget * frac
        while words < goal:
            ratio = words / goal
            opt.param_groups[0]["lr"] = (
                lr
                * min(1, (step + 1) / 12)
                * (0.2 + 0.8 * math.cos(ratio * math.pi / 2) ** 2)
            )
            opt.zero_grad()
            for _ in range(2):
                z = (
                    tr[t.randint(len(tr), (128,))]
                    if qa
                    else pool[
                        t.randint(len(pool) - l - 1, (max(16, 1536 // l), 1))
                        + t.arange(l + 1)
                    ]
                )
                words += int(z[:, 1:].ne(0).sum())
                loss = ce(model, z, qa) / 2
                loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1)
            opt.step()
            step += 1
            if step % 40 == 0 or words >= goal:
                with t.no_grad():
                    score = float(ce(model, valid, qa))
                if score < best:
                    best = score
                    beststep = step
                    stale = 0
                    t.save(model.state_dict(), cache / (name + str(stage) + ".best.pt"))
                else:
                    stale += 1
                info = report(
                    stage,
                    words,
                    step,
                    elapsed + time.perf_counter() - start,
                    best,
                    beststep,
                )
                print(
                    name,
                    stage,
                    words,
                    round(score, 4),
                    round(info["seconds"], 2),
                    flush=True,
                )
                done = words >= goal or (stale >= 8 and ratio > 0.82)
                if done:
                    model.load_state_dict(
                        t.load(
                            cache / (name + str(stage) + ".best.pt"), weights_only=True
                        )
                    )
                    history.append(info)
                t.save(
                    dict(
                        **info,
                        model=model.state_dict(),
                        opt=opt.state_dict(),
                        history=history,
                        rng=t.get_rng_state(),
                        stale=stale,
                    ),
                    checkpoint.with_suffix(".tmp"),
                )
                checkpoint.with_suffix(".tmp").replace(checkpoint)
                if done:
                    break
        (folder / "report.json").write_text(json.dumps(history, indent=2))
    (folder / "vocab.json").write_text(json.dumps(v))
    t.save(model.state_dict(), folder / "weights.pth")
    (folder / "model.json").write_text(
        json.dumps(
            dict(
                v=v,
                d=d,
                h=h,
                l=l,
                b=b,
                w={k: p.tolist() for k, p in model.state_dict().items()},
            ),
            separators=(",", ":"),
        )
    )


if __name__ == "__main__" and sys.argv[1] != "pilot":
    for name in sys.argv[1:]:
        train(name)
