"""Additional template transfer audit, created after freezing the V4 checkpoints."""

import csv, collections, random
from v4.evaluate import predict, load_model, plans
from v4.data import data, banned, stories
from v4.refine import extra
from fast.eval import predict as old_predict, load, sizes


def questions():
    groups = collections.defaultdict(dict)
    rng = random.Random(4096)

    def add(c, q, a):
        groups[c][q] = a

    for i in range(16):
        for j in range(16):
            add("sums", f"can you add {i} to {j}", str(i + j))
            add(
                "comparison",
                f"is {i} a smaller number than {j}",
                "yes" if i < j else "no",
            )
    for name in "bob kim mia lily john peter sue sam alice rose".split():
        for c in "red black yellow brown green pink blue white".split():
            for x in "tree box coat fish ball book".split():
                add("context", f"{name} sees a {c} {x} what color is it", c)
                other = "green" if c != "green" else "blue"
                add(
                    "binding",
                    f"{name} sees a {c} {x} and a {other} pen what color is the {x}",
                    c,
                )
    for (
        thing
    ) in "kite shirt book paper shoe hat cup chair ribbon toy box blanket doll bag dress stick sock table flower shirt window train towel key bed".split():
        for condition, result in [
            ("fire", "hot"),
            ("water", "wet"),
            ("rain", "wet"),
            ("snow", "cold"),
            ("ice", "cold"),
            ("sun", "warm"),
        ]:
            add(
                "physical",
                f"how does the {thing} feel after being in {condition}",
                result,
            )
            add("physical", f"if the {thing} is left in {condition} it gets", result)
    for x in "bear wolf fox mouse bird girl boy child cat dog woman rabbit man".split():
        for y in "runs sleeps eats drinks plays walks jumps reads sits sings".split():
            add("grammar", f"today a little {x} {y}", "it " + y)
            add("grammar", f"the happy {x} {y} today", "it " + y)
    for q, a in data()[0]:
        if q.startswith("what kind of thing is a "):
            x = q.split()[-1]
            for f in [
                "name the type of",
                "what group contains",
                "which class contains",
                "give the category for",
                "what category does this belong to",
            ]:
                add("category", f + " " + x, a)
        if q.startswith("opposite of "):
            x = q.split()[-1]
            for f in [
                "give the opposite for",
                "reverse the meaning of",
                "what is the reverse of",
                "say a word opposite to",
                "please provide an opposite of",
                "the opposite word for",
            ]:
                add("opposite", f + " " + x, a)
    seen = set(stories()) | banned() | {q for q, a in data()[0] + extra()}
    for label, ps in groups.items():
        pool = sorted(set(ps) - seen)
        assert len(pool) >= 250, (label, len(pool))
        for q in rng.sample(pool, 250):
            seen.add(q)
            yield label, q, ps[q]


if __name__ == "__main__":
    cfg = [load(n) for n in sizes] + [load_model(n) for n in plans]
    score = collections.defaultdict(lambda: [0] * 6)
    with open("benchmarks/v4-challenge.tsv", "w") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerow(["group", "prompt", "expected", *sizes, *plans])
        for label, q, a in questions():
            answers = [
                (old_predict if i < 3 else predict)(m, q) for i, m in enumerate(cfg)
            ]
            writer.writerow([label, q, a, *answers])
            for i, y in enumerate(answers):
                score[label][i] += int(y == a)
    assert len(score) == 8
    for label, x in score.items():
        print(label, *x)
    print("total", *map(sum, zip(*score.values())))
