"""Freeze all development choices before opening the user and blind evaluations."""

from p4.runtime import *


def freeze():
    src = collections.Counter()
    rows = [
        json.loads(line)
        for f in ("train", "recovery")
        for line in (P / (f + ".jsonl")).read_text().splitlines()
    ]
    for q, a in rows:
        if a.startswith("#"):
            k = int(a[1:])
            src[tokens(q)[-k - 1]] += 1
    support = sorted(w for w, count in src.items() if count >= 3)
    print("Predecessors of supervised copy targets", support)
    for n in NAMES:
        m = json.loads((P / ("tuned" + n + ".json")).read_text())
        m["source"] = support
        m["outputs"] = [(x if x != ".." else ".") for x in m["outputs"]]
        out = P / (n + ".json.gz")
        raw = gzip.compress(
            json.dumps(m, separators=(",", ":")).encode("ascii"), mtime=0
        )
        out.write_bytes(raw)
        print(n, len(raw))
    # The deployable manifest is created after conversation training.


if __name__ == "__main__":
    freeze()
