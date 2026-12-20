from pathlib import Path
import re, hashlib, random, collections, json, subprocess
from training.dataset import data

cache = Path(".cache")
cache.mkdir(exist_ok=True)
sources = [
    (
        "story",
        "https://huggingface.co/datasets/roneneldan/TinyStories/resolve/f54c09fd23315a6f9c86f9dc80f725de7d8f9c64/TinyStoriesV2-GPT4-train.txt",
        "3a0c076a6b84c43111a7b228780fba4ff93e44841fd95e6e7faf63085c6f73a7",
    ),
    (
        "aesop",
        "https://www.gutenberg.org/cache/epub/21/pg21.txt",
        "48f2d310226e175250988747ba4c81ff832a218b83c141b38c6dc047a25c1958",
    ),
]


def clean(s):
    return " ".join(re.findall("[a-z0-9]+", s.lower()))


def stories():
    p = cache / "clean"
    if not p.exists():
        seen = set()
        with (cache / "temp").open("w") as f:
            for name, url, digest in sources:
                src = cache / name
                if not src.exists():
                    subprocess.run(
                        [
                            "curl",
                            "-fsSL",
                            "--retry",
                            "3",
                            *(["-r", "0-33554431"] if name == "story" else []),
                            url,
                            "-o",
                            str(src),
                        ],
                        check=True,
                    )
                assert hashlib.sha256(src.read_bytes()).hexdigest() == digest
                raw = src.read_text(errors="ignore")
                if name == "aesop":
                    raw = raw.split("*** START OF")[1].split("*** END OF")[0]
                for line in re.split(r"[.!?]|<\|endoftext\|>", raw):
                    if re.search(
                        r"[@/0-9]|www|phone|address|blood|kill|death|died|dead|gun|sword|knife|fight|sex|naked|beer|wine|smoke|hate|stupid|hurt|idiot|war\b",
                        line,
                        re.I,
                    ):
                        continue
                    s = clean(line)
                    if 4 <= len(s.split()) <= 24 and s not in seen:
                        seen.add(s)
                        print(s, file=f)
                print(name, len(seen))
        (cache / "temp").replace(p)
    return p.read_text().splitlines()


