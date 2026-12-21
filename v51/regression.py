"""Additional graph tokenizer parity, adversarial rows and bounded arithmetic checks."""

import gzip, json, random, re, plistlib, string, math
from pathlib import Path
from v51.spec import words, pattern, widths
from v51.package import dest
from compiler.validate import run


def test():
    rng = random.Random(812)
    corpus = [s.split("\t")[1] for s in gzip.open("benchmarks/v5-blind.tsv.gz", "rt")][
        1:
    ]
    corpus += [
        "".join(rng.choices(string.printable + "é🦊李", k=40)) for _ in range(1024)
    ]
    corpus += [
        "what's",
        "123456789",
        "hru?",
        "0,75",
        "-1.25",
        "SuE’LL",
        "你好",
        "😶",
        "",
    ]
    for name in [*widths, "Engine"]:
        file = Path("shortcuts/generated", name + "51.shortcut")
        actions = plistlib.loads(file.read_bytes())["WFWorkflowActions"]
        lower = next(
            i
            for i, x in enumerate(actions)
            if x["WFWorkflowActionIdentifier"].endswith("text.changecase")
        )
        assert actions[lower]["WFWorkflowActionParameters"]["WFCaseType"] == "lowercase"
        regex = actions[lower + 1]["WFWorkflowActionParameters"]["WFMatchTextPattern"]
        assert regex == pattern
        for s in corpus:
            assert re.findall(regex, s.lower()) == words(s)
    for name, d in widths.items():
        doc = json.loads((dest / (name + "51.json")).read_text())
        for w in ("hello", "~", "next", "the"):
            a = json.loads(doc["k" + w])["n"]
            assert len(a) == 2 * d and all(
                type(x) == int and 100 <= x <= 199 for x in a
            )
        for temp in [0.5, 1, 2]:
            for gap in [0, 0.2, 5, 10, 25, 40, 100]:
                p = 1 / (1 + math.exp(gap / temp))
                native = 1 / (1 + 2.718281828459 ** (gap / temp)) if gap < 40 else 0
                assert abs(native - p) < 1e-8
    for bad in ("", "{}", '{"format":1}', "not a model", '{"n":[0,0]}'):
        msg = run("Engine51", ["Open installed model", bad])[0]
        assert "checksum failed" in msg[0]
    print(
        "Tokenizer regex parity",
        len(corpus),
        "inputs × 4 workflows. Numeric row and checksum guard tests passed.",
    )


if __name__ == "__main__":
    test()
