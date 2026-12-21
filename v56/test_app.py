"""Execute the serialized shared app. Network, Files, clocks, battery and UI are fixtures."""

import plistlib, collections
from v56.app import *
from v56.state import CHAT
from compiler.validate import run, CANCEL
from v51.audit import structural
from v51.predict import rounded
from v56.spec import predict, tokenize, norm
from v56.weights import dest

root = Path("shortcuts/generated")


def audit():
    size, limits = structural(KEY)
    stacks = []
    sources = {}
    branches = set()

    def walk(x):
        if isinstance(x, dict):
            if "OutputUUID" in x:
                scope = sources[x["OutputUUID"]]
                assert tuple(stacks[: len(scope)]) == scope, (x, scope, stacks)
            for v in x.values():
                walk(v)
        if isinstance(x, list):
            for v in x:
                walk(v)

    for a in plistlib.loads((root / (KEY + ".shortcut")).read_bytes())[
        "WFWorkflowActions"
    ]:
        k = a["WFWorkflowActionIdentifier"].split("actions.")[-1]
        p = a["WFWorkflowActionParameters"]
        assert k not in ("runworkflow", "openurl", "url")
        if k == "downloadurl":
            assert p["WFURL"].startswith(CDN) and p["WFHTTPMethod"] == "GET"
        walk(p)
        if "WFControlFlowMode" in p:
            mode = p["WFControlFlowMode"]
            if mode == 1:
                stacks.pop()
            if mode == 2:
                stacks.pop()
            else:
                stacks.append(p["UUID"])
            if mode == 0 and k == "choosefrommenu":
                branches.update((p["UUID"], opt) for opt in p["WFMenuItems"])
        sources[p["UUID"]] = tuple(stacks)
    assert not stacks
    return size, limits, branches


