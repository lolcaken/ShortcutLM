"""SLMBench. Frozen prompts, exact generation and reference timings."""

import collections, statistics, time, resource, sys, subprocess
from v56.spec import *
from v51 import predict as old
from v51.evaluate import cases


def suites():
    return {
        "legacy": cases(),
        "science20": [
            ("mixed", *s.split("|"))
            for s in Path("v51/new.txt").read_text().splitlines()
        ],
        "fresh": [
            s.split("|") for s in Path("v56/holdout.txt").read_text().splitlines()
        ],
    }


def score(rows, fn):
    by = collections.defaultdict(lambda: [0, 0])
    repeated = 0
    outputs = []
    for group, q, a in rows:
        y = fn(q)
        by[group][0] += int(y == a)
        by[group][1] += 1
        repeated += int(bool(re.search(r"\b(\w+ \w+)(?: \1)+\b", y)))
        outputs.append([group, q, a, y])
    return dict(
        correct=sum(x for x, n in by.values()),
        total=len(rows),
        repeat_pairs=repeated,
        categories=by,
        examples=outputs if len(rows) < 100 else outputs[::1000],
    )


def measure(name, version):
    start = time.perf_counter()
    m = old.rounded((load if version == "56" else old.load)(name))
    loaded = time.perf_counter()
    load_time = loaded - start
    fn = predict if version == "56" else old.predict
    fn(m, "hello")
    cold = time.perf_counter() - start
    rows = []

    class Timed(list):
        def append(self, z):
            super().append(time.perf_counter())

    table = m["rows"]
    for q in [
        "hello",
        "how are you",
        "why is the sky blue",
        "my hat is white next what color is it",
    ]:
        runs = []
        for _ in range(120):
            trace = Timed()
            start = time.perf_counter()
            y = fn(m, q, trace=trace)
            end = time.perf_counter()
            runs.append(
                [
                    (trace[0] - start) * 1e6,
                    (end - start) * 1e6,
                    (end - start) * 1e6 / len(trace),
                ]
            )

        def prompt():
            return old.encode(norm(q) if version == "56" else q, table)

        start = time.perf_counter()
        for _ in range(120):
            prompt()
        rows.append(
            dict(
                q=q,
                y=y,
                prompt_lookup_us=(time.perf_counter() - start) * 1e6 / 120,
                **dict(
                    zip(
                        ["first_logits_us", "total_us", "per_step_us"],
                        map(statistics.median, zip(*runs)),
                    )
                ),
            )
        )
    return dict(
        load_s=load_time,
        cold_hello_s=cold,
        rss_KiB=(
            int(re.search(r"VmHWM:\s+(\d+)", Path("/proc/self/status").read_text())[1])
            if Path("/proc/self/status").exists()
            else resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        ),
        median120=rows,
    )


def quant(name, model):
    import torch as t

    t.set_num_threads(1)
    mode = (
        "direct"
        if name.endswith("Direct")
        else ("distill" if name == "Nano" else "both")
    )
    name = name.removesuffix("Direct")
    ck = t.load(f".cache/56/{name}-{mode}.pt", weights_only=True)
    step, x, mask, w, b, mix = ck["progress"][4]
    a, g = x[mask.any(1)].chunk(2, 1)
    unrounded = dict(
        model,
        rows=dict(
            zip(model["rows"], t.cat([a * 10 + 50, g * 70], 1).tolist(), strict=True)
        ),
        head=w.tolist(),
        bias=b.tolist(),
        mix=mix.tolist(),
    )
    qs = [q for group, q, a in suites()["legacy"][::16]]
    fp = [predict(unrounded, q) for q in qs]
    qp = [predict(model, q) for q in qs]
    gold = [a for group, q, a in suites()["legacy"][::16]]
    return dict(
        probes=len(qs),
        agree=sum(x == y for x, y in zip(fp, qp)),
        float_exact=sum(x == y for x, y in zip(fp, gold)),
        deployed_exact=sum(x == y for x, y in zip(qp, gold)),
    )


def main(name):
    result = {}
    for version in (["56"] if name.endswith("Direct") else ["51", "56"]):
        m = old.rounded((load if version == "56" else old.load)(name))
        fn = predict if version == "56" else old.predict
        result[version] = {
            k: score(rows, lambda q: fn(m, q)) for k, rows in suites().items()
        }
        print(
            name, version, [r["correct"] for r in result[version].values()], flush=True
        )
        result[version]["host"] = json.loads(
            subprocess.check_output(
                [sys.executable, "-m", "v56.evaluate", name, version]
            )
        )
    result["compression"] = quant(name, m)
    Path(f"benchmarks/56/{name}.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[2] in ("51", "56"):
        print(json.dumps(measure(*sys.argv[1:])))
    else:
        for n in sys.argv[1:] or widths:
            main(n)
