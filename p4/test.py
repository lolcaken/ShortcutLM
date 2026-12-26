"""Serialized-action simulator only. Network, clock, clipboard, menus and disk use fixtures."""

from p4.inference import *
from p4.native import ICON
from p4.adapters import export, path
from p4.reserve import held
from v56.state import cache_name, backup
from compiler.validate import run, CANCEL
import v56.test_app as check
import plistlib, random

CONFIG = "ShortcutLM-564-settings.txt"
CHAT = "ShortcutLM-564-chats.txt"
stage = "ShortcutLM-564-stage.txt"
M, D, H, C, S = (
    "Model Manager",
    "Diagnostics & Recovery",
    "Chat History",
    "Custom Weights",
    "Settings",
)


def matrix():
    meta = manifest()
    check.KEY = KEY
    check.CDN = CDN
    size, limits, branches = check.audit()
    root = plistlib.loads(Path("shortcuts/generated", KEY + ".shortcut").read_bytes())
    assert root["WFWorkflowIcon"] == ICON
    assert not any(old in str(root) for old in NAMES)
    sums = dict(actions=size, bounds=limits, sessions=0, models={}, simulator=True)
    hit = set()
    raw = {n: (dest / m["file"]).read_text() for n, m in meta.items()}

    def play(s, *args, **kw):
        events = []
        sums["sessions"] += 1
        out = run(
            KEY,
            args,
            storage=s,
            events=events,
            selected=lambda uid, k: hit.add((uid, k)),
            **kw
        )
        return out[0], events, out[2]

    def settings(s, *args):
        return play(s, S, *args, "Back", "Done")

    def install(url):
        assert url.startswith(CDN)
        return (dest / url.split("/")[-1]).read_bytes()

    for i, (n, m) in enumerate(meta.items()):
        print("Checking", n, flush=True)
        s = {}
        switch = [M, "Switch Model", pick(n)]
        play(s, *switch, "Done")
        assert s[CONFIG] == s[backup(CONFIG)]
        f = cache_name(n, m)
        for args in [["Cancel"], ["Manual", CANCEL], [CANCEL]]:
            play(s, "New Chat", *args)
            assert f not in s
        for bad in ("<html>", raw[n][:-1], raw[FAMILY[(i + 1) % 3]]):
            assert "SLM-201" in str(play(s, "New Chat", "Manual", bad)) and f not in s
        ref = init(n)
        assert init(OLD[n]) == init(IDS[n]) == ref
        _, events, cold = play(
            s, "New Chat", "Download weights", "hello", "/menu", "Done", fetch=install
        )
        assert raw[n] == s[f] == s[f + ".backup.txt"] and Chat(ref).turn(
            "hello"
        ) in str(events)
        _, _, warm = play(s, "New Chat", "hello", "/menu", "Done")
        play(s, M, "Install or Verify", "Done")
        play(s, M, "Repair or Reinstall", "Reinstall", "Manual", raw[n], "Done")
        s[f] = "torn"
        play(s, D, "Verify Model", "Done")
        assert s[f] == raw[n]
        old = s[CHAT]
        play(s, "New Chat", "test", CANCEL)
        assert s[CHAT] == old
        for msg in ("", "!!!", "word " * 40):
            assert "SLM-100" in str(play(s, "New Chat", msg, "Done"))
            assert s[CHAT] == old
        chat = Chat(ref)
        scores = []
        checkwords = []
        memo = []
        lags = []

        def observe(a, p, e, t):
            if a == "conditional" and p.get("WFCondition") == 2:
                b = p.get("WFNumberValue")
                if isinstance(b, dict) and b["Value"].get("VariableName") == "runner":
                    scores.append(e[p["WFInput"]["Variable"]["Value"]["OutputUUID"]])
            if (
                a == "setvariable"
                and p["WFVariableName"] == "produced"
                and e.get("produced") == 0
            ):
                lags.append(t)

        def capture(k, v, e):
            if k == "newWords":
                checkwords.append(v)
            if k == "prior" and "|" in v:
                memo.append(v.split("|")[:10])
            return v

        peak = 0
        count = 0
        turns = 0
        for dialog in held():
            chat = Chat(ref)
            qs = [q for g, q, k in dialog]
            expected = []
            tr = []
            state = []
            scores.clear()
            memo.clear()
            checkwords.clear()
            lags.clear()
            for q in qs:
                expected.append(chat.turn(q, trace=tr))
                state.append([x or "-" for x in chat.mem])
            res, ev, steps = play(
                s, "New Chat", *qs, "/menu", "Done", observe=observe, inject=capture
            )
            actual = [v.split("\n")[1] for k, v in ev if k == "ask" and "\n" in v]
            assert actual == expected, (
                n,
                len(qs),
                res,
                [(q, a, b) for q, a, b in zip(qs, actual, expected) if a != b],
            )
            assert checkwords == [tokens(q) for q in qs] and memo[-len(qs) :] == state
            exp = [v for z in tr for v in z.values()]
            peak = max(peak, max(abs(x - y) for x, y in zip(exp, scores, strict=True)))
            assert peak < 1e-6, peak
            count += len(exp)
            turns += len(qs)
        settings(s, "Generation", "Sampling", "Top 2 · T 1")
        for seed in range(4):

            def draws():
                r = random.Random(seed)
                return lambda: r.randint(1, 1000000)

            q = "hello"
            a = Chat(ref).turn(q, temp=10, draw=draws())
            res, events, _ = play(s, "New Chat", q, "/menu", "Done", draw=draws())
            assert "\n" + a + "\n" in "\n".join(v for k, v in events if k == "ask"), (
                a,
                events,
            )
        settings(s, "Generation", "Sampling", "Greedy")
        t = path(m)
        gains = [110 + j for j in range(m["width"])]
        good = export(m, gains)
        play(s, M, C, "From Files", good, "Back", "Done")
        assert s[t] == good
        for bad in (
            "",
            good + "0",
            good.replace("110", "0+0"),
            export(
                meta[FAMILY[(i + 1) % 3]], [128] * meta[FAMILY[(i + 1) % 3]]["width"]
            ),
        ):
            assert "SLM-206" in str(play(s, M, C, "From Files", bad)) and s[t] == good
        assert "SLM-206" in str(play(s, M, C, "From jsDelivr", "https://example.org"))
        url = "https://cdn.jsdelivr.net/gh/owner/project@rev/gains.slma.txt"
        play(
            s,
            M,
            C,
            "From jsDelivr",
            url,
            "Back",
            "Done",
            fetch=lambda u: good if u == url else "",
        )
        seen = {}

        def collect(k, v, e):
            if k.startswith("gain"):
                seen[k] = v
            return v

        ans = play(s, "New Chat", "hello", "/menu", "Done", inject=collect)
        assert list(seen.values()) == gains and Chat(ref).turn(
            "hello", gains=gains
        ) in str(ans)
        play(s, M, C, "Restore Base", "Restore", "Back", "Done")
        assert s[t] == export(m, [128] * m["width"])
        before = s[CHAT]
        r = play(
            s,
            D,
            "Run Benchmark",
            "Refresh Status",
            "Done",
            native={"dates": iter(["100", "600", "700"]), "battery": 81},
        )
        assert s[CHAT] == before and "500 ms" in str(r) and "81%" in str(r)
        sums["models"][n] = dict(
            cold=cold,
            offline=warm,
            turns=turns,
            logits=count,
            max_error=peak,
            thirty_turn_actions=steps,
            first_token_actions=lags[0],
        )
    play(s, M, C, "Back", C, "Restore Base", "Back", "Back", "Done")
    play(
        s,
        H,
        "Inspect Memory",
        "Current Chat",
        "Previous Chat",
        "Export Transcript",
        "Continue Chat",
        CANCEL,
    )
    play(
        s,
        "Continue Chat",
        "hello",
        "/menu",
        "Regenerate",
        "/menu",
        "Copy Response",
        "Main Menu",
        "Done",
    )
    play(
        s,
        "New Chat",
        "hello",
        "/menu",
        "New Chat",
        "hi",
        "/menu",
        "Reply",
        "hello",
        "/menu",
        "Done",
    )
    play(
        s,
        "System Status",
        "Back",
        "About ShortcutLM",
        D,
        "Self-test",
        "Copy Report",
        "Repair Model",
        "Back",
        "Done",
    )
    play(s, D, "Safe Mode", D, "Normal Mode", D, "Back", "Done")
    play(
        s,
        M,
        "Switch Model",
        "Back",
        "Model Information",
        "Repair or Reinstall",
        "Back",
        "Back",
        "Done",
    )
    for sec, items in [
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
                "Context": ["Hybrid memory", "Current message only"],
                "Reply Controls": ["Reply menu", "Continuous chat"],
            },
        ),
    ]:
        for k, opts in items.items():
            for t in opts + ["Back"]:
                settings(s, sec, k, t)
        settings(s, sec, "Back")
    for k, opts in [
        ("Performance", list(map(pick, FAMILY))),
        ("Storage", ["Session only", "Auto-save"]),
        ("Diagnostics", ["Debug · copy errors", "Normal"]),
    ]:
        for t in opts + ["Back"]:
            settings(s, k, t)
    for t in ["Restore Defaults", "Clear Chat History"]:
        settings(s, "Reset & Recovery", t, "Back")
    settings(s, "Reset & Recovery", "Back")
    play(s, S, "Reset & Recovery", "Safe Mode", "Done")
    s[CONFIG] = s[backup(CONFIG)] = "bad"
    assert "SLM-600" in str(play(s, "Done"))
    settings(s, "Reset & Recovery", "Restore Defaults", "Reset Settings")
    s[CHAT] = "broken"
    assert "Recovered" in str(play(s, H, "Current Chat", "Back", "Done"))
    settings(s, "Reset & Recovery", "Clear Chat History", "Clear Both Copies")
    s[stage] = "download|None"
    assert "SLM-700" in str(play(s, "Done"))
    assert hit == branches, branches - hit
    sums["menu_options"] = len(hit)
    print(sums)
    (B / "native.json").write_text(json.dumps(sums, indent=2) + "\n")


if __name__ == "__main__":
    matrix()
