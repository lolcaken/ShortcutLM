"""Derive website records solely from benchmarks and the release files."""

import hashlib, json, statistics
from pathlib import Path
from v56.app_release import TAG, URL as release, publish
from v56.weights import names
from v56.app import KEY
import plistlib


def registry():
    source = publish

    def read(name):
        return json.loads((Path("benchmarks/56") / (name + ".json")).read_text())

    meta = json.loads((source / "manifest.json").read_text())
    files = {}
    for line in (source / "SHA256SUMS").read_text().splitlines():
        sha, key = line.split("  ")
        raw = (source / key).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == sha
        files[key] = dict(url=release + key, bytes=len(raw), sha256=sha)
    perf = read("performance")
    graph = read("native")
    shared = read("app")
    challenge = read("challenge")
    actions = plistlib.loads(
        Path("shortcuts/generated", KEY + ".shortcut").read_bytes()
    )["WFWorkflowActions"]
    menus = [
        a["WFWorkflowActionParameters"]["WFMenuItems"]
        for a in actions
        if "WFMenuItems" in a["WFWorkflowActionParameters"]
    ]
    views = {
        name: next(m for m in menus if first in m)
        for name, first in [
            ("Main menu", "Continue Chat"),
            ("After a reply", "Regenerate"),
            ("Model Manager", "Switch Model"),
            ("Settings", "Conversation"),
            ("Diagnostics", "Self-test"),
        ]
    }
    entries = []
    for n in names:
        tier = n.removesuffix("Direct")
        mode = "direct" if n != tier else "distill" if n == "Nano" else "both"
        log = read(tier + "-" + mode)
        result = read(n)["56"]
        baseline = read(tier)["51"]
        info = meta[n]
        assert files[info["file"]]["sha256"] == info["sha256"]
        short = "ShortcutLM56.shortcut"
        assert short in files and log["updated"] == info["parameters"]
        entries.append(
            dict(
                tier=tier,
                variant="Direct" if n != tier else "Compact",
                file=info["file"],
                shortcut=short,
                **{
                    k: log[k]
                    for k in [
                        "stored",
                        "updated",
                        "active",
                        "positions",
                        "best",
                        "steps",
                        "d",
                    ]
                },
                vocab=2048,
                input_limit=32,
                legacy=result["legacy"]["correct"],
                previous=baseline["legacy"]["correct"],
                fresh=result["fresh"]["correct"],
                prior_fresh=baseline["fresh"]["correct"],
                challenge=challenge[n + "56"]["correct"],
                warm=shared[n]["additional"][0],
                prior_warm=graph["baseline"][tier][0]["additional"],
                host_us=round(
                    statistics.median(
                        r["median120"][0]["total_us"] for r in perf[n + "56"]["samples"]
                    ),
                    2,
                )
            )
        )
    return dict(
        menus=views,
        version=TAG.removeprefix("v"),
        branches=shared["branches"],
        sessions=shared["sessions"],
        device_tested=False,
        files=files,
        models=entries,
    )


if __name__ == "__main__":
    Path("docs/preview56.json").write_text(json.dumps(registry(), indent=2) + "\n")