def matrix():
    static, limits, branches = audit()
    raw = {n: (dest / m["file"]).read_text() for n, m in meta.items()}
    hits = set()
    suite = collections.Counter()
    results = {}

    def play(s, *steps, **kw):
        events = []

        def fetch(url):
            return (dest / url.split("/")[-1]).read_bytes()

        suite["sessions"] += 1
        if CANCEL in steps:
            suite["cancellations"] += 1

        def call(uid, title):
            hits.add((uid, title))

        out = run(
            KEY,
            steps,
            storage=s,
            events=events,
            fetch=kw.pop("fetch", fetch),
            selected=call,
            **kw
        )
        return out[0], events, out[2]

    def settings(s, *steps):
        return play(s, "Settings", *steps, "Back", "Done")

    for idx, n in enumerate(names, 1):
        print("testing", n, flush=True)
        m = rounded(load(n))
        v = label(n)
        s = {}
        switch = ["Model Manager", "Switch Model", v]
        play(s, *switch, "Done")
        assert CONFIG in s and s[CONFIG] == s[CONFIG + ".bak"]
        cache = cache_name(n, meta[n])
        for args in [
            ["New Chat", "Cancel"],
            ["New Chat", "Manual", CANCEL],
            ["New Chat", CANCEL],
            ["Model Manager", "Switch Model", CANCEL],
        ]:
            play(s, *args)
            assert cache not in s and CHAT not in s
        for bad in [
            raw[n][:-4],
            raw[n].replace('"format":56', '"format":2'),
            raw[n].replace('"width":', '"width":0'),
            raw[n].replace('n\\":[', 'n\\":[null,', 1),
            raw[names[idx % 6]],
        ]:
            assert (
                "SLM-201" in play(s, "New Chat", "Manual", bad)[0][0] and cache not in s
            )
        result, events, cold = play(
            s, "New Chat", "Download weights", "hello", "/menu", "Done"
        )
        assert s[cache] == s[cache + ".backup.txt"] == raw[n] and CHAT in s
        assert predict(m, "hello") in str(events)
        play(
            s,
            "Model Manager",
            "Repair or Reinstall",
            "Reinstall",
            "Manual",
            raw[n],
            "Done",
        )
        play(s, "Model Manager", "Install or Verify", "Done")
        s[cache] = "damaged"
        assert (
            "SLM-201" in play(s, "Diagnostics & Recovery", "Verify Model", "Done")[0][0]
            and s[cache] == raw[n]
        )
        s["ShortcutLM-56-stage.txt"] = "install|None"
        assert "SLM-700" in play(s, "Done")[0][0]
        assert (
            "PASS"
            in play(s, "Diagnostics & Recovery", "Self-test", "Back", "Done")[0][0]
        )
        for q in ["", "!!", "x " * 34, "bad~slm56~word", "z" * 513]:
            assert "SLM-100" in play(s, "New Chat", q, "Done")[0][0]
        for key, bad, code in [
            ("cap", -1, 600),
            ("answer", " ", 400),
            ("vocab", [""] * 2048, 301),
        ]:

            def damage(k, val, env):
                if k == key:
                    return bad
                return val

            # Change at the point the token is selected, after initialization.
            if key == "cap":
                assert "SLM-600" in play(s, "New Chat", "hello", inject=damage)[0][0]
            else:
                assert (
                    "SLM-" + str(code)
                    in play(s, "New Chat", "hello", inject=damage)[0][0]
                )
        for code in [2049, -4096]:
            assert (
                "SLM-301"
                in play(
                    s,
                    "New Chat",
                    "hello",
                    inject=lambda k, val, e: code if k == "code" else val,
                )[0][0]
            )
        saved = s[CHAT]
        play(s, "New Chat", CANCEL)
        assert s[CHAT] == saved
        error = 0
        cases = [
            "hello",
            "why is the sky blue",
            "how are you",
            "🌲",
            "wildly running 1023",
            "my hat is red",
        ]
        for q in cases:
            logs = []
            ref = []
            y = predict(m, q, trace=ref)
            res, ev, steps = play(
                s,
                "New Chat",
                q,
                "/menu",
                "Copy Response",
                "Done",
                logits=logs,
                projection_size=12,
            )
            assert res[-1] == y, (res, y)
            assert len(logs) == len(ref) > 0
            error = max(
                error, max(abs(x - y) for a, b in zip(logs, ref) for x, y in zip(a, b))
            )
            if q == "hello":
                cached = steps
        assert error < 1e-7
        question = "what color is it"
        orig = s[CHAT]
        cont = play(
            s,
            "Continue Chat",
            question,
            "/menu",
            "Regenerate",
            "/menu",
            "Copy Response",
            "Done",
        )[0]
        assert cont[-1] == predict(m, "my hat is red next " + question)
        assert s[CHAT].count("You · " + question) == 1
        play(s, "New Chat", "hello", CANCEL)
        assert orig != s[CHAT] and "hello" in s[CHAT]
        settings(s, "Conversation", "Context", "Current message only")
        warm = []
        for q in cases[:3]:
            a = play(s, "New Chat", q, "/menu", "Done")[2]
            b = play(s, "New Chat", q, q, "/menu", "Done")[2]
            warm.append(b - a)
        base = s[CONFIG]
        s[CONFIG] = "incompatible"
        assert "Recovered" in play(s, "Done")[0][0]
        s[CONFIG] = base
        s[CHAT] = "bad history"
        assert (
            "Recovered" in play(s, "Chat History", "Current Chat", "Back", "Done")[0][0]
        )
        s[CHAT + ".bak"] = "bad too"
        assert "SLM-500" in play(s, "New Chat", "hello", "/menu", "Done")[0][0]
        assert s[CHAT] == "bad history"
        settings(s, "Reset & Recovery", "Clear Chat History", "Clear Both Copies")
        assert s[CHAT] == s[CHAT + ".bak"] and "You ·" not in s[CHAT]
        for battery, times, expect in [
            (83, ["12000", "14000", "now"], "1 tokens/s"),
            (None, [None, None, "later"], "N/A"),
            (120, ["bad", "clock", "now"], "N/A"),
            (0, ["12000", "12000", "now"], "N/A"),
            (32, ["2300", "1200", "now"], "N/A"),
        ]:
            res, ev, _ = play(
                s,
                "New Chat",
                "hello",
                "/menu",
                "Main Menu",
                "System Status",
                "Refresh Status",
                "System Status",
                "Back",
                "Done",
                native={"battery": battery, "dates": iter(times)},
            )
            assert expect in res[-1] and "CPU, RAM and free space • N/A" in res[-1], res
            assert ("Battery N/A" in res[-1]) == (battery in (120, None))
            assert sum(e[0] == "menu" and "Updated " in e[1] for e in ev) == 1
        results[n] = dict(
            install=cold, cached_copy=cached, additional=warm, max_error=error
        )
        # Exercise a real in-session tier change, without reusing prior weights.
        other = names[idx % 6]
        changed = play(
            s,
            "New Chat",
            "hello",
            "/menu",
            "Main Menu",
            "Model Manager",
            "Switch Model",
            label(other),
            "New Chat",
            "Download weights",
            "why is the sky blue",
            "/menu",
            "Copy Response",
            "Done",
        )[0]
        assert changed[-1] == predict(rounded(load(other)), "why is the sky blue")
        play(s, *switch, "Done")
        before = s[CHAT]
        settings(s, "Storage", "Session only")
        play(s, "New Chat", "hello", "/menu", "Done")
        assert s[CHAT] == before
        settings(s, "Storage", "Auto-save")
        play(s, "New Chat", "hello", "/menu", "Done")
        before = s[CHAT]
        play(
            s,
            "Diagnostics & Recovery",
            "Safe Mode",
            "New Chat",
            "why is the sky blue",
            "/menu",
            "Done",
        )
        assert s[CHAT] == before
        settings(s, "Conversation", "Reply Controls", "Reply menu")
        play(s, "New Chat", "hello", "Reply", "hello", "Done")
        settings(s, "Conversation", "Reply Controls", "Continuous chat")
        # Force the legal second step back onto the first code.
        forced = play(
            s,
            "New Chat",
            "hello",
            "/menu",
            "Done",
            inject=lambda k, v, e: (
                e["previousCode"] if k == "code" and e.get("previousCode", 0) > 0 else v
            ),
        )
        assert "SLM-401" in forced[0][0]
        assert (
            "SLM-700"
            in play({**s, "ShortcutLM-56-stage.txt": "monitor|None"}, "Done")[0][0]
        )

        class Partial(dict):
            def __setitem__(self, key, value):
                super().__setitem__(key, "partial" if key == cache else value)

        torn = Partial()
        assert "SLM-204" in play(torn, *switch, "New Chat", "Download weights")[0][-1]
        recovered = dict(torn)
        play(recovered, "New Chat", "hello", "/menu", "Done")
        assert recovered[cache] == raw[n]
    exercise_options(play, settings, s, raw)
    missing = branches - hits
    print("menu coverage", len(hits), len(branches), sorted(missing)[:8])
    assert not missing
    results.update(actions=static, bounds=limits, branches=len(branches), **suite)
    return results


