"""Download the pinned public checkpoints, retaining weights outside Git."""

import hashlib, json, os, subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

teachers = json.loads(Path("v56/teachers.json").read_text())
root = Path(os.environ.get("SLM_TEACHERS", ".cache/56/teachers"))


def fetch(t):
    folder = root / t["repo"].split("/")[1]
    folder.mkdir(exist_ok=True, parents=True)
    for file in ("config.json", "tokenizer.json", "model.safetensors"):
        path = folder / file
        if not path.exists():
            url = f"https://huggingface.co/{t['repo']}/resolve/{t['revision']}/{file}"
            subprocess.run(
                ["curl", "--retry", "3", "-fsSL", url, "-o", str(path) + ".part"],
                check=True,
            )
            Path(str(path) + ".part").replace(path)
        with path.open("rb") as f:
            sha = hashlib.file_digest(f, "sha256").hexdigest()
        assert sha == t["sha256" if file == "model.safetensors" else file], (
            path,
            sha,
            path.stat().st_size,
        )
        print(path, sha, flush=True)


if __name__ == "__main__":
    Path(".cache/56").mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(fetch, teachers))
