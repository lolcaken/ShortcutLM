"""Cached public sentences, original QA and deterministic sparse table selection."""

import collections, random, json, re, string, functools
from pathlib import Path
from fast.train import corpus
from fast.audit import probes
from v2.transfer import challenge
from v2.data import tasks, stories

cache = Path(".cache")
from v4.spec import *


def fresh():
    rows = []
    for w in "hey yo sup heyyy hii howdy hello".split():
        for who in ["there pal", "my good friend", "from here", "little model"]:
            rows.append((w + " " + who, "hello there"))
    for x in ["yellow", "red", "brown", "pink", "green", "white", "black", "blue"]:
        for o in ("book", "hat", "car", "house"):
            rows.append((f"there is one {x} {o} what colour is this", x))
    for q, a in [
        ("whats your name today", "shortcut lm"),
        ("hello how r u doing", "i am fine"),
        ("many thx", "you are welcome"),
        ("do u know my name", "i do not know"),
        ("im feeling hungry", "eat some food"),
        ("hru today", "i am fine"),
        ("how r u my friend", "i am fine"),
        ("whats the capital of italy please", "rome"),
        ("what colour is the grass today", "green"),
        ("tell me the capital city of japan now", "tokyo"),
    ]:
        rows.append((q, a))
    return rows


def banned():
    _, val, test = tasks()
    return {q for q, _ in val + probes() + challenge() + fresh()} | {
        q for c, q, a in test
    }


@functools.lru_cache(None)
def data():
    base, val = corpus()
    held = banned()
    extra = {}

    def add(q, a):
        q = " ".join(tokens(q))
        if q not in held:
            extra[q] = a

    for line in """hello there|hello hey yo hi sup wassup heyy helo howdy greetings hola good afternoon
i am fine|how are you hru wsg howru
you are welcome|thanks thx ty tysm thank you
i can help|help help me what can you do
i do not know|idk who am i where am i what time is it
shortcut lm|whats your name what is your name
i am a model|who are you what are you are you a robot
i like books|what do you like
i am sorry|sorry i am sad
good bye|bye goodbye cya
that is good|ok okay cool nice awesome good lol haha
get some rest|i am tired
drink some water|i am thirsty
eat some food|i am hungry""".splitlines():
        a, qs = line.split("|")
        for q in (
            qs.split() if qs.startswith(("hello ", "thanks ", "bye ", "ok ")) else [qs]
        ):
            for pre in ("", "hey ", "please ", "well ", "hi ", "yo "):
                for post in (
                    "",
                    " bro",
                    " friend",
                    " now",
                    " please",
                    " dude",
                    " there",
                    " again",
                    " today",
                ):
                    add(pre + q + post, a)
    for q, a in [
        ("hru", "i am fine"),
        ("how r u", "i am fine"),
        ("how are u", "i am fine"),
        ("wyd", "i am here"),
        ("wsg", "hello there"),
        ("whats up", "hello there"),
        ("whats your name", "shortcut lm"),
        ("who r u", "i am a model"),
        ("help", "i can help"),
        ("what can you do", "i can help"),
        ("good morning", "good morning"),
        ("who are you", "i am a model"),
        ("tell me a joke", "why did the chicken cross the road"),
        ("joke", "why did the chicken cross the road"),
        ("im sad", "i am sorry"),
        ("im tired", "get some rest"),
        ("im hungry", "eat some food"),
        ("im thirsty", "drink some water"),
        ("what s your name", "shortcut lm"),
        ("i m tired", "get some rest"),
        ("i m sad", "i am sorry"),
        ("i m hungry", "eat some food"),
        ("are you real", "i am a model"),
        ("can you talk", "yes i can"),
        ("whats ur name", "shortcut lm"),
    ]:
        for pre in ("", "hey ", "hello ", "hi ", "yo ", "please ", "well ", "so "):
            for post in ("", " friend", " dude", " please", " now", " bro", " again"):
                add(pre + q + post, a)
    for q, a in base:
        if q.startswith(
            (
                "what color",
                "what is",
                "how are you",
                "what do",
                "where do",
                "who are you",
                "what kind",
            )
        ):
            for x in [
                q.replace("color", "colour"),
                q.replace("what is", "whats"),
                q.replace("you", "u"),
                q + " today",
                "can u tell me " + q,
            ]:
                if x != q:
                    add(x, a)
    for who in "sam tom ben mia joe alex nick ava ted jane ella sue".split():
        for col in "red green blue white black yellow brown pink".split():
            for (
                thing
            ) in "pencil truck house sock bird train dress shirt balloon".split():
                for line in (
                    f"{who} has a {col} {thing} what colour is it",
                    f"{who} has a {col} {thing} what color is that",
                    f"the {thing} is {col} what color is the {thing}",
                    f"i see a {col} {thing} which color is it",
                    f"{who} has a {col} {thing} tell me its color",
                ):
                    add(line, col)
    for x, y in [
        ("sun", "star"),
        ("earth", "planet"),
        ("moon", "satellite"),
        ("water", "liquid"),
        ("ice", "solid"),
        ("steam", "gas"),
        ("rose", "flower"),
        ("apple", "fruit"),
        ("carrot", "vegetable"),
        ("car", "vehicle"),
        ("oak", "tree"),
        ("snake", "reptile"),
        ("salmon", "fish"),
        ("bee", "insect"),
        ("whale", "mammal"),
        ("eagle", "bird"),
        ("dog", "animal"),
    ]:
        for p in [
            "what is a",
            "what kind of thing is a",
            "what is",
            "tell me about",
            "define",
            "what type is a",
            "what is an",
        ]:
            for f in ["", "please ", "now ", "can you say "]:
                add(f + p + " " + x, y)
    rows = dict(base)
    for q, a in extra.items():
        rows.setdefault(q, a)
    assert not held & rows.keys()
    return list(rows.items()), val


def public():
    import pickle

    p = cache / "v4public.pkl"
    if p.exists():
        return pickle.loads(p.read_bytes())
    words = collections.Counter()
    pairs = collections.Counter()
    held = banned()
    for line in stories():
        if line in held:
            continue
        s = line.split()
        words.update(s)
        pairs.update(a + " " + b for a, b in zip(s, s[1:]))
    p.write_bytes(pickle.dumps((words, pairs)))
    return words, pairs


def vocab(name):
    rows, val = data()
    d, n = plans[name]
    counts, pairs = public()
    outputs = list(dict.fromkeys(w for q, a in rows for w in a.split()))
    assert len(outputs) < 256
    voc = list(dict.fromkeys(w for q, a in rows for w in q.split()))
    voc += ["~"] + ["~" + w for w in string.ascii_lowercase]
    # Only nonterminal words need an autoregressive feedback row.
    voc += list(dict.fromkeys("_" + w for q, a in rows for w in a.split()[:-1]))
    voc = list(dict.fromkeys(voc + [w for w, c in counts.most_common() if c >= 2]))
    voc = voc[: min(n - 1200, len(voc))]
    voc += [w for w, c in pairs.most_common(n - len(voc))]
    assert len(voc) == n
    return voc, outputs


if __name__ == "__main__":
    print(len(data()[0]), flush=True)
    for name in plans:
        v, o = vocab(name)
        print(name, len(v), len(o), sum(" " in w for w in v), flush=True)
