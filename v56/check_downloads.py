"""Compare public HTTP responses with local release bytes, including CDN copies."""

import hashlib, json, subprocess, sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from v56.weights import CDN

release = "https://github.com/lolcaken/ShortcutLM/releases/download/v5.6.0-preview.1/"


def verify(pair):
    base, file = pair
    data = subprocess.check_output(
        ["curl", "--max-time", "90", "--retry", "2", "-fsSL", base + file.name]
    )
    assert data == file.read_bytes(), (file, len(data))
    print(file.name, len(data), "OK", flush=True)


if __name__ == "__main__":
    jobs = [
        (CDN, p) for p in sorted(Path("shortcuts/packages").glob("*56.weights.txt"))
    ]
    assert len(jobs) == 6
    if "--release" in sys.argv:
        files = list(Path(".cache/56/publish").iterdir())
        assert len(files) >= 10
        jobs += [(release, f) for f in files]
    if "--shared" in sys.argv:
        from v56.app_release import publish, URL

        assets = sorted(publish.iterdir())
        assert len(assets) == 11
        jobs += [(URL, f) for f in assets]
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(verify, jobs))
