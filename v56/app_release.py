"""Assemble the signed shared workflow for payload checks and the test download."""

import hashlib, shutil
from pathlib import Path
from v56.app import generate, KEY
from v56.weights import names, dest

TAG = "v5.6.0-preview.2"
URL = "https://github.com/lolcaken/ShortcutLM/releases/download/" + TAG + "/"
publish = Path(".cache/56/shared")


def package():
    generate()
    release = Path("shortcuts/release")
    raw = b"".join(p.read_bytes() for p in sorted((release / "56app").glob("Shared.*")))
    assert (
        raw.startswith(b"AEA1")
        and hashlib.sha256(raw).hexdigest()
        == "3fb674b7a3602d97d98b4105c1828ab486ddf845fe032fd952c57dad9cf2d77f"
    )
    signed = release / (KEY + ".shortcut")
    if signed.exists():
        assert signed.read_bytes() == raw
    else:
        signed.write_bytes(raw)
    publish.mkdir(parents=True, exist_ok=True)
    files = {
        "ShortcutLM56.shortcut": signed,
        **{n + "56.weights.txt": dest / (n + "56.weights.txt") for n in names},
    }
    for f in ["NOTICE", "Apache-2.0.txt", "manifest.json"]:
        files[f] = Path("v56", f)
    sums = []
    for f, path in sorted(files.items()):
        shutil.copyfile(path, publish / f)
        sums.append(hashlib.sha256(path.read_bytes()).hexdigest() + "  " + f)
    (publish / "SHA256SUMS").write_text("\n".join(sums) + "\n")
    assert set(files) | {"SHA256SUMS"} == {f.name for f in publish.iterdir()}


if __name__ == "__main__":
    package()
