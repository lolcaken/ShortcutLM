"""Recreate the exact 5.1 source subset without downloading the old pretraining corpus."""

import gzip, hashlib, json
from pathlib import Path
from v51.curriculum import public, p


def restore():
    p.mkdir(parents=True, exist_ok=True)
    custom = gzip.decompress(Path("v51/custom.jsonl.gz").read_bytes())
    out = json.loads(Path("models/Nano51/model.json").read_text())["out"]
    v = set(out)
    rows = {q: (a, g) for q, a, g in map(json.loads, custom.splitlines())}
    for q, a in public():
        if set(a.split()) <= v:
            rows.setdefault(q, (a, "commonsenseqa"))
    data = "".join(
        json.dumps([q, a, g], separators=(",", ":")) + "\n"
        for q, (a, g) in rows.items()
    ).encode()
    assert (
        hashlib.sha256(data).hexdigest()
        == "a84dc0da9842f80e2ac6ea094f027f1a112987e4ae0c1a81d787e0dca93e5532"
    ), len(rows)
    (p / "all.jsonl").write_bytes(data)
    (p / "out.json").write_text(json.dumps(out))


if __name__ == "__main__":
    restore()
