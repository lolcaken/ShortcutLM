"""Vocabulary normalization shared by the compiler and trainer."""

import re, string

plans = {"NanoV4": (24, 10420), "MicroV4": (40, 25000), "ExperimentalV4": (64, 78125)}
aliases = {}
for k, line in {
    "hello": "yo hey heyy heyyy hallo helloo helo hellooo hola hii hiii hai heya wassup sup howdy greetings yoo yooyoo",
    "how are you": "wsg wyd howru hru wbu",
    "you": "u ya yu yall",
    "your": "ur yr",
    "are": "r",
    "please": "pls plz",
    "thank you": "thanks thx tysm ty thanx",
    "good bye": "cya goodbye later",
    "what is": "whats wats watz",
    "what": "wut wat",
    "i am": "im",
    "color": "colour",
    "unknown": "idk",
    "yes": "yeah yep yup",
    "no": "nah nope",
    "friend": "bro bruh dude buddy",
    "good": "great awesome nice cool",
    "happy": "glad excited",
    "sad": "upset unhappy",
    "hungry": "starving",
    "fine": "ok okay",
    "help": "halp",
    "joke": "jokes",
    "who is": "whos",
    "name": "naem nmae",
    "world": "wrld",
}.items():
    for w in line.split():
        if " " not in k:
            aliases[w] = k
pattern = r"[a-z0-9]+|[^\x00-\x7f\s]+"


def tokens(q):
    return re.findall(pattern, q.lower())


def fallback(w):
    return "~" + w[:1] if w[:1] in string.ascii_lowercase else "~"


def lookup(word, previous, ix):
    return ix.get(previous + " " + word, ix.get(word, ix.get(fallback(word), ix["~"])))


def encode(q, ix):
    words = tokens(q) or ["~"]
    return [lookup(w, words[j - 1] if j else "", ix) for j, w in enumerate(words)]
