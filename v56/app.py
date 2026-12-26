"""Native controller for the shared 5.6 workflow. No inter-shortcut calls."""

from v56.state import *
from v56.weights import load, manifest
from v56.spec import pattern
from v51.build import infer, normalize_text_fields

KEY = "FamilyShortcutLM56"
MAIN, MODELS, PREFS, DIAG, CHAT, REPLY, HISTORY, STATUS, VERIFY, INPUT, GEN = range(11)


def go(screen):
    setn("screen", screen)


def label(n):
    return n.removesuffix("Direct") + (
        " · Direct" if n.endswith("Direct") else " · Compact"
    )


def new_chat():
    setn("fresh", 1)
    go(CHAT)


def main_menu(preview=3):
    options = [
        "New Chat",
        "Continue Chat",
        "Chat History",
        "Model Manager",
        "Settings",
        "Diagnostics & Recovery",
        "System Status",
        "About ShortcutLM",
        "Done",
    ]
    with menu(
        (
            f"ShortcutLM 5.6 p{preview}  /  $model\n$status · $storageMode · $mode"
            if preview == 3
            else "$model  /  5.6 P4\n$status  ·  $storageMode  ·  $mode"
        ),
        options,
    ) as c:
        c(options[0])
        new_chat()
        c(options[1])
        setn("fresh", 0)
        go(CHAT)
        for title, dst in zip(options[2:7], [HISTORY, MODELS, PREFS, DIAG, STATUS]):
            c(title)
            go(dst)
        c(options[7])
        show(
            (
                "ShortcutLM 5.6  /  Preview 4\n$model\n$spec\n\nTrained with Qwen and SmolLM2. Generation runs offline in Shortcuts. Small models can lose context or invent answers. Inspect Memory shows what was retained. Auto-save can sync via iCloud. Select Session only in Settings → Storage to avoid saving chats."
                if preview == 4
                else "ShortcutLM 5.6 • Research preview\n$model\n$spec\n\nModels generate text locally using learned weights. Replies can be wrong. The previous question provides context. Auto-save uses the Shortcuts folder, which may sync through iCloud. Choose Settings → Storage for session-only chat."
            )
        )
        c(options[8])
        emit("exit")


def select(idx):
    setn("tier", idx)
    setn("loaded", 0)
    sett("weights", " ")
    sett("vocab", " ")
    sett("snapshot", "No snapshot for this selection.")
    sett("status", "Not loaded")
    setn("dirty", 1)


def manager(meta, label=label, edition=None, guard=None):
    names = list(meta)
    sett("list", "Files found • verify before use")
    for i, n in enumerate(names, 1):
        with has(read(cache_name(n, meta[n]))):
            sett("list", "$list\n" + label(n))
    titles = [
        "Switch Model",
        "Install or Verify",
        *(["Custom Weights"] if edition else []),
        "Repair or Reinstall",
        "Model Information",
        "Back",
    ]
    with menu("$model\n$list", titles) as c:
        c(titles[0])
        with menu(
            (
                "Choose a model\nSpark uses the fewest channels. Orbit balances size and speed. Zenith is the widest."
                if len(names) == 3
                else "Compact • smaller and faster\nDirect • continued from 5.1\nBoth learned from SmolLM2."
            ),
            [label(n) for n in names] + ["Back"],
        ) as variant:
            for i, n in enumerate(names, 1):
                variant(label(n))
                select(i)
                go(MAIN)
            variant("Back")
            go(MODELS)
        c(titles[1])
        setn("repair", 0)
        go(VERIFY)
        if edition:
            c("Custom Weights")
            edition.custom(guard, meta)
            go(MODELS)
        c("Repair or Reinstall")
        with menu(
            "Reinstall $model? A replacement must match the signed checksum.",
            ["Reinstall", "Back"],
        ) as q:
            q("Reinstall")
            setn("repair", 1)
            go(VERIFY)
            q("Back")
            go(MODELS)
        c("Model Information")
        show(
            "$model\n$spec\n\nPreview 4 requires new weights. A verified backup uses a second copy."
            if len(names) == 3
            else "$model\n$spec\n\nPackage 56 • A verified backup uses a second copy. Files from 5.1 are incompatible."
        )
        go(MODELS)
        c("Back")
        go(MAIN)


def options(title, key, items):
    with menu(title, [*items, "Back"]) as c:
        for text, v in items.items():
            c(text)
            setn(key, v)
            setn("dirty", 1)
        c("Back")


