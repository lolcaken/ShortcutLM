"""Unseen query forms and end-to-end tests of serialized workflows."""

import csv, collections, sys
from fast.eval import *
from compiler.validate import run


def probes():
    result = []
    for country, city in zip(
        "italy japan canada france germany brazil".split(),
        "rome tokyo ottawa paris berlin brasilia".split(),
    ):
        result.extend(
            [
                (f"capital city for {country} please", city),
                (f"{city} is in what country", country),
            ]
        )
    for color in "red blue yellow green black white".split():
        result.extend(
            [
                (f"there is a {color} boat tell me its color", color),
                (f"tom has one {color} bike what is its color", color),
            ]
        )
    for a, b in [(7, 4), (3, 6), (10, 2), (8, 9), (4, 1), (2, 11)]:
        result.extend(
            [
                (f"does {a} count as greater than {b}", "yes" if a > b else "no"),
                (f"please add up {a} and {b}", str(a + b)),
            ]
        )
    for thing, group in [
        ("cow", "animal"),
        ("fish", "animal"),
        ("green", "color"),
        ("cheese", "food"),
        ("doll", "toy"),
        ("nose", "body part"),
    ]:
        result.append((f"what group is a {thing} in", group))
    result.extend(
        [
            ("hi how do you feel today", "i am fine"),
            ("many thanks to you", "you are welcome"),
            ("tell me your name please", "shortcut lm"),
            ("i feel hungry now", "eat some food"),
            ("a ball left in rain gets", "wet"),
            ("when the hat is in snow it gets", "cold"),
        ]
    )
    assert len(result) == len(set(result)) == 48
    seen = {q for q, a in sum(corpus(), [])}
    assert not seen & {q for q, a in result}
    return result


if __name__ == "__main__":
    rows = [[q, a] for q, a in probes()]
    for name in sizes:
        m = load(name)
        for r in rows:
            r.append(predict(m, r[0]))
        print(name, "fresh", sum(r[-1] == r[1] for r in rows), len(rows), flush=True)
    with open("benchmarks/fast-fresh.tsv", "w") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(["question", "target"] + list(sizes))
        w.writerows(rows)
    for name in sizes:
        m = load(name)
        counts = []
        maxerr = 0
        for q, a in probes():
            trace = []
            expected = predict(m, q, trace)
            logits = []
            messages, _, count, _ = run(name, [q], logits=logits, projection_size=9)
            assert messages[-1].strip() == (expected or "Unrecognized output code"), (
                q,
                expected,
                messages,
            )
            assert len(trace) == len(logits)
            maxerr = max(
                maxerr,
                max(abs(a - b) for x, y in zip(trace, logits) for a, b in zip(x, y)),
            )
            counts.append(count)
        assert maxerr < 0.001
        print(
            name,
            "48 plist checks",
            "max logit error",
            maxerr,
            "mean steps",
            sum(counts) / len(counts),
            flush=True,
        )
