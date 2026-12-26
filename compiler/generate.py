"""Direct native workflow emitter. @N denotes an action output, $name a mutable variable."""

import re, json, uuid, plistlib
from pathlib import Path
from contextlib import contextmanager

A = []


def uid():
    return str(uuid.UUID(int=len(A) + 1)).upper()


def ref(s):
    return (
        dict(
            Type="ActionOutput",
            OutputUUID=A[int(s[1:])]["WFWorkflowActionParameters"]["UUID"],
        )
        if s.startswith("@")
        else dict(Type="Variable", VariableName=s[1:])
    )


def attach(s):
    return dict(WFSerializationType="WFTextTokenAttachment", Value=ref(s))


def fmt(s):
    out = ""
    att = {}
    for part in re.split(r"([@$]\w+)", s):
        if re.fullmatch(r"[@$]\w+", part):
            att["{%d, 1}" % len(out)] = ref(part)
            out += "\ufffc"
        else:
            out += part
    return (
        dict(
            WFSerializationType="WFTextTokenString",
            Value=dict(string=out, attachmentsByRange=att),
        )
        if att
        else s
    )


def emit(action, **p):
    p["UUID"] = uid()
    A.append(
        dict(
            WFWorkflowActionIdentifier="is.workflow.actions." + action,
            WFWorkflowActionParameters=p,
        )
    )
    return "@" + str(len(A) - 1)


def calc(s):
    return emit("calculateexpression", Input=fmt(str(s)))


def txt(s):
    return emit("gettext", WFTextActionText=fmt(s))


def show(s):
    emit("showresult", Text=fmt(s))


def put(n, x, append=False):
    emit(
        "appendvariable" if append else "setvariable",
        WFVariableName=n,
        WFInput=attach(x),
    )
    return "$" + n


def ask(s, num=None):
    if num is None:
        return emit("ask", WFAskActionPrompt=s, WFInputType="Text")
    return emit(
        "ask",
        WFAskActionPrompt=s,
        WFInputType="Number",
        WFAskActionDefaultAnswerNumber=num,
    )


def get(a, i):
    return emit(
        "getitemfromlist",
        WFInput=attach(a),
        WFItemSpecifier="Item At Index",
        WFItemIndex=attach(i),
    )


def table(v):
    return emit(
        "text.split",
        text=attach(txt("|".join(map(str, v)))),
        WFTextSeparator="Custom",
        WFTextCustomSeparator="|",
    )


@contextmanager
def group(kind, **p):
    g = str(uuid.uuid5(uuid.NAMESPACE_URL, uid())).upper()
    emit(kind, GroupingIdentifier=g, WFControlFlowMode=0, **p)
    yield
    emit(kind, GroupingIdentifier=g, WFControlFlowMode=2)


def loop(n):
    return group("repeat.count", WFRepeatCount=attach(n) if isinstance(n, str) else n)


def cond(a, c, b):
    return group(
        "conditional",
        WFInput=dict(Type="Variable", Variable=attach(a)),
        WFCondition=c,
        WFNumberValue=b if isinstance(b, int) else attach(b),
    )


def reduce_terms(terms, width=8):
    """Bound both substituted text length and attachment count per expression."""
    while len(terms) > width:
        terms = [
            calc("+".join(terms[i : i + width])) for i in range(0, len(terms), width)
        ]
        width = 8
    return "+".join(terms)


def norm(x):
    squares = reduce_terms([f"({a})*({a})" for a in x], 4)
    r = calc(f"1/sqrt(0.00001+({squares})/{len(x)})")
    return [calc(f"({a})*({r})") for a in x]


def linear(w, x):
    # Emit all partial sums before final reductions so logits are contiguous.
    rows = [
        reduce_terms([f"({a})*({b:.10f})" for a, b in zip(x, row, strict=True)])
        for row in w
    ]
    return [calc(row) for row in rows]


def block(x, w, h, p, index, end):
    d = len(x)
    s = d // h
    qkv = linear(w["qkv"], norm(x))
    values = []
    cached = []
    for head in range(h):
        tag = f"b{index}h{head}x"
        r = range(head * s, (head + 1) * s)
        k = [put(tag + "k" + str(i), qkv[d + i], True) for i in r]
        v = [put(tag + "v" + str(i), qkv[2 * d + i], True) for i in r]
        cached.append((tag, r, k, v))
    return cached, qkv


