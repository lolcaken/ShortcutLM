"""Shared subword boundaries, compact trained representation and reference adapter."""

from pathlib import Path
import json, re, gzip, hashlib
from v51.spec import route
from v51.predict import predict as decode

widths = {"Nano": 32, "Micro": 48, "Experimental": 64}
pattern = r"[a-z]{4,}?(?=(?:ing|ness|ed|ly)\b)|[a-z]+|[0-9]{1,2}|[^\x00-\x7f\s]"


def tokenize(s):
    return re.findall(pattern, s.lower())


def norm(s):
    return " ".join(tokenize(s))


def load(name):
    base = name.removesuffix("Direct")
    path = Path("models", base + "56" + ("direct" if name != base else ""))
    data = b"".join(f.read_bytes() for f in sorted(path.glob("checkpoint.json.gz.*")))
    raw = gzip.decompress(data or (path / "checkpoint.json.gz").read_bytes())
    return json.loads(raw)


def predict(model, query, **kwargs):
    return decode(model, norm(query), **kwargs)


def write_parts(path, data):
    step = 180000
    for i, k in enumerate(range(0, len(data), step)):
        (path / f"checkpoint.json.gz.{i:02d}").write_bytes(data[k : k + step])
    for f in path.glob("checkpoint.json.gz.*"):
        if int(f.suffix[1:]) * step >= len(data):
            f.unlink()
