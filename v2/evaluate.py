"""Deterministic reply evaluation. All decisions before test use the validation set."""

from training.evaluate import load
from v2.train import tasks, sets, ce, plans
from pathlib import Path
import torch as t, collections, math, random, time, json, sys

t.set_num_threads(2)
splits, val, test = tasks()


def active(v):
    words = {w for q, a in sum(splits.values(), []) for w in a.split()}
    return [3] + [i for i, w in enumerate(v) if w in words]


@t.no_grad()
def decode(m, v, qs, allowed, temp=0):
    idx = {w: i for i, w in enumerate(v)}
    seqs = [[1] + [idx.get(w, 4) for w in q.split()] + [2] for q in qs]
    lengths = t.tensor(list(map(len, seqs)))
    ids = t.zeros((len(qs), max(lengths) + 5), dtype=t.long)
    for i, s in enumerate(seqs):
        ids[i, : len(s)] = t.tensor(s)
    cols = t.arange(len(qs))
    rng = t.Generator().manual_seed(550)
    for j in range(min(5, m.p.num_embeddings - int(lengths.max()) + 1)):
        z = m(ids[:, : int(lengths.max()) + j])[cols, lengths + j - 1][:, allowed]
        chosen = (
            t.multinomial((z / temp).softmax(-1), 1, generator=rng).flatten()
            if temp
            else z.argmax(1)
        )
        ids[cols, lengths + j] = t.tensor(allowed)[chosen]
    out = []
    for s, n in zip(ids.tolist(), lengths.tolist()):
        a = [i for i in s[n : n + 5] if i]
        out.append(" ".join(v[i] for i in a[: a.index(3) if 3 in a else 5]))
    return out


def quant(w, bits):
    limit = 2 ** (bits - 1) - 1
    scale = w.abs().amax(1, keepdim=True).clamp_min(1e-8) / limit
    return (w / scale).round() * scale


def exact(y, p):
    return sum(a == b for a, b in zip(y, p))


def run(name):
    m, v, l = load(name)
    upgraded = name.endswith("2")
    trainq = {q for q, a in sum(splits.values(), [])}
    tok = lambda q: tuple(w if w in v else "?" for w in q.split())
    if upgraded:
        trainids = {tok(q) for q in trainq}
        assert not trainids & {tok(q) for q, a in val}
        assert not trainids & {tok(q) for c, q, a in test}
        assert not {tok(q) for q, a in val} & {tok(q) for c, q, a in test}
    candidates = [3] + list(range(5, len(v)))
    result = {
        "parameters": sum(p.numel() for p in m.parameters()),
        "vocabulary": len(v),
    }
    if upgraded:
        qs, ys = zip(*val)
        va = sets(v, val)
        opts = active(v)
        base = decode(m, v, qs, candidates)
        stats = {"full": exact(ys, base)}
        w = m.state_dict()
        best = (1e6, None)
        for bits in [32, 8, 4]:
            trial = load(name)[0]
            state = w if bits == 32 else {k: quant(a, bits) for k, a in w.items()}
            trial.load_state_dict(state)
            z = decode(trial, v, qs, opts)
            loss = ce(trial, va, True).item()
            stats[str(bits)] = [exact(ys, z), loss, exact(base, z)]
            if bits == 32 or (
                bits == 8 and loss <= best[0] + 0.005 and exact(ys, z) >= stats["32"][0]
            ):
                best = (loss, bits)
        bits = best[1]
        if bits < 32:
            m.load_state_dict({k: quant(a, bits) for k, a in w.items()})
        stats["samples"] = {
            str(tau): exact(ys, decode(m, v, qs, opts, tau)) for tau in [0, 0.5, 1.0]
        }
        result.update(
            validation=stats, bits=bits, outputs=len(opts), ppl=math.exp(best[0])
        )
        folder = Path("models") / name
        # Compact deployment export uses the same weights as the benchmark.
        cfg = dict(
            v=v,
            l=l,
            h=m.blocks[0].h,
            b=len(m.blocks),
            d=m.e.embedding_dim,
            allowed=opts,
            bits=bits,
        )
        cfg["w"] = {k: a.tolist() for k, a in m.state_dict().items()}
        import gzip

        (folder / "native.json.gz").write_bytes(
            gzip.compress(json.dumps(cfg, separators=(",", ":")).encode(), mtime=0)
        )
        candidates = opts
    cats, qs, ys = zip(*test)
    out = decode(m, v, qs, candidates)
    result.update(
        correct=exact(out, ys),
        total=len(test),
        repeat=sum(any(a == b for a, b in zip(s.split(), s.split()[1:])) for s in out),
        empty=out.count(""),
        oov=sum(w not in v for q in qs for w in q.split()),
    )
    result["categories"] = {
        c: [sum(a == b for a, b, k in zip(out, ys, cats) if k == c), cats.count(c)]
        for c in sorted(set(cats))
    }
    t.set_num_threads(1)
    with t.no_grad():
        x = t.tensor([[1, v.index("hello"), 2]])
        for _ in range(10):
            m(x)
        start = time.perf_counter()
        for _ in range(500):
            m(x)
        result["cpu_ms"] = (time.perf_counter() - start) * 2
    t.set_num_threads(2)
    print(name, result, flush=True)
    Path("benchmarks/" + name + ".json").write_text(json.dumps(result, indent=2))
    return out


if __name__ == "__main__":
    names = ["nano", "nano2", "micro", "micro2", "experimental", "experimental2"]
    if len(sys.argv) > 1:
        names = sys.argv[1:]
    outputs = [run(name) for name in names]
    import csv

    with open("benchmarks/answers.tsv", "w") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerow(["category", "question", "expected"] + names)
        for row, answers in zip(test, zip(*outputs)):
            writer.writerow(list(row) + list(answers))
