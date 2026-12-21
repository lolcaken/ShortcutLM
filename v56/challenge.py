"""Additional post-freeze, family-disjoint prompts. No student sees these examples in training."""

from v56.data import split
from v56.evaluate import score
from v56.spec import *
from v51 import predict as old


def questions():
    for word in "rain red water blue dog cat moon sky".split():
        yield "instruction", f"the passphrase is {word} echo the passphrase", word
    for city, country in [
        ("paris", "france"),
        ("tokyo", "japan"),
        ("rome", "italy"),
        ("london", "england"),
        ("berlin", "germany"),
        ("madrid", "spain"),
    ]:
        yield "fact", f"fill in the blank the seat of government of {country} is", city
    for x, y in [(3, 4), (1, 9), (2, 3), (0, 5), (6, 4), (2, 7), (1, 2), (3, 3)]:
        yield "arithmetic", f"count both piles together {x} stones here and {y} stones there", str(
            x + y
        )
    for x in "blue red green white yellow brown".split():
        yield "context", f"keep track of this shade {x} next repeat that shade", x
    for item in "breakfast lunch supper gift weekend holiday".split():
        yield "uncertainty", f"predict my next {item} exactly", "i do not know"


if __name__ == "__main__":
    data, val = split()
    rows = list(questions())
    for _, q, _ in rows:
        assert norm(q) not in set(data) | set(val)
    for phrase in (
        "the passphrase",
        "fill in the blank the seat",
        "count both piles",
        "keep track of this shade",
        "predict my next",
    ):
        assert not any(phrase in q for q in [*data, *val])
    results = {}
    for tier in widths:
        for name in [tier + "51", tier + "56", tier + "Direct56"]:
            legacy = name.endswith("51")
            model = old.rounded(old.load(tier) if legacy else load(name[:-2]))
            fn = old.predict if legacy else predict
            results[name] = score(rows, lambda q: fn(model, q))
            print(name, results[name]["correct"], flush=True)
    Path("benchmarks/56/challenge.json").write_text(
        json.dumps(results, indent=2) + "\n"
    )
