"""5.1 family refresh. Separate filenames keep the original candidates reproducible."""

from v51.package import compact, dest
from v51.rows import *
from v4.build import has
from v51.spec import widths
from pathlib import Path
import hashlib

TAG = "v5.1.0-family.7"
BASE = "https://github.com/lolcaken/ShortcutLM/releases/download/" + TAG + "/"


CDN = "https://cdn.jsdelivr.net/gh/lolcaken/ShortcutLM@weights-51-r1/distribution/"
CHUNK = 8_000_000


def urls(name, size):
    return [CDN + f"{name}-{i:02d}.txt" for i in range((size + CHUNK - 1) // CHUNK)]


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


def matches_digest(source, expected):
    # Keep the native Hash output, even when another action cannot coerce it.
    put("actual", digest(source))
    return count(matches("$actual", r"(?i)^\s*" + expected + r"\s*$"))


def check_hash_action():
    expected = hashlib.sha256(b"abc").hexdigest()
    with cond(matches_digest(txt("abc"), expected), 4, 0):
        show(
            "The Shortcuts SHA-256 self-test failed before download. Expected "
            + expected
            + " for abc. Hash output between brackets: [$actual]"
        )
        emit("exit")


def verify(file, expected, already_text=False):
    # Verify exactly the text provided to the model parser.
    source = file if already_text else emit("detect.text", WFInput=attach(file))
    put("source", source)
    put("verified", matches_digest("$source", expected))


def check_package_field(key, expected, label):
    field = value("$weights", key)
    # Dictionary Value is dynamically typed in Shortcuts. Match the exact
    # decimal header text, then compare the explicitly numeric Count result.
    field_text = txt(field)
    matched = matches(field_text, f"^{expected}$")
    with cond(count(matched), 4, 0):
        show(f"{label} failed. Expected {expected}, got [{field_text}].")
        emit("exit")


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

    check_hash_action()
    notify(name, "Checking the saved model…")
    put("verified", number(0))
    file = read()
    with has(file):
        verify(file, expected)
        with cond("$verified", 4, 0):
            show(
                "Saved weights failed verification. Choose a replacement or cancel to keep the file unchanged."
            )
    with cond("$verified", 4, 0):
        size = f"{meta['bytes']/1e6:.2f} MB"
        filename = name + ".weights.txt"
        with menu(
            f"{name} 5.1 • {size}\nCDN download time depends on Wi-Fi or mobile speed. For manual setup, select {filename} in Files.",
            ["Download weights", "Manual • Choose file", "Cancel"],
        ) as choice:
            choice("Download weights")
            part_hashes = json.loads(Path("v51/cdn_parts.json").read_text())[name]
            links = urls(name, meta["bytes"])
            for index, url in enumerate(links, 1):
                notify(
                    name,
                    f"Downloading part {index} of {len(links)} via CDN • {size} total",
                )
                remote = emit("downloadurl", WFURL=url, WFHTTPMethod="GET")
                with cond(matches_digest(remote, part_hashes[index - 1]), 4, 0):
                    show(
                        f"{name} CDN part {index} of {len(links)} failed raw response verification. Nothing saved. Hash output between brackets: [$actual]"
                    )
                    emit("exit")
                part = emit("detect.text", WFInput=attach(remote))
                with cond(count(matches(part, r"^.")), 4, 0):
                    show(
                        f"{name} CDN part {index} matched its checksum, but Get Text returned no text. Nothing saved."
                    )
                    emit("exit")
                emit("appendvariable", WFVariableName="cdnParts", WFInput=attach(part))
            notify(name, "Download complete. Checking the model…")
            assembled = emit(
                "text.combine",
                text=attach("$cdnParts"),
                WFTextSeparator="Custom",
                WFTextCustomSeparator="",
                **{"Show-text": True},
            )
            verify(assembled, expected, already_text=True)
            with cond("$verified", 4, 0):
                show(
                    "All CDN parts matched, but the assembled model failed verification. Nothing saved. Received SHA-256 $actual"
                )
                emit("exit")
            choice("Manual • Choose file")
            local = file_input()
            notify(name, "Checking the selected file…")
            verify(local, expected)
            choice("Cancel")
            emit("exit")
        with cond("$verified", 4, 0):
            show(
                f"Verification failed. Nothing saved. Download {filename} from the 5.1 family release and select it in Manual."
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
    check_package_field("format", 3, "Package format")
    check_package_field("width", widths[name], "Model width")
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
