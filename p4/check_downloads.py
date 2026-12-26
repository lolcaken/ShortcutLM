"""Verify release assets by downloading the actual bytes."""

import sys, subprocess
from p4.runtime import *

url = "https://github.com/lolcaken/ShortcutLM/releases/download/" + TAG + "/"


def verify(url, data):
    print(url, flush=True)
    raw = subprocess.check_output(
        ["curl", "-fsSL", "--max-time", "90", "--retry", "3", url]
    )
    assert raw == data, (len(raw), hashlib.sha256(raw).hexdigest())


if __name__ == "__main__":
    if "--release" in sys.argv:
        for f in sorted(Path(".cache/p4/release").iterdir()):
            verify(url + f.name, f.read_bytes())
    else:
        for m in manifest().values():
            verify(m["cdn"] + m["file"], (dest / m["file"]).read_bytes())
