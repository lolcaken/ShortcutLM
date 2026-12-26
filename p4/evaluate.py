"""Frozen full-dialogue evaluation. Transparent response checks with transcript export."""

from p4.suite import suite, check
from p4.inference import *
from v51 import predict as old
from v56 import spec as legacy
from collections import Counter
from statistics import median
import resource, sys, subprocess

C = Path(".cache/p4")
MEM = {
    "identity",
    "entity",
    "preference",
    "pronoun",
    "attribute",
    "negation",
    "current",
    "previous",
}


def hit(a, key):
    s = " " + norm(a) + " "
    for alt in key.split(","):
        if all(" " + norm(k) + " " in s for k in alt.split("+")):
            return True
    return False


def score(rows):
    counts = Counter()
    correct = Counter()
    for g, q, key, a in rows:
        counts[g] += 1
        correct[g] += hit(a, key)
    return dict(
        turns=len(rows),
        hits=sum(correct.values()),
        memory=sum(counts[g] for g in MEM),
        recall=sum(correct[g] for g in MEM),
        classes={g: [correct[g], counts[g]] for g in sorted(counts)},
        terminal=sum(bool(re.search(r"[.!?]$", a)) for g, q, k, a in rows),
        repetition=sum(
            bool(re.search(r"\b(\w+(?: \w+)?) \1\b", norm(a))) for _, _, _, a in rows
        ),
        empty=sum(not a.strip() for _, _, _, a in rows),
    )


def bench(tag):
    start = time.perf_counter_ns()
    parts = tag.split("-")
    n = parts[0]
    if parts[1] == "51":
        ref = old.rounded(old.load(n))
        fn = lambda q: old.predict(ref, q)
    elif parts[1] == "p3":
        ref = old.rounded(legacy.load(n))
        fn = lambda q: legacy.predict(ref, q)
    elif parts[1] == "first":
        ref = ready(load(n))
        fn = lambda q: run(ref, q)
    else:
        ref = init(n)
        if parts[1] in ("chat", "bridge", "replay"):
            ref = ready(load(parts[1] + n))
            ref["writer"] = writer()
    end = time.perf_counter_ns()
    sessions = []
    ttft = []
    steps = []
    lat = []
    sizes = []
    cold = []

    def dialog(data):
        history = []
        out = []
        if parts[1] in ("chat", "bridge", "replay"):
            ch = Chat(ref, parts[2], int(parts[3]))
        for g, q, key in data:
            start = time.perf_counter_ns()
            if parts[1] in ("chat", "bridge", "replay"):
                first = []
                a = ch.turn(q, times=first)
                dur = time.perf_counter_ns() - start
                if first:
                    ttft.append((first[0] - start) / 1e6)
                count = ch.length
                raw = sum(len(tokens(x)) + len(tokens(y)) + 2 for x, y in history)
                if raw:
                    stored = len(prompt(q, history, parts[2], int(parts[3]))) - len(
                        tokens(q)
                    )
                    if parts[2] != "recent":
                        stored += sum(bool(s) for s in ch.mem)
                    sizes.append([raw, stored])
            else:
                # Last-turn context, bounded to the model's input limit.
                text = (history[-1][0] + " next " if history else "") + q
                a = fn(" ".join(tokens(text)[-32:]))
                dur = time.perf_counter_ns() - start
                count = len(a.split())
            if not history:
                cold.append(dur / 1e6)
            steps.append(count)
            lat.append(dur / 1e6)
            history.append((q, a))
            out.append((g, q, key, a))
        return out

    for convo in suite():
        sessions.append(dialog(convo))
    allrows = sum(sessions, [])
    perf = dict(
        cold_load_ms=(end - start) / 1e6,
        first_turn_ms=median(cold),
        median_ms=median(lat),
        first_token_ms=median(ttft) if ttft else None,
        units_per_s=sum(steps) * 1000 / sum(lat),
        peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        compression=(
            sum(a for a, b in sizes) / max(1, sum(b for a, b in sizes))
            if sizes
            else None
        ),
    )
    isolated = []
    for file in ("probes", "blind"):
        isolated.append([dialog([s])[0] for s in read(file)])
    return report(tag, sessions, isolated, perf)


def report(tag, sessions, isolated, perf):
    obj = dict(
        name=tag,
        performance=perf,
        dialogs=score(sum(sessions, [])),
        complete=sum(all(hit(a, key) for g, q, key, a in s) for s in sessions),
        lengths={
            k: score(sum([s for s in sessions if len(s) == k], [])) for k in (5, 10, 20)
        },
        probes=score(isolated[0]),
        blind=score(isolated[1]),
    )
    print(
        tag,
        obj["dialogs"]["hits"],
        obj["dialogs"]["recall"],
        obj["probes"]["hits"],
        obj["blind"]["hits"],
        flush=True,
    )
    path = C / (tag + ".json")
    path.write_text(json.dumps(dict(metadata=obj, dialogs=sessions, isolated=isolated)))
    return obj


def main():
    check()
    results = []
    for n in NAMES:
        for kind in (
            "51",
            "p3",
            "first",
            "chat-hybrid-10",
            "replay-hybrid-10",
            "bridge-recent-8",
            "bridge-recent-24",
            "bridge-recent-48",
            "bridge-selective-0",
            "bridge-hybrid-10",
        ):
            tag = n + "-" + kind
            subprocess.run([sys.executable, "-m", "p4.evaluate", tag], check=True)
            results.append(tag)
        tag = n + "Direct-p3"
        subprocess.run([sys.executable, "-m", "p4.evaluate", tag], check=True)
        results.append(tag)
    merge(results)


def merge(results):
    result = {}
    for tag in results:
        result[tag] = json.loads((C / (tag + ".json")).read_text())
    for i in range(3):
        d = json.loads((C / f"answers{i}.json").read_text())
        iso = [
            [(*row, d["answers"][row[1]]) for row in read(file)]
            for file in ("probes", "blind")
        ]
        meta = dict(
            name=d["model"],
            probes=score(iso[0]),
            blind=score(iso[1]),
            seconds=d["seconds"],
        )
        if not i and (C / "longteacher.json").exists():
            data = json.loads((C / "longteacher.json").read_text())
            dialogs = [
                [(*x, y) for x, y in zip(conv, ys)]
                for conv, ys in zip(suite(), data["answers"])
            ]
            meta = report(d["model"], dialogs, iso, dict(seconds=data["seconds"]))
        result[d["model"]] = dict(
            metadata=meta, dialogs=dialogs if "dialogs" in meta else [], isolated=iso
        )
    (B / "results.json").write_text(
        json.dumps({k: x["metadata"] for k, x in result.items()}, separators=(",", ":"))
        + "\n"
    )
    (B / "predictions.json.gz").write_bytes(
        gzip.compress(json.dumps(result, separators=(",", ":")).encode(), mtime=0)
    )
    (B / "examples.md").write_text(
        "# Preview 4 generated answers\n\n| Input | Spark | Orbit | Zenith |\n|---|---|---|---|\n"
        + "".join(
            "| "
            + " | ".join(
                [q]
                + [
                    result[n + "-" + STAGE[ALIASES[n]] + "-hybrid-10"]["isolated"][s][
                        j
                    ][3].replace("|", "/")
                    for n in NAMES
                ]
            )
            + " |\n"
            for s, file in enumerate(("probes", "blind"))
            for j, (g, q, k) in enumerate(read(file))
        )
    )


if __name__ == "__main__":
    if len(sys.argv) > 1:
        bench(sys.argv[1])
    else:
        main()
