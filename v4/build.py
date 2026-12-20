"""Bounded-expression V4 compiler. Weight lookup never interpolates user text into math."""

from compiler.generate import *
from v4.interface import home, finish, vector, update, number

import hashlib, gzip
from v4.spec import plans, pattern, aliases


def index(row, i):
    return emit(
        "getitemfromlist",
        WFInput=attach(row),
        WFItemSpecifier="Item At Index",
        WFItemIndex=i,
    )


def load_model(name):
    root = Path("models", name)
    cfg = json.loads((root / "model.json").read_text())
    p = root / "rows.bin"
    if p.exists():
        raw = p.read_bytes()
    else:
        raw = gzip.decompress(
            b"".join(f.read_bytes() for f in sorted(root.glob("rows.gz.*")))
        )
    assert hashlib.sha256(raw).hexdigest() == cfg["digest"]
    width = 2 * cfg["d"]
    assert len(raw) == len(cfg["v"]) * width and max(raw) <= 99
    cfg["rows"] = {w: raw[i * width : (i + 1) * width] for i, w in enumerate(cfg["v"])}
    for a, b in aliases.items():
        if b in cfg["rows"] and a not in cfg["rows"]:
            cfg["rows"][a] = cfg["rows"][b]
    return cfg


def has(a):
    return group(
        "conditional",
        WFInput=dict(Type="Variable", Variable=attach(a)),
        WFCondition=100,
    )


def build(name):
    A.clear()
    m = load_model(name)
    d = m["d"]
    out = m["out"]
    v5 = "mix" in m
    assert len(out) == (234 if v5 else 224)
    codes = [f"{k:02d}" for k in range(100)]
    params = {
        "k"
        + (w.replace("_", "-", 1) if v5 and w[1:2] == "_" else w): "v"
        + "".join(map(codes.__getitem__, row))
        for w, row in m["rows"].items()
    }
    one = number(1)
    zero = number(0)
    put("limit", number(16 if v5 else 8))
    put("history", txt(" "))
    for key in ("again", "turns", "loaded", "details"):
        put(key, zero)
    with loop(100):
        put("send", zero)
        with cond("$again", 4, 0):
            home(name, m)
        with cond("$again", 4, 1):
            put("question", ask("Chat with AI • Next question"))
            put("again", zero)
            put("send", one)
        if v5:
            with cond("$again", 4, 2):
                put(
                    "question",
                    ask("Follow up • Ask about the last message (24 words combined)"),
                )
                put("again", zero)
                put("send", number(2))
        with cond("$send", 2, 0) if v5 else cond("$send", 4, 1):
            chat(m, d, out, params, one, zero)
    show("Session complete. Run ShortcutLM again to start a new session.")
    save(name)
    print(
        name,
        len(A),
        bounds(A),
        Path("shortcuts/generated", name + ".shortcut").stat().st_size,
        flush=True,
    )


def chat(m, d, out, params, one, zero):
    prompt = "$question"
    v5 = "mix" in m
    if v5:
        put("combined", txt(prompt))
        with cond("$send", 4, 2):
            put("combined", txt("$prior next $question"))
        prompt = "$combined"
    lower = emit(
        "text.changecase",
        text=attach(prompt),
        WFCaseType="lowercase",
        **{"Show-text": True},
    )
    words = emit("text.match", text=attach(lower), WFMatchTextPattern=pattern)
    total = emit("count", Input=attach(words), WFCountType="Items")
    with cond(total, 2, 24):
        show("Try a shorter question (24 words or fewer).")
    with cond(total, 1, 24):
        with cond("$loaded", 4, 0):
            put(
                "weights",
                emit(
                    "detect.dictionary",
                    WFInput=attach(txt(json.dumps(params, separators=(",", ":")))),
                ),
            )
            put("vocab", table(out))
            put("loaded", one)
        infer(m, d, one, zero, words, total)
        finish(v5)