def attend(x, w, h, p, cached, qkv):
    d = len(x)
    s = d // h
    values = []
    for tag, r, k, v in cached:
        zero = calc(0)
        sums = [put(tag + "a" + str(i), zero) for i in r]
        put("den", zero)
        put("j", zero)
        with loop(p):
            j = put("j", calc("$j+1"))
            score = calc(
                "("
                + reduce_terms([f"({qkv[i]})*({get(a,j)})" for i, a in zip(r, k)], 4)
                + f")/sqrt({s})"
            )
            e = calc(f"2.718281828459045^({score})")
            put("den", calc(f"$den+{e}"))
            for a, b in zip(sums, v):
                put(a[1:], calc(f"({a})+({e})*({get(b,j)})"))
        values.extend(calc(f"({a})/$den") for a in sums)

    def residual(x, y):
        return [calc(f"({a})+({b})") for a, b in zip(x, y)]

    x = residual(x, linear(w["o"], values))
    u = [calc(f"(({a})+abs({a}))/2") for a in linear(w["up"], norm(x))]
    return residual(x, linear(w["down"], u))


def bounds(actions):
    limits = []
    for action in actions:
        if action["WFWorkflowActionIdentifier"].endswith(".calculateexpression"):
            x = action["WFWorkflowActionParameters"]["Input"]
            template = x if isinstance(x, str) else x["Value"]["string"]
            refs = template.count(chr(65532))
            assert refs <= 8 and len(template) <= 192, (refs, len(template))
            limits.append((refs, len(template), len(template) + 31 * refs))
    return [max(xs) for xs in zip(*limits)]


def save(name, icon=None):
    bounds(A)
    root = dict(
        WFWorkflowActions=A,
        WFWorkflowIcon=icon
        or dict(WFWorkflowIconStartColor=463140863, WFWorkflowIconGlyphNumber=59771),
        WFWorkflowTypes=[],
        WFWorkflowInputContentItemClasses=[],
        WFWorkflowMinimumClientVersion=900,
    )
    if name == "MicroAuto51" or name.startswith("Family"):
        # Declare the file action schema so signing avoids legacy picker migrations.
        root["WFWorkflowClientVersion"] = "3218.0.4.100"
    Path("shortcuts/generated/" + name + ".shortcut").write_bytes(
        plistlib.dumps(root, fmt=plistlib.FMT_BINARY)
    )


