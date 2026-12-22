"""Cache metadata and cards from source repositories. No remote model execution."""

from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import subprocess, json, hashlib, re

root = Path(".cache/p4/public")
root.mkdir(parents=True, exist_ok=True)


def get(name, url):
    f = root / name
    if not f.exists():
        subprocess.run(
            [
                "curl",
                "-fsSL",
                "--max-time",
                "45",
                "--retry",
                "2",
                url,
                "-o",
                str(f) + ".tmp",
            ],
            check=True,
        )
        Path(str(f) + ".tmp").replace(f)
    return f.read_bytes()


sets = [
    "HuggingFaceTB/smoltalk",
    "HuggingFaceTB/everyday-conversations-llama3.1-2k",
    "allenai/tulu-3-sft-mixture",
    "HuggingFaceH4/ultrachat_200k",
    "HuggingFaceTB/smollm-corpus",
    "HuggingFaceFW/fineweb-edu",
    "HuggingFaceTB/finemath",
    "HuggingFaceH4/ultrafeedback_binarized",
]


def lookup(repo):
    n = repo.split("/")[-1]
    if repo in sets or n == "smol-training-playbook":
        cat = "datasets" if repo in sets else "spaces"
        m = json.loads(
            get(n + ".json", "https://huggingface.co/api/" + cat + "/" + repo)
        )
        url = "https://huggingface.co/" + cat + "/" + repo
        rev = m["sha"]
        lic = m.get("cardData", {}).get("license")
        card = get(n + ".md", url + "/raw/" + rev + "/README.md")
        if n == "smol-training-playbook":
            get("playbook.mdx", url + "/raw/" + rev + "/app/src/content/article.mdx")
    elif repo.startswith("https"):
        url = repo
        card = get("instruction.html", url)
        rev = None
        lic = "web article"
    else:
        url = "https://github.com/" + repo
        m = json.loads(get(n + ".json", "https://api.github.com/repos/" + repo))
        rev = json.loads(
            get(
                n + "-head.json",
                "https://api.github.com/repos/"
                + repo
                + "/commits/"
                + m["default_branch"],
            )
        )["sha"]
        lic = m["license"]["spdx_id"] if m.get("license") else None
        card = get(
            n + ".md",
            "https://raw.githubusercontent.com/" + repo + "/" + rev + "/README.md",
        )
    print(repo, lic, len(card), flush=True)
    return dict(
        url=url,
        revision=rev,
        license=lic,
        readme_sha256=hashlib.sha256(card).hexdigest(),
    )


if __name__ == "__main__":
    sources = (
        sets
        + ["HuggingFaceTB/smol-training-playbook"]
        + [
            "huggingface/" + n
            for n in ("smollm", "alignment-handbook", "transformers", "trl", "peft")
        ]
        + ["https://openai.com/index/instruction-following/"]
    )
    with ThreadPoolExecutor(5) as pool:
        jobs = [pool.submit(lookup, r) for r in sources]
        rows = [
            (
                j.result()
                if not j.exception()
                else {"source": r, "error": str(j.exception())}
            )
            for r, j in zip(sources, jobs)
        ]
    Path("p4/resources.json").write_text(json.dumps(rows, indent=2) + "\n")
