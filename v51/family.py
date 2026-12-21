"""5.1 family refresh. Separate filenames keep the original candidates reproducible."""

from v51.automatic import verify
from v51.package import compact, dest
from v51.rows import *
from v4.build import has
from v51.spec import widths
from pathlib import Path
import hashlib

TAG = "v5.1.0-family.1"
BASE = "https://github.com/lolcaken/ShortcutLM/releases/download/" + TAG + "/"


def pack(name):
    # The dedicated engine already contains the output head and mixing constants.
    from v51.spec import load

    m = load(name)
    doc = dict(format=3, width=m["d"], params=m["parameters"], outputs=m["out"])
    for key, row in m["rows"].items():
        key = "k" + (key.replace("_", "-", 1) if key[1:2] == "_" else key)
        assert key not in doc
        doc[key] = compact({"n": list(row)})
    data = compact(doc).encode()
    dest.mkdir(exist_ok=True, parents=True)
    (dest / (name + ".weights.txt")).write_bytes(data)
    meta = dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
    return meta


def notify(name, body):
    emit(
        "notification",
        WFNotificationActionTitle=name + " · ShortcutLM 5.1",
        WFNotificationActionBody=body,
        WFNotificationActionSound=False,
    )


def setup(name):
    meta = json.loads(Path("v51/family.json").read_text())[name]
    expected = meta["sha256"]
    cache = f"ShortcutLM-{name}-51-{expected[:8]}.txt"

    def read():
        return emit(
            "documentpicker.open",
            WFGetFilePath=cache,
            WFShowFilePicker=False,
            WFGetFolderContents=False,
            WFFile={
                "fileLocation": {"relativeSubpath": ""},
                "filename": "Shortcuts",
                "displayName": "Shortcuts",
            },
            WFFileErrorIfNotFound=False,
        )

    notify(name, "Checking the saved model…")
    put("verified", number(0))
    file = read()
    with has(file):
        verify(file, expected)
        with cond("$verified", 4, 0):
            with menu(
                "Saved weights failed verification. Replace them?",
                ["Download again", "Cancel"],
            ) as choice:
                choice("Download again")
                put("verified", number(0))
                choice("Cancel")
                emit("exit")
    with cond("$verified", 4, 0):
        notify(
            name,
            f"Downloading {meta['bytes']/1e6:.1f} MB from GitHub. Keep Shortcuts open.",
        )
        remote = emit(
            "downloadurl", WFURL=BASE + name + ".weights.txt", WFHTTPMethod="GET"
        )
        notify(name, "Download complete. Checking the model…")
        verify(remote, expected)
        with cond("$verified", 4, 0):
            show(
                "Download verification failed. Nothing saved. Check the connection and retry. Received $actual"
            )
            emit("exit")
        emit(
            "documentpicker.save",
            WFInput=attach("$source"),
            WFAskWhereToSave=False,
            WFFileDestinationPath=cache,
            WFSaveFileOverwrite=True,
        )
        # Use verified in-memory bytes immediately. Validate disk bytes on next launch.
    notify(name, "Opening verified weights…")
    put("weights", parse("$source"))
    put("source", txt(" "))
    guard(value("$weights", "format"), 3, "Package format")
    guard(value("$weights", "width"), widths[name], "Model width")
    put("params", value("$weights", "params"))
    put("model", txt(name))
    put("width", number(widths[name]))


def assemble():
    from v51.build import generate

    for name in widths:
        generate(name, family=True)
        key = "Family" + name + "51"
        part = Path("shortcuts/release/51", key + ".00")
        if part.exists():
            Path("shortcuts/release", key + ".shortcut").write_bytes(part.read_bytes())


if __name__ == "__main__":
    listing = {n: pack(n) for n in widths}
    f = Path("v51/family.json")
    if f.exists():
        assert json.loads(f.read_text()) == listing
    else:
        f.write_text(json.dumps(listing, indent=2) + "\n")
    assemble()