def generate(name, diag=False):
    A.clear()
    if name.endswith("2"):
        import gzip

        m = json.loads(
            gzip.decompress((Path("models") / name / "native.json.gz").read_bytes())
        )
    else:
        m = json.loads(Path("models/" + name + "/model.json").read_text())
    v, w, l = m["v"], m["w"], m["l"]
    vocab = table(v)
    lookup = emit(
        "detect.dictionary",
        WFInput=attach(txt(json.dumps({a: i + 1 for i, a in enumerate(v)}))),
    )

    def columns(key):
        return [table([f"{a:.10f}" for a in row]) for row in zip(*w[key + ".weight"])]

    emb, pos = columns("e"), columns("p")
    prompt = (
        txt("hello")
        if diag
        else ask(
            f"ShortcutLM {name} | {len(v)} tokens | context {l}. Enter a question or paste prior text."
        )
    )
    limit = calc(1) if diag else ask("Maximum new tokens", 5)
    temp = calc(0) if diag else ask("Temperature (0 greedy, 1 sample)", 0)
    with cond(calc(f"abs({limit}-floor({limit}))"), 2, 0):
        show("Use a whole token count")
        emit("exit")
    for a, c, b in [(limit, 0, 1), (limit, 2, l), (temp, 0, 0), (temp, 2, 5)]:
        with cond(a, c, b):
            show("Invalid settings")
            emit("exit")
    if not diag:
        memory = ask(
            "Memory 0 fresh, 1 save, 2 load and save, 3 load only. Use local text files.",
            0,
        )
        assist = ask("Show separate arithmetic for N plus M? 0 off, 1 on", 0)
        put("context", prompt)
        with cond(memory, 2, 1):
            previous = emit(
                "detect.text", WFInput=attach(emit("file.select", SelectMultiple=False))
            )
            put("context", txt(previous + " " + prompt))
        prompt = "$context"
    lower = emit(
        "text.changecase",
        text=attach(prompt),
        WFCaseType="lowercase",
        **{"Show-text": True},
    )
    words = emit("text.match", text=attach(lower), WFMatchTextPattern="[a-z0-9]+")
    n = emit("count", Input=attach(words), WFCountType="Items")
    with cond(n, 0, 1):
        show("Enter English words or digits")
        emit("exit")
    end = calc(f"{n}+2")
    with cond(end, 2, l):
        show(f"Use at most {l-2} words")
        emit("exit")
    if not diag:
        with cond(assist, 4, 1):
            match = emit(
                "text.match",
                text=attach(lower),
                WFMatchTextPattern="^[0-9]{1,6} plus [0-9]{1,6}$",
            )
            with group(
                "conditional",
                WFInput=dict(Type="Variable", Variable=attach(match)),
                WFCondition=100,
            ):
                result = calc(get(words, calc(1)) + "+" + get(words, calc(3)))
                show("Symbolic sum only = " + result)
    started = emit("date", WFDateActionMode="Current Date")

    def finish():
        if not diag:
            stopped = emit("date", WFDateActionMode="Current Date")
            show(
                "Neural output | $answer"
                + chr(10)
                + "Positions $p | "
                + started
                + " to "
                + stopped
            )
            with cond(memory, 2, 0):
                with cond(memory, 0, 3):
                    emit(
                        "documentpicker.save",
                        WFInput=attach(txt("$context $answer")),
                        WFAskWhereToSave=True,
                        WFSaveFileOverwrite=False,
                    )
        else:
            show("$answer")

    total = put("total", calc(f"{end}+{limit}-1"))
    with cond(total, 2, l):
        put("total", calc(l))
    put("answer", txt(" "))
    put("p", calc(0))
    put("id", calc(2))
    with loop(total):
        p = put("p", calc("$p+1"))
        with cond(p, 2, 1):
            with cond(p, 0, end):
                word = get(words, calc("$p-1"))
                token = emit(
                    "getvalueforkey",
                    WFInput=attach(lookup),
                    WFDictionaryKey=fmt(word),
                    WFGetDictionaryValueType="Value",
                )
                put("id", calc(5))
                with group(
                    "conditional",
                    WFInput=dict(Type="Variable", Variable=attach(token)),
                    WFCondition=100,
                ):
                    put("id", token)
        with cond(p, 4, end):
            put("id", calc(3))
        x = [calc(f'{get(a,"$id")}+({get(b,p)})') for a, b in zip(emb, pos)]
        for j in range(m["b"]):
            weights = {
                k: w[f"blocks.{j}.{k}.weight"] for k in ("qkv", "up", "down", "o")
            }
            cached, qkv = block(x, weights, m["h"], p, j, end)
            if j < m["b"] - 1:
                x = attend(x, weights, m["h"], p, cached, qkv)
        with cond(p, 3, end):
            x = attend(x, weights, m["h"], p, cached, qkv)
            allowed = m.get("allowed", [3] + list(range(5, len(v))))
            if "allowed" in m:
                logits = dict(
                    zip(allowed, linear([w["out.weight"][i] for i in allowed], norm(x)))
                )
            else:
                logits = linear(w["out.weight"], norm(x))
            put("best", logits[3])
            put("id", calc(4))
            for i in allowed[1:]:
                with cond(logits[i], 2, "$best"):
                    put("best", logits[i])
                    put("id", calc(i + 1))
            with cond(temp, 2, 0):
                prob = [
                    calc(f"2.718281828459045^((({logits[i]})-($best))/({temp}))")
                    for i in allowed
                ]
                z = calc(reduce_terms(prob))
                rand = emit(
                    "number.random",
                    WFRandomNumberMinimum=0,
                    WFRandomNumberMaximum=999999,
                )
                put("threshold", calc(f"{z}*({rand}+0.5)/1000000"))
                for i, a in zip(allowed, prob):
                    with cond("$threshold", 2, 0):
                        put("id", calc(i + 1))
                    put("threshold", calc(f"$threshold-({a})"))
            if diag:
                show("hello | ID $id | logit $best")
            with cond("$id", 4, 4):
                finish()
                emit("exit")
            word = get(vocab, "$id")
            put("answer", txt("$answer " + word))
    finish()
    save("Diagnostic" if diag else name)


if __name__ == "__main__":
    for name in ("nano", "micro", "experimental"):
        generate(name)
    generate("nano", True)
