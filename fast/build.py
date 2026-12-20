"""Generate compact one-prompt recurrent workflows using native scalar actions."""

from compiler.generate import *
from fast.eval import load, sizes, predict
from compiler.validate import run
from pathlib import Path
import torch as t
from fast.train import Fast


def index(row, i):
    return emit(
        "getitemfromlist",
        WFInput=attach(row),
        WFItemSpecifier="Item At Index",
        WFItemIndex=i,
    )


def generate_fast(name):
    A.clear()
    m = load(name)
    d = m["d"]
    v = m["v"]
    out = m["out"]
    # One keyed row read per word. The gate sigmoid and identity padding
    # have already been evaluated by the exporter.
    params = {}
    for i, w in enumerate(v + ["_" + s for s in out]):
        params[w] = "|".join(f"{a:.9f}" for a in m["offset"][i] + m["gate"][i])
    prompt = ask(name + " • Ask a short question")
    lower = emit(
        "text.changecase",
        text=attach(prompt),
        WFCaseType="lowercase",
        **{"Show-text": True},
    )
    words = emit("text.match", text=attach(lower), WFMatchTextPattern="[a-z0-9]+")
    n = emit("count", Input=attach(words), WFCountType="Items")
    with cond(n, 0, 1):
        show("Enter a question")
        emit("exit")
    with cond(n, 2, 24):
        show("Use 24 words or fewer")
        emit("exit")
    weights = emit(
        "detect.dictionary",
        WFInput=attach(txt(json.dumps(params, separators=(",", ":")))),
    )
    vocabulary = table(out)
    one = calc(1)
    put("answer", txt(" "))
    put("j", one)
    first = get(words, one)
    put("key", first)
    zero = calc(0)
    put("known", zero)
    limit = calc(n + "+4")
    # Consume one token at a time. No attention, loop over past tokens or logits list.
    with loop(limit):
        row = emit(
            "getvalueforkey",
            WFInput=attach(weights),
            WFDictionaryKey=fmt("$key"),
            WFGetDictionaryValueType="Value",
        )
        with group(
            "conditional",
            WFInput=dict(Type="Variable", Variable=attach(row)),
            WFCondition=100,
        ):
            vector = emit(
                "text.split",
                text=attach(row),
                WFTextSeparator="Custom",
                WFTextCustomSeparator="|",
            )
            with cond("$known", 2, 0):
                for k in range(d):
                    put(
                        f"x{k}",
                        calc(f"($x{k})*({index(vector,k+d+1)})+({index(vector,k+1)})"),
                    )
            with cond("$known", 4, 0):
                for k in range(d):
                    put(f"x{k}", index(vector, k + 1))
                put("known", one)
        with cond("$j", 3, n):
            with cond("$known", 4, 0):
                show("No recognized words")
                emit("exit")
            relu = [calc(f"(abs($x{k})+($x{k}))/2") for k in range(d)]
            # Reuse binary decisions for direct one-based token indexing.
            projections = []
            for w, b in zip(m["head"], m["bias"]):
                terms = [f"({a})*({c:.9f})" for a, c in zip(relu, w)]
                projections.append(reduce_terms(terms) + f"+({b:.9f})")
            logits = [calc(s) for s in projections]
            put("code", one)
            for k, a in enumerate(logits[:8]):
                with cond(a, 2, 0):
                    put("code", calc(f"$code+{1<<k}"))
            with cond("$code", 2, len(out)):
                with cond("$j", 4, n):
                    show("Unrecognized output code")
                    emit("exit")
                show("$answer")
                emit("exit")
            word = get(vocabulary, "$code")
            put("answer", txt("$answer " + word))
            with cond(logits[-1], 2, 0):
                show("$answer")
                emit("exit")
            put("key", txt("_" + word))
        put("j", calc("$j+1"))
        with cond("$j", 1, n):
            put("key", get(words, "$j"))
    show("$answer")  # Token limit reached before the predicted stop flag.
    save(name)
    return bounds(A)


def verify(name):
    m = load(name)
    metrics = {"bounds": generate_fast(name), "cases": []}
    model = Fast(len(m["v"]) + len(m["out"]), m["d"])
    model.load_state_dict(
        t.load(Path("models", name, "weights.pth"), weights_only=True)
    )
    model.double()
    for q in [
        "hello",
        "what is the capital of france",
        "how are you",
        "what color is grass",
        "is 4 greater than 3",
        "thank you",
        "hello xyz",
        "what is your name",
        "Zzz hello there",
    ]:
        log = []
        trace = []
        messages, _, steps, static = run(name, [q], logits=log, projection_size=9)
        answer = predict(m, q, trace)
        assert len(log) == len(trace) and messages[-1].strip() == (
            answer or "Unrecognized output code"
        ), (messages, answer)
        ids = [m["v"].index(w) if w in m["v"] else 0 for w in q.lower().split()]
        err = 0
        for j, (a, b) in enumerate(zip(trace, log)):
            with t.no_grad():
                z = model(t.tensor([ids]))[0]
            err = max(
                err,
                float((z - t.tensor(b)).abs().max()),
                max(abs(x - y) for x, y in zip(a, b)),
            )
            if j < len(answer.split()):
                ids.append(len(m["v"]) + m["out"].index(answer.split()[j]))
        assert err < 0.002, err
        metrics["cases"].append(dict(q=q, answer=answer, steps=steps, error=err))
    for q in ["!!!", "hi " * 25, "zzzzzz"]:
        assert run(name, [q])[0][0] in [
            "No recognized words",
            "Use 24 words or fewer",
            "Enter a question",
        ]
    metrics.update(
        static=static,
        bytes=Path("shortcuts/generated", name + ".shortcut").stat().st_size,
    )
    print(name, metrics, flush=True)
    Path("benchmarks", name + ".json").write_text(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    for name in sizes:
        verify(name)
