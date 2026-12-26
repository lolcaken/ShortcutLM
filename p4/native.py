"""Emit typed Shortcuts actions for the learned writer and mixed word / piece decoder."""

from v56.state import *
from p4.inference import init, active
from p4.runtime import KEY, manifest, pattern
from contextlib import contextmanager
from p4.identity import title, pick, IDS
from p4.adapters import custom, attach_gains

ICON = dict(WFWorkflowIconStartColor=2071128575, WFWorkflowIconGlyphNumber=61586)


def inspect_memory():
    with cond("$turns", 4, 0):
        show("No current conversation.")
    with cond("$turns", 2, 0):
        fields = split("$prior", "|")
        with cond(count(fields), 4, 11):
            labels = [
                "Name",
                "Enjoys",
                "Color",
                "City",
                "Pet",
                "Dislikes",
                "Friend",
                "Friend enjoys",
                "Previous city",
                "Previous color",
            ]
            show(
                "Working memory · predictions can be wrong\n"
                + "\n".join(
                    s + "  ·  " + index(fields, i) for i, s in enumerate(labels, 1)
                )
                + "\n\nNew Chat starts empty. To erase saved turns use Settings → Reset & Recovery."
            )
        with cond(count(fields), 0, 11):
            show("Memory unavailable. Start a new chat.")


def spec(m):
    return f"{m['role']} · {m['id']}\n{m['width']} channels · {m['outputs']} output IDs\n{m['parameters']-2*m['width']:,} decoder and encoder coefficients · shared neural memory\n{m['bytes']/1e6:.2f} MB · Preview 4"


def join(seq):
    return emit(
        "text.combine",
        text=attach(seq),
        WFTextSeparator="Custom",
        WFTextCustomSeparator=" ",
        **{"Show-text": True},
    )


def require(g, seq, n, code=203):
    c = count(seq)
    for op in (0, 2):
        with cond(c, op, n):
            g.fault(code)


def increment(k):
    put(k, calc("$" + k + "+1"))


def check(g, variable, upper):
    for op, bound in ((0, 1), (2, upper)):
        with cond(variable, op, bound):
            g.fault(301)


def lookup(g, key, target, size, fallback=None):
    if fallback:
        put(target, "$" + fallback)
        item_ = value("$weights", key)
        with has(item_):
            put(target, value(parse(item_), "n"))
    else:
        item_ = value("$weights", key)
        with cond(count(item_), 4, 0):
            g.fault(203)
        put(target, value(parse(item_), "n"))
    require(g, "$" + target, size)
    return "$" + target


def begin(g):
    # Snapshot for regeneration. Reuse a committed turn only in context mode.
    with cond("$regen", 4, 0):
        sett("savedContext", "-")
        with cond("$fresh", 4, 0):
            with cond("$context", 4, 1):
                with cond("$turns", 2, 0):
                    put("savedContext", "$prior")
    sett("recent", " ")
    for k in range(10):
        sett("m" + str(k), "-")
    with cond(ismatch("$savedContext", r"^-\Z"), 4, 0):
        fields = split("$savedContext", "|")
        require(g, fields, 11, 500)
        for k in range(10):
            put("m" + str(k), index(fields, k + 1))
        put("recent", index(fields, 11))
    put("newWords", "$tokens")
    put("newCount", count("$tokens"))
    put("tokens", matches(txt("$recent " + join("$newWords")), pattern))
    put("count", count("$tokens"))
    m = init("Spark")["writer"]
    gate = "^(?:" + "|".join(map(re.escape, sorted(active(m)))) + ")$"
    for j in range(4):
        sett(f"last{j}", "~")
    lookup(g, "t~", "pad", 40)
    setn("at", 1)
    with loop("$newCount"):
        put("current", get("$newWords", "$at"))
        with cond(ismatch("$last3", gate), 4, 1):
            for j in range(5):
                key = "t" + (f"$last{j}" if j < 4 else "$current")
                lookup(g, key, "e" + str(j), 40, "pad")
            setn("rank", 0)
            setn("slot", 0)
            for k in range(8):
                score = calc(
                    "+".join(index(f"$e{j}", j * 8 + k + 1) for j in range(5)) + "-672"
                )
                with cond(score, 2, "$rank"):
                    put("rank", score)
                    setn("slot", k + 1)
            for k in range(8):
                with cond("$slot", 4, k + 1):
                    if k in (2, 3):
                        with cond(
                            same_hash(digest("$m" + str(k)), digest("$current")), 4, 0
                        ):
                            put("m" + str(11 - k), "$m" + str(k))
                    put("m" + str(k), "$current")
        for j in range(3):
            put("last" + str(j), "$last" + str(j + 1))
        put("last3", "$current")
        increment("at")


def commit():
    lower = emit(
        "text.changecase",
        text=attach("$answer"),
        WFCaseType="lowercase",
        **{"Show-text": True},
    )
    q = join(matches(join("$newWords"), r"(?:\S+ ){0,4}\S+$"))
    a = join(matches(join(matches(lower, pattern)), r"^\S+(?: \S+){0,3}"))
    sett(
        "prior",
        "|".join("$m" + str(k) for k in range(10)) + "|" + q + " rr " + a + " next",
    )


