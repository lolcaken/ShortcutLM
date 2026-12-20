"""Exact reply scoring plus independent native graph execution."""

from v4.data import *
from v4.build import load_model
from compiler.validate import run
from compiler.generate import bounds
import csv, sys, plistlib


def predict(m, q, trace=None):
    words = tokens(q) or ["~"]
    h = [0.0] * m["d"]
    d = len(h)
    rows = m["rows"]

    def update(row):
        for k in range(d):
            h[k] = h[k] * row[d + k] / 70 + (row[k] - 50) / 10

    prev = ""
    for w in words:
        update(rows.get(prev + " " + w, rows.get(w, rows[fallback(w)])))
        prev = w
    answer = []
    for j in range(8):
        z = [
            b + sum(max(0, x) * p for x, p in zip(h, r))
            for r, b in zip(m["head"], m["bias"])
        ]
        if trace is not None:
            trace.append(z)
        code = sum(1 << k for k in range(8) if z[k] > 0)
        if code >= 224:
            code -= 1 << min(range(5, 8), key=z.__getitem__)
        word = m["out"][code]
        answer.append(word)
        if z[-1] > 0 or "_" + word not in rows:
            break
        update(rows["_" + word])
    return " ".join(answer)


def suites():
    return {
        "matched": [(q, a) for c, q, a in tasks()[2]],
        "transfer": challenge(),
        "fast": probes(),
        "new": fresh(),
    }


def results():
    sets = suites()
    out = []
    models = {n: load_model(n) for n in plans}
    for label, pairs in sets.items():
        counts = collections.Counter()
        for q, a in pairs:
            r = [label, q, a]
            for n, m in models.items():
                answer = predict(m, q)
                counts[n] += int(a == answer)
                r.append(answer)
            out.append(r)
        print(label, len(pairs), dict(counts), flush=True)
    for q in [
        "hi",
        "yo",
        "whats up",
        "hru",
        "hello world",
        "idk",
        "why",
        "what",
        "apple",
        "cat",
        "crazy",
        "bro",
        "do you speak english",
        "what can you do",
        "joke",
        "what is my name",
        "what is your name",
        "what is the capital of france",
        "what is 2 plus 2",
        "i love you",
        "🦊",
        "unseenwords",
        "qzxvpl",
        "你好",
        "?!?!",
        "heyyyy",
        "helo",
        "sup",
        "thank you",
    ]:
        out.append(["exploratory", q, ""] + [predict(m, q) for m in models.values()])
    with open("benchmarks/v4.tsv", "w") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(["suite", "input", "target", *plans])
        w.writerows(out)


def audit(name):
    m = load_model(name)
    file = Path("shortcuts/generated", name + ".shortcut")
    actions = plistlib.loads(file.read_bytes())["WFWorkflowActions"]
    report = dict(
        static=len(actions), bounds=bounds(actions), cases=[], bytes=file.stat().st_size
    )
    for q in [
        "hello",
        "yo",
        "hru",
        "what is the capital of france",
        "how r u",
        "what color is grass",
        "what is your name",
        "thank you",
        "xyzzy",
        "🥲",
        "!!!",
        "你好",
        "im hungry",
        "give me a joke",
        "hey friend",
        "what is a cat",
        "hello " * 24,
    ]:
        z = []
        y = []
        response = predict(m, q, z)
        msg, _, cost, _ = run(
            name, ["Chat with AI", q, "Done"], logits=y, projection_size=9
        )
        assert msg[-1].removeprefix("AI • ").strip() == response and len(y) == len(z), (
            q,
            msg,
            response,
            len(y),
            len(z),
        )
        err = max(abs(a - b) for x, t in zip(z, y) for a, b in zip(x, t))
        assert err < 0.0005
        report["cases"].append(
            dict(prompt=q, answer=response, steps=cost, max_error=err)
        )
    assert "24" in run(name, ["Chat with AI", "a " * 25, "Done"])[0][0]
    Path("benchmarks", name + "-41.json").write_text(json.dumps(report, indent=2))
    print(name, report["static"], report["cases"][0], flush=True)


if __name__ == "__main__":
    results()
    for name in plans:
        audit(name)
