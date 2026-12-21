"""Compare CDN bytes to the original SHA-256 before publishing the signed family."""

from concurrent.futures import ThreadPoolExecutor
import hashlib, json, subprocess
from pathlib import Path
from v51.family import urls, CHUNK


def download(url):
    return subprocess.check_output(
        ["curl", "--max-time", "120", "--retry", "2", "-fsSL", url]
    )


def check():
    with ThreadPoolExecutor(3) as pool:
        for name, meta in json.loads(Path("v51/family.json").read_text()).items():
            h = hashlib.sha256()
            links = urls(name, meta["bytes"])
            for i, block in enumerate(pool.map(download, links)):
                assert len(block) == min(CHUNK, meta["bytes"] - i * CHUNK), links[i]
                h.update(block)
            assert h.hexdigest() == meta["sha256"], name
            print(name, len(links), "parts verified", flush=True)


if __name__ == "__main__":
    check()
