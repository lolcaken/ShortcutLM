"""Fresh fixed transfer set for the second schedule, separate from the development set."""

import itertools, random
from v5.tasks import colors, names


def fresh(add):
    rng = random.Random(906)
    items = "helmet feather plate shoe piano leaf scarf towel bicycle train shirt backpack umbrella pencil rug vase belt button chair sofa mirror spoon box ladder poster jacket pillow gift suitcase bag".split()
    for x, y in itertools.permutations(colors, 2):
        for noun in items:
            alt = rng.choice([x, y])
            who = rng.choice(names)
            add("attribute", f"{who} has one {x} {noun} today what color is it", x)
            add(
                "negation",
                f"the {noun} is not {y} the {noun} is {x} what is its color",
                x,
            )
            add(
                "contrast",
                f"it is a {x} {noun} not a {y} one is it {alt}",
                "yes" if alt == x else "no",
            )
            add("turn_color", f"i found a {x} {noun} next can you tell me its color", x)
            add(
                "turn_check",
                f"my favorite {noun} is {x} next is it {alt}",
                "yes" if alt == x else "no",
            )
            add(
                "fictional",
                f"the {noun} is {y} and the vurnet is {x} what color is the vurnet",
                x,
            )
            second = rng.choice([a for a in items if a != noun])
            add(
                "pair",
                f"a {x} {noun} is near a {y} {second} what color is the {noun}",
                x,
            )
    for a, b in itertools.permutations(names, 2):
        for verb in "helps sees follows finds visits".split():
            for place in [
                "in town",
                "in the park",
                "at noon",
                "after school",
                "in the morning",
                "on sunday",
            ]:
                add("actor", f"{a} {verb} {b} {place} who {verb} {b}", a)
                add("recipient", f"{a} {verb} {b} {place} who does {a} {verb[:-1]}", b)
    for a, b in itertools.product(range(16), repeat=2):
        for start in ["i wonder", "can you say", "tell us", "just answer", "in math"]:
            add("numeric", f"{start} is {a} smaller than {b}", "yes" if a < b else "no")
    for obj in items:
        for substance, result in [
            ("water", "wet"),
            ("ice", "cold"),
            ("fire", "hot"),
            ("rain", "wet"),
        ]:
            for word in ["left", "put", "placed"]:
                add(
                    "physical",
                    f"when the {obj} is {word} in {substance} it gets",
                    result,
                )
    for country, capital in [
        ("france", "paris"),
        ("greece", "athens"),
        ("japan", "tokyo"),
        ("italy", "rome"),
        ("spain", "madrid"),
        ("portugal", "lisbon"),
        ("canada", "ottawa"),
        ("germany", "berlin"),
    ]:
        for person in names:
            for phrase in ["wants to know", "asks me", "asks you", "asked"]:
                add(
                    "fact",
                    f"{person} {phrase} what is the capital of {country}",
                    capital,
                )
    for actor in [
        "cat",
        "dog",
        "rabbit",
        "boy",
        "girl",
        "mouse",
        "bird",
        "bear",
        "horse",
        "fox",
    ]:
        for verb in ["runs", "jumps", "sleeps", "walks", "eats", "drinks"]:
            for adj in ["small", "little", "tall", "happy", "quiet"]:
                add("pronoun", f"the {adj} {actor} {verb} now", f"it {verb}")
    for thing in [
        "veplin",
        "zintobo",
        "numfer",
        "sargit",
        "croobil",
        "kelluz",
        "furnik",
        "ximrup",
        "quetle",
        "crazeeb",
    ]:
        for start in [
            "what year did they invent",
            "what is the price of",
            "which city is home to",
            "who discovered",
            "who owns",
        ]:
            add("unsupported", f"{start} the {thing}", "i do not know")
