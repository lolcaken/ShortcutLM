"""Original curricula. The evaluation uses separate wording and object sets."""

import itertools, random
from v4.refine import extra
from v4.data import data, banned
from v4.spec import tokens

colors = "red blue black white green pink brown yellow".split()
names = "sam ben sue bob joe mia tom".split()
objects = "cup hat shirt car toy box key pen book flower chair ball".split()


def pairs():
    rng = random.Random(341)
    records = dict(data()[0] + extra())

    def add(q, a):
        records[" ".join(tokens(q))] = a

    for x, y in itertools.permutations(names, 2):
        for verb in ["helps", "sees", "follows", "finds", "visits"]:
            for pre in ["", "today ", "now "]:
                for suffix in ["", " today"]:
                    add(f"{pre}{x} {verb} {y}{suffix} who {verb} {y}", x)
                    add(f"{pre}{x} {verb} {y}{suffix} who does {x} {verb[:-1]}", y)
    for x, y in itertools.permutations(colors, 2):
        for item in objects:
            for form in [
                f"the {item} is not {x} it is {y}",
                f"the {item} is {y} not {x}",
            ]:
                add(form + " what color is it", y)
                for z in [x, y]:
                    add(form + f" is it {z}", "yes" if z == y else "no")
            a = rng.choice(names)
            other = rng.choice([w for w in objects if w != item])
            for pre in [f"{a} has", "i see"]:
                q = f"{pre} a {x} {item} and a {y} {other}"
                add(q + f" what color is the {item}", x)
                add(q + f" what color is the {other}", y)
            for form in [
                f"my {item} is {x}",
                f"remember my {item} is {x}",
                f"i have a {x} {item}",
            ]:
                for ask in [
                    "what color is it",
                    f"what color is my {item}",
                    "tell me the color",
                ]:
                    add(form + " next " + ask, x)
    for item in objects:
        for x in colors:
            for neg in ["", "not "]:
                add(f"the {item} is {neg}{x} is the {item} {x}", "no" if neg else "yes")
                add(f"my {item} is {neg}{x} next is it {x}", "no" if neg else "yes")
            add(f"say the color {x} of the {item}", x)
    for x in names:
        for form in ["my name is", "i am", "remember my name is", "call me"]:
            for query in [
                "what is my name",
                "who am i",
                "say my name",
                "do you know my name",
            ]:
                add(f"{form} {x} next {query}", x)
    for a, b in [(0, 0)] + list(itertools.product(range(16), repeat=2)):
        for prefix in ["please add", "add together", "sum of", "add"]:
            add(f"{prefix} {a} and {b}", str(a + b))
        for w in ["less", "smaller"]:
            add(f"is {a} {w} than {b}", "yes" if a < b else "no")
    for key, answer in [
        ("ice", "ice is cold water"),
        ("the sun", "the sun is a star"),
        ("the earth", "earth is a planet"),
        ("a rose", "a rose is a flower"),
        ("water", "water is a liquid"),
        ("a bee", "a bee is an insect"),
        ("a whale", "a whale is a mammal"),
        ("a dog", "a dog is an animal"),
    ]:
        for start in [
            "please explain",
            "explain",
            "can you explain",
            "describe",
            "please describe",
            "explain to me",
            "how do you describe",
            "can you describe",
        ]:
            for end in [
                "",
                " please",
                " simply",
                " in a sentence",
                " for me",
                " today",
            ]:
                add(f"{start} {key}{end}", answer)
    for w in [
        "hi",
        "hello",
        "yo",
        "hey",
        "hola",
        "sup",
        "hii",
        "heyy",
        "helo",
        "hiya",
        "howdy",
    ]:
        for end in [
            "",
            " friend",
            " mate",
            " bro",
            " there",
            " bot",
            " dude",
            " stranger",
            " again",
            " today",
        ]:
            add(w + end, "hello there")
    for word in [
        "blorp",
        "norga",
        "flep",
        "zzxx",
        "zargon",
        "plonk",
        "glorp",
        "qxqw",
        "zabba",
    ]:
        for start in [
            "what is",
            "where is",
            "define",
            "who is",
            "tell me about",
            "explain",
            "who made",
            "how big is",
            "",
        ]:
            for end in ["", " please", " now"]:
                add(start + " " + word + end, "i do not know")
    held = banned()
    return [(q, a) for q, a in records.items() if q not in held]