def infer(m, d, one, zero, words, total):
    v5 = "mix" in m
    if v5:
        put("previousCode", zero)
    lookup = "$weights"

    def row(s):
        return emit(
            "getvalueforkey",
            WFInput=attach(lookup),
            WFDictionaryKey=fmt("k" + s),
            WFGetDictionaryValueType="Value",
        )

    vocab = "$vocab"
    unknown = row("~")
    put("ended", zero)
    put("produced", zero)
    n = put("count", total)
    put("input", txt("~"))
    with cond(total, 2, 0):
        put("input", get(words, one))
    with cond(total, 0, 1):
        put("count", one)
    put("last", txt("~"))
    put("answer", txt(" "))
    j = put("j", one)
    with loop(calc(n + "+$limit-1")):
        with cond("$ended", 4, 0):
            put("found", zero)
            if v5:
                # In the first QA position, the empty previous initial shares
                # the feedback embedding where one exists.
                with cond(j, 4, 1):
                    start = row("_$input")
                    with has(start):
                        put("active", start)
                        put("found", one)
            with cond(j, 1, n):
                with cond(j, 2, 1):
                    pair = row("$last-$input" if v5 else "$last $input")
                    with has(pair):
                        put("active", pair)
                        put("found", one)
            with cond("$found", 4, 0):
                entry = row("$input")
                with has(entry):
                    put("active", entry)
                    put("found", one)
            with cond("$found", 4, 0):
                with cond(j, 2, n):
                    put("ended", one)
                put("active", unknown)
                if not v5:
                    first = emit(
                        "text.match", text=attach("$input"), WFMatchTextPattern="^[a-z]"
                    )
                    number = emit("count", Input=attach(first), WFCountType="Items")
                    with cond(number, 2, 0):
                        put("active", row("~" + get(first, one)))
            if v5:
                first = emit(
                    "text.match", text=attach("$input"), WFMatchTextPattern="^."
                )
                put("last", get(first, one))
            else:
                put("last", "$input")
            with cond("$ended", 4, 0):
                v = vector("$active", d)
                # Store 10x the previous state. On the first word there is no prior state.
                with cond(j, 4, 1):
                    for k in range(d):
                        put(f"x{k}", update(v, k, d))
                with cond(j, 2, 1):
                    for k in range(d):
                        if v5:
                            b = index(v, k + 1)
                            g = index(v, d + k + 1)
                            put(f"x{k}", calc(f"($x{k})*({g}-100)/70+({b}-150)"))
                        else:
                            put(f"x{k}", update(v, k, d, f"$x{k}"))
                with cond(j, 3, n):
                    if v5:
                        hidden = [
                            f"($x{k}+($x{(k-1)%d})*({w:.9f}))"
                            for k, w in enumerate(m["mix"])
                        ]
                        relu = [calc(f"(abs({x})+{x})/20") for x in hidden]
                    else:
                        relu = [calc(f"(abs($x{k})+($x{k}))/20") for k in range(d)]
                    sums = []
                    for weights, b in zip(m["head"], m["bias"]):
                        terms = [f"({a})*({w:.9f})" for a, w in zip(relu, weights)]
                        sums.append(reduce_terms(terms) + f"+({b:.9f})")
                    logits = [calc(s) for s in sums]
                    put("code", one)
                    for k, a in enumerate(logits[:8]):
                        with cond(a, 2, 0):
                            put("code", calc(f"$code+{1<<k}"))
                    # Codes 224..255 have the three high bits set. Clear the least confident bit.
                    with cond("$code", 2, len(m["out"])):
                        put("minbit", logits[5])
                        put("delta", calc(32))
                        for k in [6, 7]:
                            with cond(logits[k], 0, "$minbit"):
                                put("minbit", logits[k])
                                put("delta", calc(1 << k))
                        put("code", calc("$code-$delta"))
                    if v5:
                        with cond("$code", 4, "$previousCode"):
                            put("ended", one)
                        put("previousCode", "$code")

                    def append_word():
                        word = get(vocab, "$code")
                        put("answer", txt("$answer " + word))
                        put("produced", calc("$produced+1"))
                        with cond(logits[-1], 2, 0):
                            put("ended", one)
                        put("input", txt("_" + word))

                    if v5:
                        with cond("$ended", 4, 0):
                            append_word()
                    else:
                        append_word()
                put("j", calc("$j+1"))
                with cond(j, 1, n):
                    put("input", get(words, j))


if __name__ == "__main__":
    import sys

    for name in sys.argv[1:] or plans:
        build(name)
