"""Post-training transfer evaluation. No fitting or model selection here."""

import itertools, random, gzip, collections, json, statistics, time
from v5.audit import reply, load_model, predict, encode
from v5.tasks import pairs, colors, names, broaden
from pathlib import Path


def suite(m, blind):
    rng = random.Random(839)
    seen = {q for q, a in broaden(pairs())}
    ix = {w: i for i, w in enumerate(m["v"])}
    encoded = {tuple(encode(q, ix)) for q in seen}
    candidates = collections.defaultdict(dict)

    def add(c, q, a):
        if q not in seen and tuple(encode(q, ix)) not in encoded:
            candidates[c][q] = a

    for row in Path("benchmarks/v4-challenge.tsv").read_text().splitlines()[1:]:
        c, q, a, *_ = row.split("\t")
        add(c, q, a)
    items = "coat kite bottle balloon doll plate basket sock ribbon fish clock bag pillow desk train mug lamp house truck spoon guitar blanket wall boat pencil door bowl shoe feather wagon".split()
    for x, y in itertools.permutations(colors, 2):
        for obj in items:
            add("negation", f"the {obj} is {x} not {y} what color is the {obj}", x)
            add(
                "denial",
                f"the {obj} is not {x} it is {y} is the {obj} {rng.choice([x,y])}",
                "",
            )
            add("follow_up", f"my {obj} is {x} next what color is my {obj}", x)
            add("two_turn", f"i have a {y} {obj} next is it {rng.choice([x,y])}", "")
            other = rng.choice([w for w in items if w != obj])
            add(
                "binding_first",
                f"here is a {x} {obj} and a {y} {other} what color is the {obj}",
                x,
            )
            add(
                "binding_last",
                f"here is a {x} {obj} and a {y} {other} what color is the {other}",
                y,
            )
            add(
                "novel_noun",
                f"a {x} {obj} is beside the {y} zorple what color is the zorple",
                y,
            )
    for c in ["denial", "two_turn"]:
        for q in candidates[c]:
            candidates[c][q] = (
                "yes" if q.split()[-1] == q.split()[7 if c == "denial" else 3] else "no"
            )
    for a, b in itertools.permutations(names, 2):
        for verb in "helps sees follows finds visits".split():
            for pre in [
                "this morning",
                "one day",
                "at home",
                "this afternoon",
                "at school",
                "on monday",
            ]:
                add("agent", f"{pre} {a} {verb} {b} who {verb} {b}", a)
                add("patient", f"{pre} {a} {verb} {b} who does {a} {verb[:-1]}", b)
    for a, b in itertools.product(range(16), repeat=2):
        for form in [
            "is {} smaller than {} please",
            "is {} less than {} now",
            "tell me is {} less than {}",
            "please is {} smaller than {}",
        ]:
            add("logic", form.format(a, b), "yes" if a < b else "no")
    for k, v in [
        ("france", "paris"),
        ("japan", "tokyo"),
        ("germany", "berlin"),
        ("china", "beijing"),
        ("italy", "rome"),
        ("spain", "madrid"),
        ("egypt", "cairo"),
        ("portugal", "lisbon"),
        ("canada", "ottawa"),
        ("australia", "canberra"),
        ("ireland", "dublin"),
        ("greece", "athens"),
    ]:
        for name in names:
            for form in [
                "what is the capital of",
                "name the capital city of",
                "can you name the capital of",
                "which city is the capital of",
            ]:
                add("geography", f"{name} asks {form} {k}", v)
    for a, b in [
        ("ice", "ice is cold water"),
        ("the sun", "the sun is a star"),
        ("the earth", "earth is a planet"),
        ("a dog", "a dog is an animal"),
        ("a bee", "a bee is an insect"),
        ("water", "water is a liquid"),
    ]:
        for f in [
            "describe {} in simple words",
            "could you explain {} briefly",
            "explain {} to a child",
            "in a sentence describe {}",
        ]:
            add("explanation", f.format(a), b)
    for (
        x
    ) in "zorpta nexlo wubble krezma fleepo zaplix temgor gubbo plomko vazzlo screnop kelzur".split():
        for form in [
            "who invented",
            "where can i find",
            "tell me the capital of",
            "what does this mean",
            "what is the meaning of",
            "what is a",
        ]:
            add("uncertainty", form + " " + x, "i do not know")
    if blind:
        from v5.holdout import fresh

        seen.update(set().union(*[set(d) for d in candidates.values()]))
        candidates.clear()
        fresh(add)
    pool = set().union(*[set(d) for d in candidates.values()])
    with open(".cache/v5/text") as f:
        for line in f:
            pool.discard(line.strip())
    for c, d in candidates.items():
        available = sorted(pool.intersection(d))
        for q in rng.sample(available, min(1050, len(available))):
            pool.remove(q)
            yield c, q, d[q]


def main(blind):
    m = load_model("NanoV5")
    old = load_model("ExperimentalV4")
    cases = list(suite(m, blind))
    prefix = "benchmarks/v5-blind" if blind else "benchmarks/v5"
    assert len(cases) >= 10000
    scores = collections.defaultdict(lambda: [0, 0, 0])
    output = ["group\tquestion\ttarget\tExperimentalV4\tNanoV5"]
    lengths = []
    repeats = [0, 0]
    for c, q, a in cases:
        ys = [predict(old, q), reply(m, q)]
        scores[c][0] += 1
        for i, y in enumerate(ys):
            scores[c][i + 1] += y == a
            words = y.split()
            repeats[i] += int(
                any(
                    words[j : j + k] == words[j + k : j + 2 * k]
                    for k in (1, 2, 3)
                    for j in range(len(words) - 2 * k + 1)
                )
            )
        lengths.append(len(ys[1].split()))
        output.append("\t".join([c, q, a, *ys]))
    with open(prefix + ".tsv.gz", "wb") as f:
        f.write(gzip.compress(("\n".join(output) + "\n").encode(), mtime=0))
    start = time.monotonic()
    for c, q, a in cases:
        reply(m, q)
    report = dict(
        groups=scores,
        total=list(map(sum, zip(*scores.values()))),
        repeats=repeats,
        mean_words=statistics.mean(lengths),
        max_words=max(lengths),
        reference_seconds=time.monotonic() - start,
    )
    print(report)
    Path(prefix + ".json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    main(False)
    main(True)