def broaden(rows):
    """Second supervised curriculum. Expand prompts independently of scoring."""
    r = dict(rows)
    rng = random.Random(99)

    def teach(q, a):
        r.setdefault(" ".join(tokens(q)), a)

    for noun in objects:
        for c in colors:
            for other in colors:
                if c == other:
                    continue
                for f in [
                    f"this {noun} is {c} not {other}",
                    f"that {noun} is not {other} but {c}",
                    f"i see a {c} {noun} not a {other} one",
                ]:
                    teach(f + " which color is correct", c)
                    teach(f + f" what color is the {noun}", c)
                for intro in [
                    f"i own a {c} {noun}",
                    f"i have one {c} {noun}",
                    f"remember a {c} {noun}",
                ]:
                    for color, truth in [(c, "yes"), (other, "no")]:
                        teach(f"{intro} next is it {color}", truth)
                        teach(f"{intro} is the {noun} {color}", truth)
            for who in names:
                for verb in ["buys", "picks", "holds"]:
                    teach(f"{who} {verb} a {c} {noun} what color is it", c)
    for k, v in [
        ("ice", "ice is solid water"),
        ("a bee", "a bee is an insect"),
        ("the sun", "the sun is a star"),
        ("earth", "earth is a planet"),
        ("a dog", "a dog is an animal"),
        ("a whale", "a whale is a mammal"),
        ("a rose", "a rose is a flower"),
        ("water", "water is a liquid"),
        ("a car", "a car is a vehicle"),
        ("a snake", "a snake is a reptile"),
        ("the moon", "the moon is a satellite"),
        ("steam", "steam is a gas"),
        ("a carrot", "a carrot is a vegetable"),
        ("an apple", "an apple is a fruit"),
    ]:
        for start in [
            "please describe",
            "explain",
            "explain to me",
            "explain what",
            "describe",
            "can you explain",
            "what can you say about",
            "tell me something about",
        ]:
            for end in [
                " simply please",
                " in one sentence",
                " in a few words",
                " for a friend",
                " to me",
                " in simple terms",
                " now please",
                "",
            ]:
                teach(start + " " + k + end, v)
    for q, a in list(r.items()):
        if a == "ice is cold water":
            r[q] = "ice is solid water"
    for noun in objects + [
        "robot",
        "computer",
        "rainbow",
        "planet",
        "clock",
        "cloud",
        "train",
        "animal",
        "bird",
        "phone",
        "school",
        "plant",
        "cake",
        "city",
        "flower",
    ]:
        for start in [
            "how can i make",
            "who made the first",
            "how do i make",
            "how do you build",
            "how does a",
            "how can i fix a",
            "why is my",
            "who owns the",
            "what year was the first",
            "what does it cost to buy a",
        ]:
            for end in ["", " at home", " work today", " in my town", " work please"]:
                teach(start + " " + noun + end, "i do not know")
    for feeling, answer in [
        ("sad", "i am sorry"),
        ("tired", "get some rest"),
        ("sleepy", "get some rest"),
        ("hungry", "eat some food"),
        ("thirsty", "drink some water"),
        ("happy", "that is good"),
    ]:
        for prefix in [
            "i feel",
            "i am very",
            "i feel very",
            "i am",
            "im really",
            "i feel a little",
            "today i am",
            "i am really",
            "i feel so",
        ]:
            for end in [
                " now",
                " today",
                " can you help",
                " right now",
                " this morning",
                "",
            ]:
                teach(f"{prefix} {feeling}{end}", answer)
    for thing in [
        "music",
        "animals",
        "stories",
        "books",
        "friends",
        "dogs",
        "cats",
        "cars",
        "food",
        "the sun",
        "birds",
        "sports",
    ]:
        for prefix in [
            "i love",
            "i really like",
            "i like",
            "i enjoy",
            "i love to read about",
            "i am happy about",
        ]:
            for end in [" too", " a lot", "", " so much"]:
                teach(f"{prefix} {thing}{end}", "that is good")
    excluded = banned()
    return [(q, a) for q, a in r.items() if q not in excluded]