def tasks():
    rng = random.Random(783)
    rows = {}
    test = {}

    def add(stage, q, a):
        q = clean(q)
        a = clean(a)
        if q not in rows:
            rows[q] = (stage, a)

    def hold(c, q, a):
        test[clean(q)] = (c, clean(a))

    def variants(stage, cat, prompts, a, probe):
        for q in prompts:
            for p in [
                "",
                "please ",
                "tell me ",
                "now ",
                "can you tell me ",
                "answer this ",
            ]:
                add(stage, p + q, a)
        hold(cat, probe, a)

    groups = {
        "animal": "cat dog horse mouse rabbit lion bear cow sheep duck frog bird fish pig fox monkey tiger",
        "food": "apple bread cake rice cheese egg carrot banana pear fruit soup",
        "color": "red blue green yellow black white pink brown",
        "place": "school house park town farm city beach garden",
        "toy": "ball doll kite puzzle",
        "body part": "hand foot head eye ear nose leg arm",
    }
    for group, items in groups.items():
        for x in items.split():
            variants(
                2,
                "meaning",
                [
                    f"what is a {x}",
                    f"what kind of thing is a {x}",
                    f"a {x} is a",
                    f"which group includes {x}",
                    f"{x} is what",
                ],
                group,
                f"what type of thing is a {x}",
            )
            for g in groups:
                if g == group or rng.random() < 0.24:
                    for p in ("is a", "is the", "can you tell me is a"):
                        add(2, f"{p} {x} a {g}", "yes" if group == g else "no")
    for (
        pair
    ) in "hot cold|up down|big small|day night|light dark|wet dry|open closed|fast slow|happy sad|left right|high low|hard soft|long short|old new|full empty|in out|good bad|first last|near far|yes no|before after|clean dirty|early late|more less|on off".split(
        "|"
    ):
        for x, y in [pair.split(), pair.split()[::-1]]:
            variants(
                3,
                "opposites",
                [
                    f"what is the opposite of {x}",
                    f"opposite of {x}",
                    f"{x} is the opposite of",
                    f"what is opposite to {x}",
                ],
                y,
                f"tell me the opposite of {x}",
            )
    for (
        x
    ) in "book hat ball shirt bag shoe coat dress paper toy doll hand foot dog cat child boy girl car tree house chair box cup".split():
        for y, z in [
            ("water", "wet"),
            ("rain", "wet"),
            ("fire", "hot"),
            ("sun", "warm"),
            ("ice", "cold"),
            ("snow", "cold"),
        ]:
            for f in [
                f"{x} in {y} gets",
                f"a {x} is in the {y} it gets",
                f"what happens to a {x} in {y}",
                f"how does a {x} feel in {y}",
            ]:
                add(3, f, z)
            if rng.random() < 0.35:
                hold("physical", f"the {x} in the {y} gets", z)
    for i in range(16):
        for j in range(16):
            for rel in ["greater", "smaller"]:
                a = "yes" if (i > j if rel == "greater" else i < j) else "no"
                for p in ["is", "please is", "tell me is"]:
                    add(3, f"{p} {i} {rel} than {j}", a)
            if i != j and rng.random() < 0.12:
                hold(
                    "logic",
                    f"is the number {i} greater than {j}",
                    "yes" if i > j else "no",
                )
            for p in ["", "what is ", "how much is "]:
                add(4, f"{p}{i} plus {j}", str(i + j))
    facts = """france paris italy rome japan tokyo china beijing germany berlin spain madrid england london canada ottawa india delhi egypt cairo greece athens portugal lisbon ireland dublin australia canberra mexico mexico_city brazil brasilia"""
    for x, y in zip(facts.split()[::2], facts.split()[1::2]):
        if x == "india":
            y = "new delhi"
        variants(
            4,
            "facts",
            [
                f"what is the capital of {x}",
                f"capital of {x}",
                f"the capital of {x} is",
                f"what city is the capital of {x}",
            ],
            y,
            f"which city is the capital of {x}",
        )
    for (
        pair
    ) in "grass green|snow white|sky blue|coal black|milk white|banana yellow|sun yellow|leaf green|strawberry red|ocean blue|cloud white|lemon yellow|carrot orange|blood red|ice white|fire orange".split(
        "|"
    ):
        x, y = pair.split()
        variants(
            4,
            "facts",
            [
                f"what color is {x}",
                f"what color is the {x}",
                f"the color of {x} is",
                f"color of {x}",
            ],
            y,
            f"which color is the {x}",
        )
    for s in """what do plants need|water and light
what do we breathe|air
what do we drink|water
what do bees make|honey
where do fish live|in water
why do we sleep|to rest
what melts in heat|ice
why use an umbrella|to stay dry
what do we need to see|light
what planet do we live on|earth
what gives us light|the sun
what freezes into ice|water
what comes after night|day
what falls from clouds|rain
what do we use to hear|ears
what do we use to see|eyes
what do we use to smell|nose
hello|hello there
hi|hi there
good morning|good morning
how are you|i am fine
how do you feel|i am fine
who are you|i am a model
what is your name|shortcut lm
thank you|you are welcome
good night|sleep well
bye|good bye
what do you like|i like books
can you help me|yes i can
what is my name|i do not know
what is tomorrow like|i do not know
where am i|i do not know
i am sad|i am sorry
i am happy|that is good
i am hungry|eat some food
i am thirsty|drink some water
i am tired|get some rest""".splitlines():
        q, a = s.split("|")
        variants(
            5,
            "dialogue" if len(q.split()) < 5 else "qa",
            [q, q + " please", q + " now"],
            a,
            "well " + q,
        )
    for x in "sam tom mia ben ana joe sue bob kim lily max rose".split():
        for y in groups["color"].split():
            for item in "ball hat car book shirt bag".split():
                for q in [
                    f"{x} has a {y} {item} what color",
                    f"the {item} is {y} what color is it",
                    f"my {item} is {y} what color",
                    f"{x} has a {y} {item} what color is the {item}",
                ]:
                    add(5, q, y)
            if rng.random() < 0.5:
                hold("context", f"{x} has a {y} toy what color is it", y)
    for x in "cat dog boy girl bird child man woman rabbit horse bear mouse".split():
        for y in "runs sleeps eats drinks plays walks jumps reads sits sings".split():
            for q in [f"the {x} {y}", f"a {x} {y}", f"today the {x} {y}"]:
                add(5, q, "it " + y)
            if rng.random() < 0.34:
                hold("grammar", f"now the {x} {y}", "it " + y)
    orig = sum(data(), [])
    for q, a in orig:
        add(5, q, a)
    assert not set(test) & (set(rows) | {q for q, _ in orig})
    splits = {i: [] for i in range(2, 6)}
    val = []
    for q, (stage, a) in rows.items():
        if rng.random() < 0.055 and (
            q.startswith(("please ", "now ", "tell me ")) or stage == 3
        ):
            val.append((q, a))
        else:
            splits[stage].append((q, a))
    return splits, val, [(c, q, a) for q, (c, a) in test.items()]


if __name__ == "__main__":
    s, v, e = tasks()
    print(list(map(len, s.values())), len(v), len(e))
    print(len(stories()))
