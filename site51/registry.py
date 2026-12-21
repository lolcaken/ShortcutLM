"""Build the public registry directly from manifests, benchmark logs and signed files."""

from pathlib import Path
import json, hashlib, sys, subprocess

repo = "lolcaken/ShortcutLM"
tag = "v5.1.0-rc.1"
url = f"https://github.com/{repo}/releases/download/{tag}/"


def get(p):
    return json.loads(Path(p).read_text())


def build(published=True):
    assets = {}
    if published:
        meta = json.loads(
            subprocess.check_output(
                ["gh", "release", "view", tag, "-R", repo, "--json", "assets,tagName"]
            )
        )
        assert meta["tagName"] == tag
        assets = {x["name"]: x for x in meta["assets"]}
    files = {}
    for line in Path("v51/SHA256SUMS").read_text().splitlines():
        sha, f = line.split()
        folder = (
            "shortcuts/release"
            if f.endswith("shortcut")
            else "v51" if f == "probe.json" else "shortcuts/packages"
        )
        p = Path(folder, f)
        assert hashlib.sha256(p.read_bytes()).hexdigest() == sha
        if published:
            assert assets[f]["size"] == p.stat().st_size and assets[f]["url"] == url + f
            if assets[f].get("digest"):
                assert assets[f]["digest"] == "sha256:" + sha
        files[f] = dict(bytes=p.stat().st_size, sha256=sha, url=url + f)
    for f in ["ShortcutLM-5.1.zip", "SHA256SUMS"]:
        if published:
            assert assets[f]["url"] == url + f
        files[f] = dict(url=url + f)
    auto_tag = "v5.1.0-micro-auto.1"
    if published:
        rel = json.loads(
            subprocess.check_output(
                ["gh", "release", "view", auto_tag, "-R", repo, "--json", "assets"]
            )
        )
        remote = {item["name"]: item for item in rel["assets"]}
    for key, path in [
        ("MicroAuto51.shortcut", "shortcuts/release/51/MicroAuto51.00"),
        ("Micro51.weights.txt", "shortcuts/packages/Micro51.json"),
    ]:
        src = Path(path)
        sha = hashlib.sha256(src.read_bytes()).hexdigest()
        location = f"https://github.com/{repo}/releases/download/{auto_tag}/{key}"
        if published:
            assert (
                remote[key]["size"] == src.stat().st_size
                and remote[key]["url"] == location
            )
            if remote[key].get("digest"):
                assert remote[key]["digest"] == "sha256:" + sha
        files[key] = dict(
            bytes=src.stat().st_size, sha256=sha, url=location, separate=True
        )
    models = []
    for name in ("Nano", "Micro", "Experimental"):
        k = name + "51"
        m = get(f"models/{k}/model.json")
        report = get(f"benchmarks/51/{k}.json")
        graph = get(f"benchmarks/51/{k}-native.json")
        shared = get(f"benchmarks/51/Engine51-{name}-native.json")
        probes = get(f"benchmarks/51/{k}-probes.json")
        assert report["n"] == 10624 and len(m["out"]) == 2048
        assert m["parameters"] <= m["stored"] <= m["allocated"]
        model = {
            key: m[key]
            for key in [
                "name",
                "parameters",
                "active",
                "allocated",
                "stored",
                "shared",
                "positions",
                "qa_positions",
                "steps",
                "best",
                "validation",
                "seconds",
                "qa_seconds",
                "d",
            ]
        }
        model.update(
            status="Release candidate",
            vocabulary=len(m["out"]),
            context=[16, 24, 32],
            limit=[16, 32, 64, 128, 256],
            correct=report["correct"],
            n=report["n"],
            groups=report["groups"],
            actions=graph["cases"][0]["actions"],
            engineActions=shared["cases"][0]["actions"],
            nativeSeconds=None,
            probes=sum(a == y for q, a, y in probes[:20]),
            sky=probes[0][2],
            shortcut=k + ".shortcut",
            package=k + ".json",
            embedded=name == "Nano",
        )
        models.append(model)
    for n, size in [("Ultra", 500000000), ("Titan", 1000000000)]:
        models.append(dict(name=n, status="Research target", target=size))
    legacy = {
        key: get("benchmarks/51/" + key + ".json")["correct"]
        for key in ["experimental2", "ExperimentalFast", "ExperimentalV4", "NanoV5"]
    }
    registry = dict(
        tag=tag,
        models=models,
        legacy=legacy,
        files=files,
        compatibility="iPhone · Apple Shortcuts · device testing pending",
        published=published,
    )
    Path("docs/registry.json").write_text(json.dumps(registry, indent=2))


if __name__ == "__main__":
    build("--local" not in sys.argv)