def settings(g, tiers=None):
    titles = [
        "Generation",
        "Conversation",
        "Performance",
        "Storage",
        "Diagnostics",
        "Reset & Recovery",
        "Back",
    ]
    sett("settingsHeader", "$model · $limit tokens · $mode")
    with cond("$pauseSettings", 4, 1):
        sett("settingsHeader", "$settingsHeader\nSettings apply to this session only")
    with menu("$settingsHeader", titles) as c:
        c(titles[0])
        go(PREFS)
        with menu(
            "Generation", ["Reply Length", "Sampling", "Show Token Counts", "Back"]
        ) as opt:
            opt("Reply Length")
            options(
                "Maximum output tokens",
                "limit",
                {str(n): n for n in (16, 32, 64, 128, 256)},
            )
            opt("Sampling")
            options(
                "Sampling",
                "temp",
                {"Greedy": 0, "Top 2 · T 0.5": 5, "Top 2 · T 1": 10, "Top 2 · T 2": 20},
            )
            opt("Show Token Counts")
            options("Token counts", "details", {"Show": 1, "Hide": 0})
            opt("Back")
        c(titles[1])
        go(PREFS)
        with menu(
            "Conversation", ["Input Limit", "Context", "Reply Controls", "Back"]
        ) as opt:
            opt("Input Limit")
            options("Maximum input tokens", "cap", {str(i): i for i in (16, 24, 32)})
            opt("Context")
            options(
                "Conversation context",
                "context",
                {
                    "Hybrid memory" if tiers else "Previous question": 1,
                    "Current message only": 0,
                },
            )
            opt("Reply Controls")
            options(
                "After each answer", "stream", {"Continuous chat": 1, "Reply menu": 0}
            )
            opt("Back")
        c(titles[2])
        go(PREFS)
        if tiers:
            with menu("Performance • model width", list(tiers) + ["Back"]) as opt:
                for i, n in enumerate(tiers, 1):
                    opt(n)
                    select(i)
                opt("Back")
        else:
            with menu(
                "Compact uses fewer actions. Direct adapts a 5.1 checkpoint.",
                ["Compact", "Direct", "Back"],
            ) as opt:
                for k, n in enumerate(["Compact", "Direct"]):
                    opt(n)
                    put("previousTier", "$tier")
                    for i in range(6):
                        with cond("$previousTier", 4, i + 1):
                            select(1 + i // 2 * 2 + k)
                opt("Back")
        c(titles[3])
        go(PREFS)
        with menu(
            "Auto-save stores the current and previous chat in the Shortcuts folder. Files can sync. Session only leaves existing files untouched.",
            ["Auto-save", "Session only", "Back"],
        ) as opt:
            for title, k in [("Auto-save", 1), ("Session only", 0)]:
                opt(title)
                with cond("$autosave", 4, 1 - k):
                    setn("autosave", k)
                    setn("pauseHistory", 0)
                    setn("dirty", 1)
                    empty_chat()
                    setn("historyReady", 0)
                    show("Switched chat storage. Previous files are unchanged.")
            opt("Back")
        c(titles[4])
        go(PREFS)
        options(
            "Debug copies redacted errors to the local clipboard, replacing its contents.",
            "debug",
            {"Debug · copy errors": 1, "Normal": 0},
        )
        c(titles[5])
        go(PREFS)
        with menu(
            "Reset & Recovery",
            ["Restore Defaults", "Clear Chat History", "Safe Mode", "Back"],
        ) as opt:
            opt("Restore Defaults")
            with menu(
                "Replace both settings files with defaults? Saved chats are kept.",
                ["Reset Settings", "Back"],
            ) as yes:
                yes("Reset Settings")
                init_settings()
                select(1)
                setn("settingsBlocked", 0)
                setn("pauseSettings", 0)
                setn("safe", 0)
                empty_chat()
                setn("historyReady", 0)
                yes("Back")
            opt("Clear Chat History")
            with menu(
                "Clear current chat files and this session? Older backups and exports stay in Files.",
                ["Clear Both Copies", "Back"],
            ) as yes:
                yes("Clear Both Copies")
                empty_chat()
                setn("historyBlocked", 0)
                setn("historyReady", 1)
                setn("pauseHistory", 0)
                g.persist(False, clearing=True)
                yes("Back")
            opt("Safe Mode")
            setn("safe", 1)
            go(MAIN)
            opt("Back")
        c("Back")
        go(MAIN)


def diagnostics(g, edition=None):
    with menu(
        "Diagnostics & Recovery\nLast error • $lastError",
        [
            "Self-test",
            *(["Run Benchmark"] if edition else []),
            "Verify Model",
            "Repair Model",
            "Safe Mode",
            "Normal Mode",
            "Copy Report",
            "Back",
        ],
    ) as c:
        c("Self-test")
        g.check()
        go(DIAG)
        if edition:
            c("Run Benchmark")
            setn("fresh", 1)
            setn("bench", 1)
            go(CHAT)
        c("Verify Model")
        setn("repair", 0)
        go(VERIFY)
        c("Repair Model")
        go(MODELS)
        c("Safe Mode")
        setn("safe", 1)
        go(MAIN)
        c("Normal Mode")
        setn("safe", 0)
        go(MAIN)
        c("Copy Report")
        copy(
            txt(
                '{"version":"5.6","model":"$model","status":"$status","mode":"$mode","last_error":"$lastError","event":$log}'
            )
        )
        go(DIAG)
        c("Back")
        go(MAIN)


def history(g, edition=None):
    with menu(
        "Chat History · $turns turns\nUp to 12 turns per chat plus the previous chat.",
        [
            "Current Chat",
            *(["Inspect Memory"] if edition else []),
            "Previous Chat",
            "Continue Chat",
            "Export Transcript",
            "Back",
        ],
    ) as c:
        c("Current Chat")
        show("$history")
        go(HISTORY)
        if edition:
            c("Inspect Memory")
            edition.inspect_memory()
            go(HISTORY)
        c("Previous Chat")
        show("$older")
        go(HISTORY)
        c("Continue Chat")
        setn("fresh", 0)
        go(CHAT)
        c("Export Transcript")
        with cond("$safe", 4, 1):
            show("File export is off in Safe mode.")
        with cond("$safe", 4, 0):
            with cond("$turns", 4, 0):
                show("There is no current chat to export.")
            with cond("$turns", 2, 0):
                body = txt("ShortcutLM transcript 56\n$history")
                copyfile(txt(body + "\n---ShortcutLM56---\n" + digest(body)))
        go(HISTORY)
        c("Back")
        go(MAIN)


def controls():
    with menu(
        "$reply",
        ["Reply", "Regenerate", "Copy Response", "New Chat", "Main Menu", "Done"],
    ) as c:
        c("Reply")
        setn("fresh", 0)
        go(CHAT)
        c("Regenerate")
        setn("regen", 1)
        go(INPUT)
        c("Copy Response")
        copy("$answer")
        go(REPLY)
        c("New Chat")
        new_chat()
        c("Main Menu")
        go(MAIN)
        c("Done")
        setn("quit", 1)


def message(g, pattern=pattern, edition=None):
    with cond("$regen", 4, 0):
        put("question", "$draft")
        put("combined", "$question")
        put("prevHistory", "$history")
        put("prevTurns", "$turns")
        if not edition:
            with cond("$fresh", 4, 0):
                with cond("$context", 4, 1):
                    with cond("$turns", 2, 0):
                        sett("combined", "$prior next $question")
    setn("validMessage", 1)
    with cond(ismatch("$question", r"(?s)^(?!.*~(?:slm|seal)56~).{1,512}$"), 4, 0):
        setn("validMessage", 0)
    with cond(ismatch("$question", r"[A-Za-z0-9]|[^\x00-\x7f\s]"), 4, 0):
        setn("validMessage", 0)
    lower = emit(
        "text.changecase",
        text=attach("$combined"),
        WFCaseType="lowercase",
        **{"Show-text": True},
    )
    words = matches(lower, pattern)
    n = count(words)
    with cond(n, 2, "$cap"):
        setn("validMessage", 0)
    with cond(n, 4, 0):
        setn("validMessage", 0)
    with cond("$validMessage", 4, 0):
        g.fault(100, False)
        go(MAIN)
    with cond("$validMessage", 4, 1):
        put("tokens", words)
        go(GEN)


def finish(g, edition=None):
    with cond(count(matches("$answer", r"\S")), 4, 0):
        g.fault(400)
    with cond("$ended", 4, 0):
        g.fault(302, False)
    with cond("$regen", 4, 0):
        with cond("$turns", 3, 12):
            setn("fresh", 1)
            announce(
                "ShortcutLM",
                "Starting the next 12-turn chat. The last chat is in History.",
            )
        with cond("$fresh", 4, 1):
            with cond("$turns", 2, 0):
                put("older", "$history")
            setn("prevTurns", 0)
            sett("prevHistory", "—")
    put("turns", calc("$prevTurns+1"))
    if edition:
        edition.commit()
    else:
        put("prior", "$question")
    sett("history", "$prevHistory\nYou · $question\n$model · $answer\n")
    sett("reply", "$model\n$answer")
    with cond("$details", 4, 1):
        sett("reply", "$reply\n$count in · $produced out")
    with cond("$pauseHistory", 4, 1):
        sett("reply", "$reply\nSession only · history save paused")
    # No history operation may gate displaying an answer. Commit after the
    # user acknowledges the reply, including Done from the reply menu.
    with cond("$stream", 4, 0):
        setn("openControls", 1)
    setn("regen", 0)
    setn("fresh", 0)
    go(REPLY)
    with cond("$stream", 4, 1):
        draft = emit(
            "ask",
            WFAskActionPrompt=fmt("$reply\n\nReply or enter /menu for options"),
            WFInputType="Text",
        )
        with cond(ismatch(draft, r"(?i)^\s*(?:/menu)?\s*$"), 4, 0):
            put("draft", draft)
            go(INPUT)


def generate(edition=None):
    A.clear()
    meta = edition.manifest() if edition else manifest()
    names = list(meta)
    display = edition.title if edition else label
    g = Session(len(names))
    g.boot()
    setn("timeValid", 1)
    for key in [
        "started",
        "finished",
        "timedModel",
        "prevHistory",
        "question",
        "combined",
        "tokens",
        "vocab",
        "weights",
        "model",
        "mode",
        "spec",
    ]:
        sett(key, "—")
    for key in ["lastTokens", "prevTurns"]:
        setn(key, 0)
    sett("draft", " ")
    sett("answer", " ")
    sett("reply", " ")
    setn("regen", 0)
    if edition:
        setn("bench", 0)
    with loop(400):
        setn("openControls", 0)
        put("page", "$screen")
        go(MAIN)
        with cond("$page", 4, MAIN):
            for i, n in enumerate(names, 1):
                m = meta[n]
                with cond("$tier", 4, i):
                    sett("model", display(n))
                    sett(
                        "spec",
                        (
                            edition.spec(m)
                            if edition
                            else f"{m['parameters']:,} coefficients with training signal\n{m['width']} channels · 2,048 output tokens\n{m['bytes']/1e6:.2f} MB · package 56"
                        ),
                    )
            sett("mode", "Normal")
            with cond("$debug", 4, 1):
                sett("mode", "Debug")
            sett("storageMode", "Session only")
            with cond("$autosave", 4, 1):
                sett("storageMode", "Auto-save")
            with cond("$historyBlocked", 4, 1):
                sett("storageMode", "Save blocked")
            with cond("$pauseHistory", 4, 1):
                sett("storageMode", "Save paused")
            with cond("$safe", 4, 1):
                sett("mode", "Safe · greedy 16")
                sett("storageMode", "Saving off")
            main_menu(4 if edition else 3)
        with cond("$page", 4, MODELS):
            manager(meta, edition.pick if edition else display, edition, g)
        with cond("$page", 4, PREFS):
            settings(g, [edition.pick(n) for n in names] if edition else None)
        with cond("$page", 4, DIAG):
            diagnostics(g, edition)
        with cond("$page", 4, STATUS):
            monitor(g, meta)
        with cond("$page", 4, REPLY):
            setn("openControls", 1)
        for page in (CHAT, HISTORY):
            with cond("$page", 4, page):
                with cond("$historyReady", 4, 0):
                    with cond("$autosave", 4, 1):
                        g.restore(False)
                if page == HISTORY:
                    history(g, edition)
        setn("needs", 0)
        with cond("$page", 4, CHAT):
            with cond("$loaded", 4, 0):
                setn("needs", 1)
        with cond("$page", 4, VERIFY):
            setn("needs", 1)
        with cond("$needs", 4, 1):
            for i, n in enumerate(names, 1):
                with cond("$tier", 4, i):
                    g.name = n
                    g.setup(n, meta[n])
                    if edition:
                        edition.attach_gains(g, meta[n])
                    sett("model", display(n))
                    setn("loaded", i)
                    sett("status", "Verified")
            g.name = "ShortcutLM"
            setn("repair", 0)
            with cond("$page", 4, VERIFY):
                show("$model • installed and verified.")
        with cond("$page", 4, CHAT):

            def draft():
                put(
                    "draft",
                    emit(
                        "ask",
                        WFAskActionPrompt=fmt("$model · Send a message"),
                        WFInputType="Text",
                    ),
                )

            if edition:
                with cond("$bench", 4, 0):
                    draft()
                with cond("$bench", 4, 1):
                    sett("draft", "What is a computer?")
                    put("regularMode", "$safe")
                    setn("safe", 1)
            else:
                draft()
            setn("regen", 0)
            go(INPUT)
        # A newly accepted question goes straight to the kernel. Continuous
        # input arriving at the end of a previous iteration re-enters here.
        with cond("$page", 4, INPUT):
            go(INPUT)
        with cond("$screen", 4, INPUT):
            config = txt("P56" + SEP + SEP.join("$" + k for k in fields))
            with cond(shape(config, True, len(names)), 4, 0):
                g.fault(600)
            with cond("$safe", 4, 1):
                put("saveCap", "$cap")
                setn("cap", 16)
            message(g, edition.pattern if edition else pattern, edition)
            with cond("$safe", 4, 1):
                put("cap", "$saveCap")
        with cond("$screen", 4, GEN):
            for op in [0, 2]:
                with cond("$loaded", op, "$tier"):
                    g.fault(203)
            with cond("$safe", 4, 1):
                put("saveLimit", "$limit")
                put("saveTemp", "$temp")
            with cond("$safe", 4, 1):
                setn("temp", 0)
                setn("limit", 16)
            with cond("$safe", 4, 0):
                with cond("$autosave", 4, 1):
                    with cond("$historyBlocked", 4, 0):
                        with cond("$pauseHistory", 4, 0):
                            setn("saveTurn", 1)
                            g.mark("turn")
            announce("ShortcutLM", "Generating on this device…")
            setn("clockReady", 0)
            setn("timeValid", 1)
            start = emit("date", WFDateActionMode="Current Date")
            with has(start):
                put("started", start)
                setn("clockReady", 1)
            if edition:
                edition.begin(g)
            for i, n in enumerate(names, 1):
                with cond("$tier", 4, i):
                    if edition:
                        edition.infer(n, g)
                    else:
                        infer(
                            "$tokens",
                            count("$tokens"),
                            meta[n]["width"],
                            load(n),
                            family=True,
                            runtime=g,
                            compact_rows=not n.endswith("Direct"),
                        )
            finishTime = emit("date", WFDateActionMode="Current Date")
            put("hasStart", "$clockReady")
            setn("clockReady", 0)
            with has(finishTime):
                with cond("$hasStart", 4, 1):
                    put("finished", finishTime)
                    put("lastTokens", "$produced")
                    put("timedModel", "$model")
                    put("clockReady", "$timeValid")
            with cond("$safe", 4, 1):
                put("limit", "$saveLimit")
                put("temp", "$saveTemp")
            if edition:
                with cond("$bench", 4, 0):
                    finish(g, edition)
                with cond("$bench", 4, 1):
                    put("safe", "$regularMode")
                    show(
                        "Benchmark · $model\nWhat is a computer?\n$answer\n\n$produced tokens · greedy · no chat saved. Choose Refresh Status to see timing where available."
                    )
                    setn("bench", 0)
                    go(STATUS)
            else:
                finish(g)
        with cond("$openControls", 4, 1):
            controls()
        with cond("$saveTurn", 4, 1):
            g.persist(False)
            setn("saveTurn", 0)
        with cond("$quit", 4, 1):
            emit("exit")
        with cond("$dirty", 4, 1):
            sett("mode", "Normal")
            with cond("$debug", 4, 1):
                sett("mode", "Debug")
            with cond("$safe", 4, 1):
                sett("mode", "Safe · greedy 16")
            for i, n in enumerate(names, 1):
                with cond("$tier", 4, i):
                    sett("model", display(n))
            with cond("$settingsBlocked", 4, 0):
                with cond("$pauseSettings", 4, 0):
                    g.persist(True)
            with cond("$settingsBlocked", 4, 1):
                show("Session change only. Reset settings to repair storage.")
            setn("dirty", 0)
    show("Session limit reached. Reopen ShortcutLM to continue.")
    normalize_text_fields()
    print("ShortcutLM", len(A), bounds(A), flush=True)
    save(edition.KEY, edition.ICON) if edition else save(KEY)


if __name__ == "__main__":
    generate()
