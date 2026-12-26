"""Prepare only a test candidate. scripts/verify.py checks decoded signed contents on macOS."""

import shutil, plistlib
from p4.native import generate, ICON
from p4.runtime import *

release = Path("shortcuts/release")
publish = Path(".cache/p4/release")
sha = "b3747f82c59442428ce7cf13ee845d031da1cb368100615f9f4da8488daab027"


def package():
    generate()
    data = b"".join(f.read_bytes() for f in sorted((release / "564").glob("Shared.*")))
    assert hashlib.sha256(data).hexdigest() == sha and data.startswith(b"AEA1")
    signed = release / (KEY + ".shortcut")
    if signed.exists():
        assert signed.read_bytes() == data
    else:
        signed.write_bytes(data)
    assert (
        plistlib.loads(Path("shortcuts/generated", KEY + ".shortcut").read_bytes())[
            "WFWorkflowIcon"
        ]
        == ICON
    )
    publish.mkdir(parents=True, exist_ok=True)
    files = {
        "ShortcutLM56.shortcut": signed,
        "manifest.json": P / "family.json",
        "NOTICE": P / "NOTICE",
        "Apache-2.0.txt": Path("v56/Apache-2.0.txt"),
        "sources.json": P / "sources.json",
        "P4.md": Path("docs/P4.md"),
    }
    for n in ["ShortcutLM", *FAMILY]:
        for ext in ["png", "svg"]:
            name = n + "." + ext
            files[name] = Path("docs/brand", name)
    for n, m in manifest().items():
        files[m["file"]] = dest / m["file"]
        name = m["id"] + ".checkpoint.json.gz"
        (publish / name).write_bytes(
            b"".join(
                f.read_bytes() for f in sorted(P.glob(checkpoint(n) + ".json.gz.*"))
            )
        )
        assert json.loads(gzip.decompress((publish / name).read_bytes())) == load(
            checkpoint(n)
        )
        files[name] = publish / name
    files["memory.json.gz"] = P / "writer.json.gz"
    for fn in [
        "dialogues.md",
        "examples.md",
        "native.json",
        "selection.json",
        "reserve.json",
    ]:
        files[fn] = B / fn
    for name, path in files.items():
        if publish / name != path:
            shutil.copyfile(path, publish / name)
    (publish / "SHA256SUMS").write_text(
        "".join(
            hashlib.sha256((publish / f).read_bytes()).hexdigest() + "  " + f + "\n"
            for f in sorted(files)
        )
    )
    assert set(files) | {"SHA256SUMS"} == {p.name for p in publish.iterdir()}


if __name__ == "__main__":
    package()
