"""Exercise actual emitted property lists. No Apple framework is emulated."""

from v51.audit import run, structural
from v51 import predict as legacy
from v56.spec import *
from v56.weights import dest, CDN, names
from v56.guard import report
import sys


def play_tier(name, meta):
    tier = name.removesuffix("Direct")
    direct = name != tier
    key = "Family" + tier + "56"
    selector = "Direct" if direct else "Compact"
    static, limits = structural(key)
    m = legacy.rounded(load(name))
    raw = (dest / meta["file"]).read_text()
    assert hashlib.sha256(raw.encode()).hexdigest() == meta["sha256"]
    doc = json.loads(raw)
    assert doc["outputs"] == m["out"]
    for w, row in m["rows"].items():
        k = w.replace("_", "-", 1) if w[1:2] == "_" else w
        assert json.loads(doc["k" + k])["n"] == row
    saved = {}
    journal = "ShortcutLM-" + tier + "-56-stage.txt"
    events = []

    def invoke(args, storage=None, **kw):
        return run(key, args, storage=saved if storage is None else storage, **kw)

    def play(*args, **kw):
        return invoke([selector, *args], **kw)[0]

    def cdn(url):
        assert url == CDN + meta["file"]
        return raw.encode()

    reply = "AI • " + predict(m, "hello")
    assert play("Cancel") == [] and saved == {journal: "idle"}
    assert "SLM-201" in play("Download weights", fetch=lambda _: b"bad")[0]
    assert "SLM-201" in play("Manual", raw[:-1])[0]
    assert "SLM-201" in play("Manual", raw.replace('"format":56', '"format":1'))[0]
    assert "SLM-201" in play("Manual", raw.replace('"n\\":[', '"n\\":[null,', 1))[0]
    assert "SLM-201" in play("Manual", raw.replace('"width":', '"width":9'))[0]
    assert list(saved) == [journal]
    installed = invoke(
        [selector, "Download weights", "hello", "Done"], fetch=cdn, events=events
    )
    assert (
        installed[0][-1] == reply and sum(x == "ask" for x, y in events) == 1
    ), installed[0]
    cache = next(k for k in saved if k != journal and "backup" not in k)
    backup = cache + ".backup.txt"
    assert saved[backup] == saved[cache] == raw
    saved[cache] = "truncated"
    restored = play("hello", "Done")
    assert "SLM-201" in restored[0] and restored[-1] == reply and saved[cache] == raw
    saved[journal] = "install"
    assert "SLM-700" in play("hello", "Done")[0]
    assert saved[journal] == "idle"

    class Broken(dict):
        def __setitem__(self, k, v):
            super().__setitem__(k, "partial" if k == cache else v)

    broken = Broken()
    assert "SLM-204" in play("Manual", raw, storage=broken)[0]
    assert (
        broken[backup] == raw
        and play("hello", "Done", storage=dict(broken))[-1] == reply
    )
    assert "SLM-100" in play("", "Done")[0]
    assert "SLM-100" in play("a " * 40, "Done")[0]
    assert "PASS" in invoke(["Options", "Self-test", "Back"])[0][0]
    assert invoke(["Options", "Safe mode", selector, "hello", "Done"])[0][-1] == reply
    err = invoke(["Options", "Debug mode", selector, "!!!", "Copy JSON", "Done"])[0]
    assert json.loads(err[-1]) == report(tier, 100) and "!!!" not in err[-1]
    assert (
        invoke(["Options", "Repair", selector, "Manual", raw, "hello", "Done"])[0][-1]
        == reply
    )
    assert play("my hat is red", "Follow up", "what color is it", "Done")[
        -1
    ] == "AI • " + predict(m, "my hat is red next what color is it")
    history = ["hello", "Main menu", "Chat history"]
    transcript = play(*history, "Save transcript", "Done")[-1].removeprefix("saved ")
    assert reply in play(*history, "Read transcript", transcript, "Done")[-1]
    assert "SLM-500" in play(*history, "Read transcript", transcript + "x")[-1]
    assert "SLM-500" in play(*history, "Read transcript", "incomplete")[-1]
    assert "Session cleared" in play(*history, "Clear and reset", "Done")[-1]
    assert (
        play(
            "hello",
            "Main menu",
            "Settings",
            "Restore defaults",
            "Example prompts",
            "Hello",
            "Done",
        )[-1]
        == reply
    )
    sample = play(
        "hello",
        "Main menu",
        "Settings",
        "Sampling",
        "Top 2 • T 1",
        "Chat with AI",
        "hello",
        "Done",
        draw=1,
    )
    assert sample[-1] == "AI • " + predict(m, "hello", temperature=1, draw=1), sample
    other = next(n for n in widths if n != tier) + "56"
    assert invoke(["Options", "Switch model", other])[0] == ["launch " + other]
    # Mutate the action state only in these fault cases. No injection in parity runs.
    for keyname, bad, expected in [
        ("code", 0, 301),
        ("code", 2049, 301),
        ("cap", 999, 600),
        ("answer", " ", 400),
        ("vocab", [""] * 2048, 301),
    ]:

        def fault(k, v, env):
            if k != keyname:
                return v
            if k == "code" and bad == 0:
                return -10000
            return bad

        result = play("hello", inject=fault)
        assert f"SLM-{expected}" in result[0], (keyname, result)
    # Force the same legal code for the second step. The first step must not be EOS.
    forced = play(
        "hello",
        "Done",
        inject=lambda k, v, e: (
            e["previousCode"] if k == "code" and e.get("previousCode", 0) > 0 else v
        ),
    )
    assert "SLM-401" in forced[0], forced
    rows = []
    error = 0
    prompts = [
        "hello",
        "how are you",
        "why is the sky blue",
        "my hat is white next what color is it",
        "wildly running 1023",
        "🌲",
        "flurgulent?",
    ]
    for q in prompts:
        ref = []
        logs = []
        y = predict(m, q, trace=ref)
        result, _, steps, _ = invoke(
            [selector, q, "Done"], logits=logs, projection_size=12
        )
        assert result[-1] == "AI • " + y, (q, result, y)
        assert len(ref) == len(logs), (q, len(ref), len(logs))
        error = max(
            error, max(abs(x - y) for a, b in zip(ref, logs) for x, y in zip(a, b))
        )
        assert error < 1e-7, (q, error)
        again = invoke([selector, q, "Ask again", q, "Done"])[2]
        rows.append(
            dict(
                prompt=q,
                reply=y,
                steps=len(logs),
                cached=steps,
                additional=again - steps,
            )
        )
    print(
        name,
        "PASS",
        installed[2],
        rows[0]["cached"],
        rows[0]["additional"],
        error,
        flush=True,
    )
    return dict(
        static=static,
        limits=limits,
        install_hello=installed[2],
        logit_error_under=1e-7,
        work=rows,
    )


def baseline(name):
    info = json.loads(Path("v51/family.json").read_text())[name]
    cache = "ShortcutLM-" + name + "-51-" + info["sha256"][:8] + ".txt"
    raw = (dest / (name + ".weights.txt")).read_text()
    key = "Family" + name + "51"
    costs = []
    for q in [
        "hello",
        "how are you",
        "why is the sky blue",
        "my hat is white next what color is it",
    ]:
        messages, _, steps, _ = run(key, [q, "Done"], storage={cache: raw})
        again = run(key, [q, "Ask again", q, "Done"], storage={cache: raw})[2]
        costs.append(
            dict(prompt=q, reply=messages[-1], cached=steps, additional=again - steps)
        )
    return costs


if __name__ == "__main__":
    meta = json.loads(Path("v56/manifest.json").read_text())
    results = {n: play_tier(n, meta[n]) for n in sys.argv[1:] or names}
    if not sys.argv[1:]:
        results["baseline"] = {n: baseline(n) for n in widths}
        Path("benchmarks/56/native.json").write_text(
            json.dumps(results, indent=2) + "\n"
        )
