import re, json
from pathlib import Path

widths = {"Nano": 48, "Micro": 64, "Experimental": 96}
pattern = r"[a-z]+|[0-9]{1,2}|[^\x00-\x7f\s]"


def words(q):
    return re.findall(pattern, q.lower())


def route(last, w, ix):
    for key in ([last + "_" + w] if last else []) + [w, "~" + w[0], "~"]:
        if key in ix:
            return key
    raise ValueError("Missing unknown embedding")


def encode(q, ix):
    tokens = words(q) or ["~"]
    return [
        ix[route(tokens[j - 1][0] if j else "", w, ix)] for j, w in enumerate(tokens)
    ]


def load(name):
    p = Path("models", name + "51")
    m = json.loads((p / "model.json").read_text())
    import gzip, hashlib

    raw = gzip.decompress(b"".join(x.read_bytes() for x in sorted(p.glob("rows.gz.*"))))
    assert hashlib.sha256(raw).hexdigest() == m["sha256"]
    d = 2 * m["d"]
    assert len(raw) == len(m["v"]) * d and max(raw) <= 99
    m["rows"] = {w: raw[i * d : (i + 1) * d] for i, w in enumerate(m["v"])}
    return m