def consider(score, key):
    # One rejection test for most logits. Retain the previous winner for sampling.
    with cond(score, 2, "$runner"):
        with cond(score, 0, "$peak"):
            put("runner", score)
            put("other", number(key) if type(key) == int else key)
        with cond(score, 2, "$peak"):
            put("runner", "$peak")
            put("other", "$chosen")
            put("peak", score)
            put("chosen", number(key) if type(key) == int else key)


@contextmanager
def legal(w, m):
    if w.startswith("#"):
        n = int(w[1:])
        with cond("$count", 2, n):
            before = get("$tokens", calc(f"$count-{n}"))
            with cond(ismatch(before, "^(?:" + "|".join(m["source"]) + ")$"), 4, 1):
                yield
    elif w.startswith("!m"):
        with cond(ismatch("$m" + w[2:], r"^-$"), 4, 0):
            yield
    else:
        yield


def infer(name, g):
    m = init(name)
    d = m["width"]
    o = m["outputs"]
    first = m["routes"][0]
    assert all(not o[k].startswith(("#", "!m")) for r in m["routes"][1:] for k in r)
    ui = number(1)
    zero = number(0)
    put("at", ui)
    for key in ("ended", "produced", "olderCode", "oldCode", "code"):
        put(key, zero)
    sett("answer", " ")
    lookup(g, "k~", "fallback", 2 * d)
    with loop(calc("$count+$limit-1")):
        with cond("$ended", 4, 0):
            with cond("$at", 1, "$count"):
                word = get("$tokens", "$at")
                lookup(g, "k" + word, "row", 2 * d, "fallback")
            with cond("$at", 2, "$count"):
                lookup(g, "y$code", "row", 2 * d)
            with cond("$at", 4, 1):
                for j in range(d):
                    put(f"h{j}", calc(index("$row", j + 1) + "-128"))
            with cond("$at", 2, 1):
                for j in range(d):
                    put(
                        f"h{j}",
                        calc(
                            f"($h{j})*"
                            + index("$row", j + d + 1)
                            + "/127+"
                            + index("$row", j + 1)
                            + "-128"
                        ),
                    )
            with cond("$at", 3, "$count"):
                setn("peak", -1000000000)
                setn("runner", -1000000000)
                put("chosen", zero)
                put("other", zero)
                hidden = [calc(f"(abs($h{j})+($h{j}))*$gain{j}/256") for j in range(d)]
                with cond("$code", 4, 0):
                    for i in first:
                        with legal(o[i], m):
                            terms = [
                                f"({x})*({w})"
                                for x, w in zip(hidden, m["head"][i])
                                if w
                            ]
                            z = calc(reduce_terms(terms) + f"+({m['bias'][i]})")
                            consider(z, i + 1)
                with cond("$code", 2, 0):
                    ids = value("$weights", "s$code")
                    length = count(ids)
                    with cond(length, 0, 4):
                        g.fault(203)
                    put("candidate", ui)
                    with loop(length):
                        token = calc(get(ids, "$candidate") + "+0")
                        head = lookup(g, "w" + token, "head", d + 1)
                        terms = [
                            f"({h})*(" + index(head, j + 1) + "-128)"
                            for j, h in enumerate(hidden)
                        ]
                        z = calc(
                            reduce_terms(terms, 4)
                            + "+("
                            + index(head, d + 1)
                            + "-32768)"
                        )
                        consider(z, token)
                        increment("candidate")
                with cond("$temp", 2, 0):
                    with cond("$other", 2, 0):
                        gap = calc("($peak-($runner))*10/(1024*$temp)")
                        with cond(gap, 0, 20):
                            prob = calc("1000000/(1+2.718281828459^(" + gap + "))")
                            draw = emit(
                                "number.random",
                                WFRandomNumberMinimum=1,
                                WFRandomNumberMaximum=1000000,
                            )
                            with cond(draw, 1, prob):
                                put("chosen", "$other")
                check(g, "$chosen", len(o))
                with cond("$chosen", 4, 1):
                    put("ended", ui)
                with cond("$chosen", 4, "$code"):
                    put("ended", ui)
                    g.fault(401, False)
                with cond("$chosen", 4, "$oldCode"):
                    with cond("$code", 4, "$olderCode"):
                        put("ended", ui)
                        g.fault(401, False)
                with cond("$ended", 4, 0):
                    put("olderCode", "$oldCode")
                    put("oldCode", "$code")
                    put("code", "$chosen")
                    put("piece", txt(get("$vocab", "$code")))
                    with cond("$produced", 4, 0):
                        for i in first:
                            w = o[i]
                            if w.startswith("#"):
                                with cond("$code", 4, i + 1):
                                    put(
                                        "piece",
                                        get("$tokens", calc("$count+1-" + w[1:])),
                                    )
                            if w.startswith("!m"):
                                with cond("$code", 4, i + 1):
                                    put("piece", "$m" + w[2:])
                        put("answer", "$piece")
                    with cond("$produced", 2, 0):
                        sett("answer", "$answer $piece")
                    with cond(ismatch("$piece", r"\S"), 4, 0):
                        g.fault(301)
                    increment("produced")
            increment("at")
    put(
        "answer",
        emit(
            "text.replace",
            WFInput=attach("$answer"),
            WFReplaceTextFind=" _",
            WFReplaceTextReplace="",
            WFReplaceTextRegularExpression=False,
            WFReplaceTextCaseSensitive=True,
        ),
    )


def generate():
    import sys
    from v56.app import generate as shared

    shared(sys.modules[__name__])


if __name__ == "__main__":
    generate()
