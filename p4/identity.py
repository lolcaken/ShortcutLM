"""New public identifiers. Only training/checkpoint paths retain the legacy names."""

LEGACY = dict(Nano="Spark", Micro="Orbit", Experimental="Zenith")
FAMILY = list(LEGACY.values())
ROLE = dict(Spark="Lightweight", Orbit="Balanced", Zenith="Flagship")
GLYPH = dict(Spark="ϟ", Orbit="◎", Zenith="✦")
IDS = {n: f"shortcutlm-{n.lower()}-5.6-p4" for n in FAMILY}
ALIASES = {
    s: n for old, n in LEGACY.items() for s in [old, n, "ShortcutLM " + n, IDS[n]]
}
OLD = {n: old for old, n in LEGACY.items()}


def title(name):
    return "ShortcutLM " + ALIASES[name]


def pick(name):
    n = ALIASES[name]
    return f"{GLYPH[n]}  {n}  ·  {ROLE[n]}"


STAGE = dict(Spark="replay", Orbit="chat", Zenith="chat")


def checkpoint(name):
    name = ALIASES[name]
    return STAGE[name] + OLD[name]
