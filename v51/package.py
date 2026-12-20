"""Deterministic JSON package builder. Can run on the release runner without torch."""

from v51.spec import *
import hashlib, sys
from v51.rows import numeric

dest = Path("shortcuts/packages")


def compact(x):
    return json.dumps(x, separators=(",", ":"), ensure_ascii=True)


def package(name):
    m = load(name)
    d = m["d"]
    meta = dict(
        format=2,
        width=d,
        outputs=m["out"],
        params=m["parameters"],
        coefficients=m["stored"],
        positions=m["positions"],
        model=name,
        revision=51,
    )
    for key, values in [("mix", m["mix"]), ("bias", m["bias"])] + [
        (f"h{i}", v) for i, v in enumerate(m["head"])
    ]:
        meta[key] = [round(x * 1000000) for x in values]
    # Parse the outer dictionary once and materialize just one numeric vector per step.
    for key, row in m["rows"].items():
        storage = key.replace("_", "-", 1) if key[1:2] == "_" else key
        assert "k" + storage not in meta
        meta["k" + storage] = compact({"n": numeric(row)})
    return meta


def build(name):
    dest.mkdir(exist_ok=True, parents=True)
    target = dest / (name + "51.json")
    doc = package(name)
    raw = compact(doc).encode()
    target.write_bytes(raw)
    manifest = dict(
        name=name,
        width=doc["width"],
        format=2,
        revision=51,
        parameters=doc["params"],
        bytes=len(raw),
        sha256=hashlib.sha256(raw).hexdigest(),
    )
    Path("models", name + "51", "manifest.json").write_text(
        json.dumps(manifest, indent=2)
    )
    print(name, len(raw), manifest["sha256"])


if __name__ == "__main__":
    for n in sys.argv[1:] or widths:
        build(n)
