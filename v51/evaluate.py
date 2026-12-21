"""Re-score frozen V5 holdout without changing composition. Separate authored probes."""

import collections, gzip, time, sys, json, csv, math
from v51.predict import *

dest = Path("benchmarks/51")


def cases():
    with gzip.open("benchmarks/v5-blind.tsv.gz", "rt") as f:
        next(f)
        rows = [line.strip().split("\t")[:3] for line in f]
    assert len(rows) == 10624 and len({q for _, q, a in rows}) == 10624
    return rows


def score(name, fn):
    rows = cases()
    qlist = [q for c, q, a in rows]
    start = time.monotonic()
    ys = fn(qlist)
    duration = time.monotonic() - start
    groups = collections.defaultdict(lambda: [0, 0])
    repeated = 0
    abstain = 0
    outputs = []
    for (c, q, a), y in zip(rows, ys, strict=True):
        groups[c][0] += 1
        groups[c][1] += int(a == y)
        if c == "unsupported":
            abstain += int(y == "i do not know")
        parts = y.split()
        repeated += int(
            any(
                parts[j : j + l] == parts[j + l : j + 2 * l]
                for l in [1, 2, 3]
                for j in range(len(parts) - 2 * l + 1)
            )
        )
        outputs.append("\t".join([c, q, a, y]))
    correct = sum(k[1] for k in groups.values())
    report = dict(
        name=name,
        correct=correct,
        n=len(rows),
        groups=groups,
        repeated=repeated,
        abstain50=abstain,
        seconds=duration,
    )
    print(name, correct, round(duration, 3), flush=True)
    (dest / (name + ".json")).write_text(json.dumps(report, indent=2))
    (dest / (name + ".tsv.gz")).write_bytes(
        gzip.compress(("\n".join(outputs) + "\n").encode(), mtime=0)
    )


def legacy():
    from v2.evaluate import decode, load as old, active, t
    from fast.eval import predict as fast, load as getfast
    from v4.evaluate import predict as four, load_model

    t.set_num_threads(1)
    m, v, _ = old("experimental2")

    def batched(questions):
        return [
            s
            for i in range(0, len(questions), 128)
            for s in decode(m, v, questions[i : i + 128], active(v))
        ]

    score("experimental2", batched)
    f = getfast("ExperimentalFast")
    score("ExperimentalFast", lambda qs: [fast(f, q) for q in qs])
    x = load_model("ExperimentalV4")
    score("ExperimentalV4", lambda qs: [four(x, q) for q in qs])
    from v5.audit import reply

    old5 = load_model("NanoV5")
    score("NanoV5", lambda qs: [reply(old5, q) for q in qs])


def evaluate(n):
    m = rounded(load(n))
    score(n + "51", lambda qs: [predict(m, q) for q in qs])
    extra = [s.split("|") for s in Path("v51/new.txt").read_text().splitlines()]
    for q in [
        "hello",
        "how are you",
        "why is the sky blue",
        "what is the capital of japan",
        "how does a car work",
        "explain a dog",
        "what is 2 plus 2",
        "what is your name",
        "my hat is red next what color is it",
        "my hat is blue next what color is it",
        "tell me a story",
        "why is grass green",
        "tell me something new",
        "do you remember me",
        "where do you live",
    ]:
        extra.append([q, ""])
    result = [[q, a, predict(m, q)] for q, a in extra]
    (dest / (n + "51-probes.json")).write_text(json.dumps(result, indent=2))
    print(result[0], result[22])


if __name__ == "__main__":
    for name in sys.argv[1:] or list(widths):
        if name == "legacy":
            legacy()
        else:
            evaluate(name)
