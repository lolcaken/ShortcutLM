"""Assemble and validate release assets using Python standard library only."""

from pathlib import Path
import hashlib, subprocess, sys, json
from v51.package import build, dest
from v51.spec import widths
from v51.diag import build as diag
from v51.build import generate

release = Path("shortcuts/release")


def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


def assemble():
    files = []
    for name in widths:
        f = Path("models", name + "51", "manifest.json")
        before = json.loads(f.read_text())
        build(name)
        assert json.loads(f.read_text()) == before
        files.append(dest / (name + "51.json"))
    diag()
    for name in list(widths) + ["Engine"]:
        generate(name, name == "Nano")
    generate("Micro", auto=True)
    auto = release / "MicroAuto51.shortcut"
    binary = (release / "51/MicroAuto51.00").read_bytes()
    if auto.exists():
        assert auto.read_bytes() == binary
    else:
        auto.write_bytes(binary)
    for key in [n + "51" for n in list(widths) + ["Engine"]] + [
        "ShortcutLM-Diagnostics"
    ]:
        f = release / (key + ".shortcut")
        raw = b"".join(
            x.read_bytes() for x in sorted((release / "51").glob(key + ".*"))
        )
        assert raw[:4] == b"AEA1"
        if f.exists():
            assert f.read_bytes() == raw
        else:
            f.write_bytes(raw)
        files.append(f)
    files.append(Path("v51/probe.json"))
    listing = "".join(sha(f) + "  " + f.name + "\n" for f in files)
    sums = Path("v51/SHA256SUMS")
    if sums.exists():
        assert sums.read_text() == listing
    else:
        sums.write_text(listing)


if __name__ == "__main__":
    assemble()
