"""Bounded-expression V4 compiler. Weight lookup never interpolates user text into math."""

from compiler.generate import *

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
    assert len(out) == 224
    codes = [f"{k:02d}" for k in range(100)]
    params = {
        "k" + w: "v" + "".join(map(codes.__getitem__, row))
        for w, row in m["rows"].items()
    }
    prompt = ask(name + " • Ask a short question")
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
        emit("exit")
    lookup = emit(
        "detect.dictionary",
        WFInput=attach(txt(json.dumps(params, separators=(",", ":")))),
    )

    def row(s):
        return emit(
            "getvalueforkey",
            WFInput=attach(lookup),
            WFDictionaryKey=fmt("k" + s),
            WFGetDictionaryValueType="Value",
        )

    vocab = table(out)
    unknown = row("~")
    one = calc(1)
    zero = calc(0)
    n = put("count", total)
    put("input", txt("~"))
    with cond(total, 2, 0):
        put("input", get(words, one))
    with cond(total, 0, 1):
        put("count", one)
    put("last", txt("~"))
    put("answer", txt(" "))
    j = put("j", one)
    for k in range(d):
        put("x" + str(k), zero)
    with loop(calc(n + "+7")):
        put("found", zero)
        with cond(j, 1, n):
            with cond(j, 2, 1):
                pair = row("$last $input")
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
                show("$answer")
                emit("exit")
            put("active", unknown)
            first = emit(
                "text.match", text=attach("$input"), WFMatchTextPattern="^[a-z]"
            )
            number = emit("count", Input=attach(first), WFCountType="Items")
            with cond(number, 2, 0):
                put("active", row("~" + get(first, one)))
        put("last", "$input")
        vector = emit(
            "text.match", text=attach("$active"), WFMatchTextPattern="[0-9]{2}"
        )
        for k in range(d):
            put(
                "x" + str(k),
                calc(
                    f"($x{k})*({index(vector,d+k+1)})/70+(({index(vector,k+1)})-50)/10"
                ),
            )
        with cond(j, 3, n):
            relu = [calc(f"(abs($x{k})+($x{k}))/2") for k in range(d)]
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
            with cond("$code", 2, 224):
                put("minbit", logits[5])
                put("delta", calc(32))
                for k in [6, 7]:
                    with cond(logits[k], 0, "$minbit"):
                        put("minbit", logits[k])
                        put("delta", calc(1 << k))
                put("code", calc("$code-$delta"))
            word = get(vocab, "$code")
            put("answer", txt("$answer " + word))
            with cond(logits[-1], 2, 0):
                show("$answer")
                emit("exit")
            put("input", txt("_" + word))
        put("j", calc("$j+1"))
        with cond(j, 1, n):
            put("input", get(words, j))
    show("$answer")
    save(name)
    print(
        name,
        len(A),
        bounds(A),
        Path("shortcuts/generated", name + ".shortcut").stat().st_size,
        flush=True,
    )


if __name__ == "__main__":
    import sys

    for name in sys.argv[1:] or plans:
        build(name)
