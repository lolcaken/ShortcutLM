"""SLMForge curriculum and deterministic validation."""

import random, collections, string
from v56.spec import *
from v51.evaluate import cases


def lessons():
    for line in Path("v56/lessons.txt").read_text().splitlines():
        qs, a = line.split("|")
        for q in qs.split(";"):
            for pre in ["", "hey ", "please ", "hello ", "well "]:
                for end in ["", " please", " today", " friend", " now"]:
                    yield pre + q + end, a.strip()
    for line in Path("v51/science.txt").read_text().splitlines():
        qs, a = line.split("|")
        for q in qs.split(";"):
            for pre in [
                "could you tell me ",
                "do you know ",
                "in simple terms ",
                "i wonder ",
                "can you say ",
            ]:
                for end in ["", " exactly", " in a few words", " for a child"]:
                    yield pre + q + end, a
    for n in range(16):
        for k in range(16):
            for form in [
                "add {} and {} please",
                "what is {} plus {}",
                "how much is {} plus {}",
                "{} plus {}",
                "what is the sum of {} and {}",
            ]:
                yield form.format(n, k), str(n + k)
    for (
        word
    ) in (
        "blue sky red white green night dog day hello rain water tree book bird".split()
    ):
        for start in [
            "say ",
            "repeat the word ",
            "please say ",
            "please repeat ",
            "say only the word ",
        ]:
            yield start + word, word
    for x in "red green blue white black pink yellow brown".split():
        for (
            item
        ) in "shoe shirt book car pen house hat bag flower cup desk ball".split():
            for template in [
                "i have a {x} {item} next which color was it",
                "my {item} is {x} next what color did i mention",
                "i bought a {x} {item} next what color was the {item}",
                "i own a {x} {item} next what color is my {item}",
            ]:
                yield template.format(x=x, item=item), x
            for y in "red green blue white black pink yellow brown".split():
                yield f"my {item} is {x} next is the {item} {y}", (
                    "yes" if x == y else "no"
                )
                if x != y:
                    yield f"this {item} is {x} instead of {y} what color is it", x
                    yield f"this {item} is not {y} it is {x} which color is right", x
    for ch in string.ascii_lowercase:
        for template in [
            "what is {}",
            "tell me about {}",
            "is {} real",
            "where is {}",
            "who discovered {}",
            "explain {}",
            "what does {} mean",
            "define {}",
            "who is {}",
            "{}",
        ]:
            yield template.format(ch + "qzxxyz"), "i do not know"
    yield "🌲", "i do not know"


def split():
    base = [json.loads(s) for s in Path(".cache/51/all.jsonl").read_text().splitlines()]
    held = {norm(q) for _, q, _ in cases()}
    held.update(
        norm(s.split("|")[0]) for s in Path("v51/new.txt").read_text().splitlines()
    )
    blind = {
        norm(s.split("|")[1]) for s in Path("v56/holdout.txt").read_text().splitlines()
    }
    prompts = {norm(q) for q, a, g in base}
    assert not blind & prompts, blind & prompts
    held.update(blind)
    val = {
        norm(q): a
        for i, (q, a, g) in enumerate(base)
        if i % 149 == 10 and g == "extension"
    }
    rows = {
        norm(q): (a, g, q)
        for q, a, g in base
        if norm(q) not in held and norm(q) not in val
    }
    for q, a in lessons():
        k = norm(q)
        if k not in held and k not in val:
            rows[k] = (a, "lessons", q)
    return rows, val


if __name__ == "__main__":
    rows, val = split()
    vocab = json.loads(Path(".cache/51/out.json").read_text())
    print(len(rows), len(val), collections.Counter(g for a, g, q in rows.values()))
    print({w for a, g, q in rows.values() for w in a.split()} - set(vocab))