def exercise_options(play, settings, s, raw):
    play(s, "About ShortcutLM", "Done")
    play(s, "Model Manager", "Switch Model", "Back", "Back", "Done")
    play(
        s,
        "Model Manager",
        "Model Information",
        "Repair or Reinstall",
        "Back",
        "Back",
        "Done",
    )
    for t in ["Current Chat", "Previous Chat", "Export Transcript"]:
        play(s, "Chat History", t, "Back", "Done")
    play(s, "Chat History", "Continue Chat", CANCEL)
    play(
        s,
        "New Chat",
        "hello",
        "/menu",
        "New Chat",
        "hello",
        "/menu",
        "Reply",
        "hi",
        "/menu",
        "Done",
    )
    play(s, "Diagnostics & Recovery", "Repair Model", "Back", "Done")
    play(
        s,
        "Diagnostics & Recovery",
        "Safe Mode",
        "Diagnostics & Recovery",
        "Normal Mode",
        "Done",
    )
    play(s, "Diagnostics & Recovery", "Copy Report", "Back", "Done")
    for section, items in [
        (
            "Generation",
            {
                "Reply Length": ["16", "32", "64", "128", "256"],
                "Sampling": ["Greedy", "Top 2 · T 0.5", "Top 2 · T 1", "Top 2 · T 2"],
                "Show Token Counts": ["Show", "Hide"],
            },
        ),
        (
            "Conversation",
            {
                "Input Limit": ["16", "24", "32"],
                "Context": ["Previous question", "Current message only"],
                "Reply Controls": ["Reply menu", "Continuous chat"],
            },
        ),
    ]:
        for key, values in items.items():
            for choice in [*values, "Back"]:
                settings(s, section, key, choice)
        settings(s, section, "Back")
    for section, values in [
        ("Performance", ["Compact", "Direct"]),
        ("Storage", ["Session only", "Auto-save"]),
        ("Diagnostics", ["Debug · copy errors", "Normal"]),
    ]:
        for value in [*values, "Back"]:
            settings(s, section, value)
    settings(s, "Diagnostics", "Debug · copy errors")
    res = play(s, "New Chat", "!!!", "Done")[0]
    assert json.loads(res[-2])["code"] == "SLM-100" and "!!!" not in res[-2]
    settings(s, "Diagnostics", "Normal")
    for t in ["Restore Defaults", "Clear Chat History"]:
        settings(s, "Reset & Recovery", t, "Back")
    settings(s, "Reset & Recovery", "Back")
    play(s, "Settings", "Reset & Recovery", "Safe Mode", "Done")
    s[CONFIG] = s[CONFIG + ".bak"] = "invalid"
    assert "SLM-600" in play(s, "Done")[0][0]
    settings(s, "Reset & Recovery", "Restore Defaults", "Reset Settings")
    assert s[CONFIG] == s[CONFIG + ".bak"] != "invalid"

    class Torn(dict):
        def __setitem__(self, k, v):
            super().__setitem__(k, "partial" if k == CHAT else v)

    crash = Torn()
    res = play(crash, "New Chat", "Download weights", "hello")[0]
    assert "SLM-204" in res[-1]
    assert (
        "Recovered"
        in play(dict(crash), "Chat History", "Current Chat", "Back", "Done")[0][0]
    )


if __name__ == "__main__":
    meta = json.loads(Path("v56/manifest.json").read_text())
    metrics = matrix()
    Path("benchmarks/56/app.json").write_text(json.dumps(metrics, indent=2) + "\n")
