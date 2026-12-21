"""Rebuild sources, assemble signed artifacts and prepare a clean release directory."""

from v56.build import assemble
from v56.weights import *
from pathlib import Path
import shutil, sys


def package():
    publish = Path(".cache/56/publish")
    publish.mkdir(exist_ok=True, parents=True)
    source = Path("shortcuts/release")
    files = {}
    for name in widths:
        key = "Family" + name + "56"
        data = b"".join(
            f.read_bytes() for f in sorted((source / "56").glob(key + ".*"))
        )
        assert data.startswith(b"AEA1")
        signed = source / (key + ".shortcut")
        if signed.exists():
            assert signed.read_bytes() == data
        else:
            signed.write_bytes(data)
        files[name + "56.shortcut"] = signed
    for n in names:
        key = n + "56.weights.txt"
        files[key] = dest / key
    for f in ["manifest.json", "NOTICE", "Apache-2.0.txt"]:
        files[f] = Path("v56", f)
    sums = []
    for name, path in sorted(files.items()):
        shutil.copyfile(path, publish / name)
        sums.append(hashlib.sha256(path.read_bytes()).hexdigest() + "  " + name)
    (publish / "SHA256SUMS").write_text("\n".join(sums) + "\n")
    assert {p.name for p in publish.iterdir()} == set(files) | {"SHA256SUMS"}


if __name__ == "__main__":
    assemble()
    package()
