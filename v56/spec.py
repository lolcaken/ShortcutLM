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
    raw = gzip.decompress(Path(f"models/{name}56/checkpoint.json.gz").read_bytes())
    return json.loads(raw)


def predict(model, query, **kwargs):
    return decode(model, norm(query), **kwargs)
