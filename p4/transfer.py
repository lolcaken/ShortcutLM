"""Tie lexicons through text. Score each word boundary through EOS with a causal teacher."""

from p4.teachers import *
from p4.data import build, resolve, tokens
from collections import Counter
import random


def project(m, vocab, outs):
    def rows(words):
        return t.stack([m.emb[m.encode(" " + w)].float().mean(0) for w in words])

    h = rows(vocab + outs)
    h[len(vocab)] = m.emb[m.cfg["eos_token_id"]].float()
    h = F.normalize(h - h.mean(0))
    _, e = t.linalg.eigh(h.T @ h)
    x = h @ e.flip(1)[:, :48]
    return x, {
        str(d): round(float(x[:, :d].square().sum() / h.square().sum()), 5)
        for d in (12, 20, 28, 36)
    }


def targets(m, train, outs, index):
    # Compute soft distributions for all word steps of each picked sequence.
    # Score the first teacher piece of each word conditional on ALL earlier pieces.
    rows = []
    for i in index:
        q, a = train[i]
        prefix = m.prompt(q)
        bounds = []
        for j, w in enumerate(a.split()):
            bounds.append(len(prefix) - 1)
            prefix += m.encode((" " if j else "") + resolve(q, w))
        rows.append((i, prefix, bounds + [len(prefix) - 1]))
    rows.sort(key=lambda x: len(x[1]))

    def firsts(space):
        return [
            m.cfg["eos_token_id"] if not i else m.encode(space + w)[0]
            for i, w in enumerate(outs)
        ]

    ids = t.tensor([firsts(""), firsts(" ")])
    freq = t.stack([t.tensor([Counter(v)[j] for j in v]) for v in ids.tolist()]).float()
    emb = m.emb[ids].float()
    score = {}
    for l in range(0, len(rows), 16):
        group = rows[l : l + 16]
        n = len(group[-1][1])
        h = m.forward(t.tensor([p + [0] * (n - len(p)) for i, p, b in group]))
        for k, (i, p, b) in enumerate(group):
            z = h[k, b]
            logits = t.cat([z[:1] @ emb[0].T, z[1:] @ emb[1].T])
            logits[0] -= freq[0].log()
            logits[1:] -= freq[1].log()
            for j, w in enumerate(outs):
                if w.startswith("#"):
                    logits[:, j] = -1000
            score[i] = logits.half()
    return score


def prepare(i):
    train, valid, vocab, outs = build()
    start = time.monotonic()
    m = Talk(i)
    x, energy = project(m, vocab, outs)
    by_answer = {}
    for j, (q, a) in enumerate(train):
        if not a.startswith("#"):
            by_answer.setdefault(a, []).append(j)
    rng = random.Random(567)
    index = [j for v in by_answer.values() for j in rng.sample(v, min(2, len(v)))]
    y = targets(m, train, outs, index)
    report = dict(
        model=m.name,
        rows=len(index),
        steps=sum(len(s) for s in y.values()),
        energy=energy,
        seconds=time.monotonic() - start,
    )
    print(report, flush=True)
    (B / f"transfer{i}.json").write_text(json.dumps(report, indent=2) + "\n")
    t.save(
        dict(
            x=x,
            y=y,
            vocab=vocab,
            outs=outs,
            train=hashlib.sha256((P / "train.jsonl").read_bytes()).hexdigest(),
        ),
        C / f"transfer{i}.pt",
    )


if __name__ == "__main__":
    for i in map(int, sys.argv[1:]):
        prepare(i)
