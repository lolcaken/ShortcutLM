"""Reuse the pinned V5 stream, expanding context routing for non-core words."""

import numpy as np, json
from pathlib import Path
from v4.data import data
from v4.refine import extra

src = Path(".cache/v5")
dest = Path(".cache/51")


def make():
    v = json.loads((src / "vocab.json").read_text())
    vocab = [w for w in v if "_" not in w and w != "~"] + ["~"]
    ix = {w: i for i, w in enumerate(vocab)}
    ids = np.array([ix[w.split("_")[-1]] for w in v], dtype=np.int32)
    stream = np.memmap(src / "stream", dtype="<i4", mode="r").reshape(-1, 2)
    words = ids[stream[:, 0]]
    letters = np.array(
        [ord(w[0]) - 96 if w != "~" else 0 for w in vocab], dtype=np.int32
    )
    n = len(vocab)
    routes = words.copy()
    routes[1:] += n * letters[words[:-1]]
    counts = np.bincount(routes, minlength=27 * n).reshape(27, n)
    counts[0] = 0
    for w in set(w for q, a in data()[0] + extra() for w in q.split()) | {"~"}:
        if w in ix:
            counts[:, ix[w]] = 0
    order = np.argsort(-counts.ravel(), kind="stable")
    for name, limit in [("Micro", 78000), ("Experimental", 108000)]:
        p = dest / name
        p.mkdir(parents=True, exist_ok=True)
        keys = list(vocab)
        index = np.tile(np.arange(n, dtype=np.int32), 27)
        for k in order:
            if len(keys) >= limit or counts.ravel()[k] < 3:
                break
            index[k] = len(keys)
            keys.append(chr(96 + k // n) + "_" + vocab[k % n])
        out = np.memmap(p / "stream", dtype="<i4", mode="w+", shape=stream.shape)
        out[:, 0] = index[routes]
        out[:, 1] = stream[:, 1]
        out.flush()
        (p / "vocab.json").write_text(json.dumps(keys))
        print(name, len(keys), len(out), flush=True)


if __name__ == "__main__":
    make()
