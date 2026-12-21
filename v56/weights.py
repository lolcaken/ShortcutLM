"""SLMWeights. Versioned, integrity-checked JSON with lazy vector decoding."""

from v56.spec import *
from v51.package import compact, dest
import math

CDN = "https://cdn.jsdelivr.net/gh/lolcaken/ShortcutLM@weights-56-r1/distribution/"
names = [n + s for n in widths for s in ("", "Direct")]


def pack(name):
    m = load(name)
    d = m["d"]
    assert len(m["mix"]) == d and len(m["head"]) == len(m["bias"]) == 12
    assert all(len(r) == d for r in m["head"])
    assert all(
        math.isfinite(v) and abs(v) < 100
        for r in [m["mix"], m["bias"], *m["head"]]
        for v in r
    )
    assert len(set(m["out"])) == 2048 and all(w.strip() for w in m["out"])
    assert "~" in m["rows"]
    doc = dict(format=56, width=d, params=m["parameters"], outputs=m["out"])
    for key, row in m["rows"].items():
        k = "k" + (key.replace("_", "-", 1) if key[1:2] == "_" else key)
        assert k not in doc and len(row) == 2 * d
        assert all(type(x) == int and 0 <= x <= 99 for x in row)
        doc[k] = compact({"n": row})
    raw = compact(doc).encode("ascii")
    dest.mkdir(parents=True, exist_ok=True)
    file = name + "56.weights.txt"
    (dest / file).write_bytes(raw)
    return dict(
        file=file,
        width=d,
        rows=len(m["rows"]),
        bytes=len(raw),
        sha256=hashlib.sha256(raw).hexdigest(),
        parameters=m["parameters"],
    )


def manifest():
    f = Path("v56/manifest.json")
    doc = {n: pack(n) for n in names}
    if f.exists():
        assert json.loads(f.read_text()) == doc
    else:
        f.write_text(json.dumps(doc, indent=2) + "\n")
    return doc


if __name__ == "__main__":
    manifest()
