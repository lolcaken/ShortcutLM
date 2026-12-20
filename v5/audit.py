from v4.evaluate import *
from v5.spec import encode


def reply(m, q, trace=None, limit=16):
    h = [0.0] * 48
    rows = m["rows"]

    def update(row):
        for i in range(48):
            h[i] = h[i] * row[i + 48] / 70 + (row[i] - 50) / 10

    for row in encode(q, rows):
        update(row)
    answer = []
    for j in range(limit):
        hidden = [max(0, x + h[i - 1] * m["mix"][i]) for i, x in enumerate(h)]
        z = [
            b + sum(x * w for x, w in zip(hidden, r))
            for b, r in zip(m["bias"], m["head"])
        ]
        if trace is not None:
            trace.append(z)
        k = sum(1 << i for i, v in enumerate(z[:8]) if v > 0)
        if k >= len(m["out"]):
            k -= 1 << min(range(5, 8), key=z.__getitem__)
        w = m["out"][k]
        if answer and answer[-1] == w:
            break
        answer.append(w)
        if z[-1] > 0 or "_" + w not in rows:
            break
        update(rows["_" + w])
    return " ".join(answer)


if __name__ == "__main__":
    name = "NanoV5"
    m = load_model(name)
    file = Path("shortcuts/generated/NanoV5.shortcut")
    actions = plistlib.loads(file.read_bytes())["WFWorkflowActions"]
    report = dict(
        static=len(actions), bytes=file.stat().st_size, bounds=bounds(actions), cases=[]
    )
    qs = [
        row["prompt"] for row in json.load(open("benchmarks/NanoV4-41.json"))["cases"]
    ]
    qs += [
        "i like shiny marbles",
        "sam helps ben who helps ben",
        "describe a dog",
        "my car is red next what color is it",
        "explain the sun",
        "the hat is not black it is blue what color is it",
        "what is a zorkle",
    ]
    for q in qs:
        z = []
        y = []
        a = reply(m, q, z)
        msg, _, steps, _ = run(
            name, ["Chat with AI", q, "Done"], logits=y, projection_size=9
        )
        assert msg == ["AI • " + a] and len(z) == len(y), (q, msg, a, len(z), len(y))
        err = max(abs(x - w) for v, u in zip(z, y) for x, w in zip(v, u))
        assert err < 0.0005, (q, err)
        print(q, a, steps)
        report["cases"].append(dict(prompt=q, answer=a, steps=steps, max_error=err))
    for n in (16, 32, 64, 128, 256):
        msg = run(
            name,
            [
                "Settings",
                "Reply length",
                str(n) + " words",
                "Diagnostics",
                "Chat with AI",
                "my car is red",
                "Follow up",
                "what color is it",
                "Done",
            ],
        )[0]
        assert "passed" in msg[0] and msg[-1] == "AI • " + reply(
            m, "my car is red next what color is it"
        )
    assert "24" in run(name, ["Chat with AI", "a " * 25, "Done"])[0][0]
    Path("benchmarks/NanoV5.json").write_text(json.dumps(report, indent=2))
