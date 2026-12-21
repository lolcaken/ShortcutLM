"""Download and compare public release bytes against the signed source registry."""

from pathlib import Path
import json, subprocess, hashlib, zipfile, concurrent.futures

registry = json.load(open("docs/registry.json"))
assert registry["published"]
out = Path(".cache/51/published")
out.mkdir(parents=True, exist_ok=True)


def verify(pair):
    name, asset = pair
    p = out / name
    subprocess.run(
        ["curl", "-fsSL", "--retry", "3", asset["url"], "-o", str(p)], check=True
    )
    if "sha256" in asset:
        assert hashlib.sha256(p.read_bytes()).hexdigest() == asset["sha256"]
    elif name == "SHA256SUMS":
        assert p.read_bytes() == Path("v51/SHA256SUMS").read_bytes()
    else:
        with zipfile.ZipFile(p) as z:
            assert z.testzip() is None
            for fn, entry in registry["files"].items():
                if "sha256" in entry and not entry.get("separate"):
                    assert (
                        hashlib.sha256(z.read("bundle/" + fn)).hexdigest()
                        == entry["sha256"]
                    )
    print(name, p.stat().st_size, flush=True)


with concurrent.futures.ThreadPoolExecutor(3) as pool:
    list(pool.map(verify, registry["files"].items()))
