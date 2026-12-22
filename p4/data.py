"""Disjoint normalized prompt sets. Targets contain contextual copy actions."""

from pathlib import Path
import json, re, random, collections, hashlib

P = Path("p4")
pattern = r"[a-z]+|[0-9]+|[+]|[^\x00-\x7f\s’]"


def tokens(q):
    return re.findall(pattern, q.lower())


def norm(q):
    return " ".join(tokens(q))


def read(fn):
    return [x.split("|") for x in (P / (fn + ".txt")).read_text().splitlines()]


def resolve(q, w):
    return tokens(q)[-int(w[1:])] if w.startswith("#") else w


def build():
    rng = random.Random(1108)
    tests = {norm(q) for name in ("blind", "probes") for _, q, _ in read(name)}
    pairs = {}

    def add(q, a):
        q = norm(q)
        if q not in tests and q and len(tokens(q)) <= 24:
            pairs.setdefault(q, a)

    def lines(p):
        for line in Path(p).read_text().splitlines():
            qs, a = line.split("|")
            for q in qs.split(";"):
                yield q, a

    for q, a in lines(P / "dialogue.txt"):
        add(q, a)
    for q, a in lines("v51/science.txt"):
        if "computer" in q or "name" in q or "you" in q or "story" in q or "joke" in q:
            continue
        add(q, a.capitalize() + ".")
    for loc, city in zip(
        "France Japan Italy Germany Spain England China Brazil Canada India Australia Egypt Mexico Russia Greece Portugal Korea Thailand Poland Austria Ireland Peru Turkey Kenya Sweden Norway".split(),
        "Paris Tokyo Rome Berlin Madrid London Beijing Brasilia Ottawa Delhi Canberra Cairo Mexico Moscow Athens Lisbon Seoul Bangkok Warsaw Vienna Dublin Lima Ankara Nairobi Stockholm Oslo".split(),
    ):
        if loc in ("India", "Mexico", "Korea"):
            continue
        for q in [
            "capital of {}",
            "the capital of {}",
            "what city is the capital of {}",
            "what is the capital city of {}",
            "what is the capital of {}",
            "tell me the capital of {}",
            "what s the capital of {}",
            "which city is {} s capital",
            "name the capital of {}",
            "{} capital",
            "{} s capital",
            "what is {} s capital",
        ]:
            add(q.format(loc), city + ".")
    for q, a in [
        ("french", "Paris"),
        ("japanese", "Tokyo"),
        ("italian", "Rome"),
        ("german", "Berlin"),
    ]:
        for prefix in ["what is the", "tell me the", "name the", "the"]:
            add(prefix + " " + q + " capital", a + ".")
    for q, a in list(pairs.items()):
        for s in [
            "please " + q,
            q + " please",
            "hey " + q,
            q + " today",
            "can you tell me " + q,
            "well " + q,
            q + " friend",
            "hi " + q,
        ]:
            add(s, a)
        if (
            a.endswith(".")
            and len(a.split()) > 3
            and ("why" in q or "explain" in q or "computer" in q or "rain" in q)
        ):
            for follow in (
                "tell me more",
                "can you explain that more simply",
                "can you simplify it",
                "what do you mean",
                "say it again",
                "explain it more simply",
            ):
                add(
                    q + " next " + follow,
                    {
                        "Air": "Air spreads blue light in all directions.",
                        "A": (
                            "It follows instructions to work with information."
                            if "computer" in q
                            else a
                        ),
                        "Water": "Water falls from clouds." if "rain" in q else a,
                    }.get(a.split()[0], a),
                )
    for i in range(10):
        for j in range(10):
            for template in [
                "{} plus {}",
                "{} + {}",
                "what is {} plus {}",
                "add {} and {}",
                "how much is {} + {}",
                "what is {} + {}",
            ]:
                add(template.format(i, j), str(i + j))
    for i in range(170):
        w = "".join(rng.choices("abcdefgiklmnoprsuvwyz", k=7))
        for pattern_ in [
            "what is {}",
            "who made {}",
            "what will {} do",
            "what does {} mean",
            "explain {}",
            "what is my {}",
            "tell me about {}",
            "who is {}",
            "what color is my {}",
            "where is my {}",
            "predict the {}",
            "how many {} do i have",
            "what is the price of {}",
        ]:
            if rng.random() < 0.24:
                add(pattern_.format(w), "I do not know.")
        for prefix in rng.sample(
            [
                "say",
                "repeat",
                "please say",
                "just say",
                "repeat after me",
                "say only",
                "say the word",
                "echo",
                "repeat exactly",
                "write",
                "please repeat the word",
                "copy",
            ],
            3,
        ):
            add(prefix + " " + w, "#1")
    for (
        w
    ) in "red pink green yellow white orange blue purple black brown gold silver kiwi plum cat dog hello ben john ada elm joe jane sophia jay emir".split():
        for prefix in [
            "say",
            "repeat",
            "echo",
            "repeat the word",
            "just say",
            "write only",
            "say only",
        ]:
            add(prefix + " " + w, "#1")
        for template in [
            "my favorite color is {}",
            "my favourite colour is {}",
            "i like {}",
            "my name is {}",
            "my dog is called {}",
            "my cats name is {}",
            "my favorite food is {}",
            "i have a {} pen",
            "my hat is {}",
            "my book is {}",
            "my shirt is {}",
            "i have a {} dog",
            "the ball is {}",
        ]:
            topic = "name" if "name" in template or "called" in template else "color"
            for suffix in (
                [
                    "what is my name",
                    "what s my name",
                    "who am i",
                    "do you remember my name",
                    "what is the name",
                ]
                if topic == "name"
                else [
                    "what is my favorite color",
                    "what colour is it",
                    "what color was it",
                    "what color",
                    "which color is it",
                    "what color is my hat",
                    "what do i like",
                    "what was it",
                    "what is my favourite colour",
                ]
            ):
                for sep in [" next ", " "]:
                    if rng.random() < 0.35:
                        q = template.format(w) + sep + suffix
                        add(q, "#" + str(len(tokens(q)) - tokens(q).index(w)))
    # New-message examples teach the transition to ignore unrelated prior turns.
    core = list(pairs.items())
    for q, a in rng.sample(core, 900):
        if "next" not in q and not a.startswith("#"):
            add(
                rng.choice(
                    [
                        "hello",
                        "what is your name",
                        "how are you",
                        "thanks",
                        "tell me about birds",
                        "capital of japan",
                        "my pen is red",
                    ]
                )
                + " next "
                + q,
                a,
            )
    # Unknowns are a shared source feature, with an independent surface form.
    train = []
    valid = []
    for q, a in pairs.items():
        (valid if rng.random() < 0.055 else train).append([q, a])
    counts = collections.Counter(w for q, a in train for w in tokens(q))
    vocab = ["~"] + sorted(w for w, c in counts.items() if c >= 3)
    outs = ["!end"] + sorted({w for q, a in train for w in a.split()})
    assert not set(q for q, a in train + valid) & tests
    assert all(resolve(q, w) for q, a in pairs.items() for w in a.split())
    for name, rows in [("train", train), ("valid", valid)]:
        (P / (name + ".jsonl")).write_text("".join(json.dumps(x) + "\n" for x in rows))
    print(
        len(train),
        len(valid),
        len(vocab),
        len(outs),
        len(set(a.split()[0] for q, a in train)),
        max(len(a.split()) for q, a in train),
    )
    return train, valid, vocab, outs


if __name__ == "__main__":
    build()
