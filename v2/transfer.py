"""Fresh transfer prompts, frozen after model selection. No gradient updates."""

from v2.data import stories
from v2.evaluate import *
import gzip, csv


def challenge():
    pairs = []

    def add(q, a):
        pairs.append((q, a))

    for country, city in zip(
        "france italy japan germany spain canada".split(),
        "paris rome tokyo berlin madrid ottawa".split(),
    ):
        add("name the capital city of " + country, city)
        add("what country has the capital " + city, country)
    for a, b in zip(
        "red green blue white yellow black".split(),
        "green white red yellow black blue".split(),
    ):
        add(f"book is {a} hat is {b} what color is book", a)
        add(f"book is {a} hat is {b} what color is hat", b)
    for x, y in [(3, 7), (6, 4), (2, 9), (3, 1), (10, 14), (13, 11)]:
        add(f"which number is greater {x} or {y}", str(max(x, y)))
        add(f"i have {x} and get {y} more how many", str(x + y))
    for x, y in zip(
        "cold happy light down big clean".split(), "hot sad dark up small dirty".split()
    ):
        add("what word has the opposite meaning of " + x, y)
    for x, y in zip(
        "cat cow sheep lion mouse dog".split(),
        "runs eats sleeps drinks walks sits".split(),
    ):
        add(f"replace the subject with it the {x} {y}", "it " + y)
    for q, a in [
        ("hi how are you today", "i am fine"),
        ("thanks for helping", "you are welcome"),
        ("i need a drink", "drink some water"),
        ("i would like to sleep", "sleep well"),
        ("do you have a name", "shortcut lm"),
        ("who am i", "i do not know"),
        ("will a shirt outside in rain get wet", "yes"),
        ("can you see without any light", "no"),
        ("what puts out a fire", "water"),
        ("can an animal breathe without air", "no"),
        ("is water a kind of animal", "no"),
        ("will an ice cube melt in the sun", "yes"),
    ]:
        add(q, a)
    return pairs


if __name__ == "__main__":
    pairs = challenge()
    qs, ys = zip(*pairs)
    assert len(set(qs)) == 60 and not set(qs) & (
        {q for q, a in sum(splits.values(), []) + val}
        | {q for c, q, a in test}
        | set(stories())
    )
    names = ["nano", "nano2", "micro", "micro2", "experimental", "experimental2"]
    results = []
    for name in names:
        m, v, l = load(name)
        opts = [3] + list(range(5, len(v)))
        if name.endswith("2"):
            cfg = json.loads(
                gzip.decompress(Path("models", name, "native.json.gz").read_bytes())
            )
            m.load_state_dict({k: t.tensor(a) for k, a in cfg["w"].items()})
            opts = cfg["allowed"]
        assert all(len(q.split()) + 2 <= l for q in qs)
        out = decode(m, v, qs, opts)
        print(name, exact(ys, out), len(ys))
        results.append(out)
    with open("benchmarks/transfer.tsv", "w") as file:
        writer = csv.writer(file, delimiter="\t", lineterminator="\n")
        writer.writerow(["prompt", "expected"] + names)
        writer.writerows(zip(qs, ys, *results))
