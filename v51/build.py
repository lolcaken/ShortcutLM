"""Compile standalone and package-driven native workflows, stdlib only."""

from v51.rows import *
from v51.package import dest, package, compact
from v51.spec import widths, pattern, load
from v4.build import has
import sys


def stop(text):
    show(text)
    emit("exit")


def copyfile(x):
    emit(
        "documentpicker.save",
        WFInput=attach(x),
        WFAskWhereToSave=True,
        WFSaveFileOverwrite=False,
    )


def metadata(name):
    return json.loads(Path("models", name + "51", "manifest.json").read_text())


def validate_file(file, models):
    sha = digest(file)
    put("width", number(0))
    for name in models:
        meta = metadata(name)
        valid = count(matches(sha, "(?i)^" + meta["sha256"] + "$"))
        with cond(valid, 4, 1):
            put("width", number(meta["width"]))
            put("model", txt(name))
    with cond("$width", 4, 0):
        stop(
            "File checksum failed. Select the original 5.1 model JSON for this engine. Download it again if needed."
        )


def manager(models):
    info = "\n".join(
        f"{key} • {metadata(key)['parameters']:,} parameters • {metadata(key)['bytes']/1e6:.1f} MB"
        for key in models
    )
    shared = len(models) > 1
    choices = (
        ["Open installed model"]
        + (["Load compatible update"] if shared else [])
        + [
            "Install a copy",
            "Validate model",
            "Storage and removal",
            "Available models",
            "Diagnostics",
            "Done",
        ]
    )
    with menu("ShortcutLM 5.1 • Local packages", choices) as choose:
        choose("Open installed model")
        put("source", file_input())
        validate_file("$source", models)
        if shared:
            choose("Load compatible update")
            show(
                "Select the new JSON file, then paste its published SHA-256 from the official project. Only use trusted weights."
            )
            put("source", file_input())
            sha = digest("$source")
            expected = ask("Paste the published SHA-256")
            ok = emit(
                "text.match",
                text=attach(expected),
                WFMatchTextPattern=fmt("(?i)^" + sha + "$"),
            )
            guard(count(ok), 1, "Published checksum")
            put("width", number(0))
            header = parse(emit("detect.text", WFInput=attach("$source")))
            for model in models:
                with cond(value(header, "width"), 4, widths[model]):
                    put("width", number(widths[model]))
                    put("model", txt(model))
            with cond("$width", 4, 0):
                stop("Unsupported channel count.")
        choose("Install a copy")
        item = file_input()
        validate_file(item, models)
        copyfile(item)
        stop("Open the saved copy from On My iPhone next time.")
        choose("Validate model")
        item = file_input()
        validate_file(item, models)
        stop("$model • SHA-256 matched the signed list.")
        choose("Storage and removal")
        stop(
            info
            + "\n\nManage downloads in Files → On My iPhone. Remove a package there to uninstall it. Each session loads one file."
        )
        choose("Available models")
        stop(
            info
            + "\n\nGet the model JSON from the ShortcutLM 5.1 release. Save it in On My iPhone for offline use."
        )
        choose("Diagnostics")
        check()
        emit("exit")
        choose("Done")
        emit("exit")


def home(family=False, runtime=None):
    with menu(
        ("ShortcutLM 5.6" if runtime else "ShortcutLM 5.1")
        + " • $model\nOffline • $limit output tokens",
        [
            "Chat with AI",
            "Example prompts",
            "Chat history",
            "Settings",
            "Diagnostics",
            "About this model",
            "Done",
        ],
    ) as choose:
        choose("Chat with AI")
        if family:
            put("again", number(1))
        else:
            put("question", ask("Chat with AI • Ask a short question"))
            put("send", number(1))
        choose("Example prompts")
        samples = [
            "Hello",
            "Why is the sky blue",
            "Explain a rainbow",
            "How do birds fly",
            "My hat is red",
        ]
        with menu("Run the model", ["Back"] + samples) as option:
            option("Back")
            for q in samples:
                option(q)
                put("question", txt(q))
                put("send", number(1))
        choose("Chat history")
        with menu(
            "This session • $turns replies",
            ["View", "Save transcript", "Read transcript", "Clear and reset", "Back"],
        ) as option:
            option("View")
            with cond("$turns", 4, 0):
                show("No messages yet.")
            with cond("$turns", 2, 0):
                show("$history")
            option("Save transcript")
            if runtime:
                runtime.history(option)
            else:
                copyfile(txt("ShortcutLM transcript 51\n$history"))
                option("Read transcript")
                file = emit("detect.text", WFInput=attach(file_input()))
                ok = count(matches(file, "^ShortcutLM transcript 51"))
                with cond(ok, 4, 1):
                    show(file)
                with cond(ok, 4, 0):
                    show("Unrecognized transcript. Session unchanged.")
            option("Clear and reset")
            put("history", txt(" "))
            put("prior", txt(" "))
            put("turns", number(0))
            show("Session cleared. Files saved separately stay in Files.")
            option("Back")
        choose("Settings")
        with menu(
            "Session settings",
            [
                "Reply length",
                "Sampling",
                "Input limit",
                "Reply counts",
                "Restore defaults",
                "Back",
            ],
        ) as option:
            for title, var, labels in [
                (
                    "Reply length",
                    "limit",
                    {str(n) + " tokens": n for n in (16, 32, 64, 128, 256)},
                ),
                (
                    "Sampling",
                    "temp",
                    {
                        "Greedy": 0,
                        "Top 2 • T 0.5": 5,
                        "Top 2 • T 1": 10,
                        "Top 2 • T 2": 20,
                    },
                ),
                (
                    "Input limit",
                    "cap",
                    {"16 tokens": 16, "24 tokens": 24, "32 tokens": 32},
                ),
                ("Reply counts", "details", {"Show counts": 1, "Hide counts": 0}),
            ]:
                option(title)
                with menu(title, list(labels) + ["Back"]) as setting:
                    for label, n in labels.items():
                        setting(label)
                        put(var, number(n))
                    setting("Back")
            option("Restore defaults")
            defaults()
            option("Back")
        choose("Diagnostics")
        if runtime:
            runtime.support()
        else:
            check()
        choose("About this model")
        show(
            (
                "$model 5.6 • $params parameters with gradient signal"
                if runtime
                else "$model 5.1 • $params learned parameters"
            )
            + "\n2,048 output tokens • input limit $cap\nFollow up uses your last question. Replies can be inaccurate. History stays in this run unless you save it."
        )
        choose("Done")
        emit("exit")


def defaults():
    for var, n in [("limit", 16), ("temp", 0), ("cap", 24), ("details", 0)]:
        put(var, number(n))


def finish51(family=False):
    if family:
        with cond(count(matches("$answer", r"\S")), 4, 0):
            show(
                "No reply text was generated. "
                "Input tokens [$count], decoder steps [$steps], output tokens [$produced]."
            )
            emit("exit")
    else:
        put("answer", emit("text.trimwhitespace", WFInput=attach("$answer")))
        for mark in [".", "?"]:
            put(
                "answer",
                emit(
                    "text.replace",
                    WFInput=attach("$answer"),
                    WFReplaceTextFind=" " + mark,
                    WFReplaceTextReplace=mark,
                    WFReplaceTextRegularExpression=False,
                    WFReplaceTextCaseSensitive=True,
                ),
            )
    put("turns", calc("$turns+1"))
    put("history", txt("$history\nYou • $question\nAI • $answer\n"))
    put("reply", txt("AI • $answer"))
    with cond("$details", 4, 1):
        put("reply", txt("$reply\n\nInput tokens • $count\nOutput tokens • $produced"))
    with menu("$reply", ["Ask again", "Follow up", "Main menu", "Done"]) as choose:
        choose("Ask again")
        put("again", number(1))
        choose("Follow up")
        put("prior", txt("$question"))
        put("again", number(2))
        choose("Main menu")
        choose("Done")
        emit("exit")


def generate(name, embedded=False, auto=False, family=False):
    A.clear()
    models = list(widths) if name == "Engine" else [name]
    from v51.family import setup, notify

    if family:
        setup(name)
    elif embedded:
        put("model", txt(name))
        put("width", number(widths[name]))
        put("params", number(metadata(name)["parameters"]))
    else:
        if auto:
            assert name == "Micro" and not embedded
            from v51.automatic import bootstrap

            bootstrap(metadata(name))
        else:
            manager(models)
        put("weights", parse(emit("detect.text", WFInput=attach("$source"))))
        guard(value("$weights", "format"), 2, "File version")
        put("params", value("$weights", "params"))
    defaults()
    put("history", txt(" "))
    for key in ["turns", "again", "loaded"]:
        put(key, number(0))
    if family:
        put("again", number(1))
    if auto:
        guard(value("$weights", "width"), 64, "Micro width")
        guard(
            value("$weights", "params"),
            metadata(name)["parameters"],
            "Micro parameters",
        )
        put("again", number(1))
    with loop(100):
        put("send", number(0))
        with cond("$again", 4, 0):
            home(family)
        with cond("$again", 2, 0):
            put(
                "question",
                ask(
                    "Chat with " + name + " • Enter a message"
                    if family
                    else (
                        "Chat with Micro • Enter a message" if auto else "Next question"
                    )
                ),
            )
            put("send", "$again")
            put("again", number(0))
        with cond("$send", 2, 0):
            put("combined", txt("$question"))
            with cond("$send", 4, 2):
                put("combined", txt("$prior next $question"))
            lower = emit(
                "text.changecase",
                text=attach("$combined"),
                WFCaseType="lowercase",
                **{"Show-text": True},
            )
            words = matches(lower, pattern)
            n = count(words)
            with cond(n, 2, "$cap"):
                show(
                    "Too long. Use up to $cap input tokens, including any follow-up context."
                )
            with cond(n, 4, 0):
                show("Enter a word or number to start.")
            with cond(n, 2, 0):
                with cond(n, 1, "$cap"):
                    with cond("$loaded", 4, 0):
                        if embedded:
                            put("weights", parse(txt(compact(package(name)))))
                        put("vocab", value("$weights", "outputs"))
                        guard(count("$vocab"), 2048, "Vocabulary")
                        put("loaded", number(1))
                    if family:
                        notify(name, "Generating a reply on this device…")
                    if family:
                        infer(words, n, widths[name], load(name), family=True)
                    else:
                        for model in models:
                            with cond("$width", 4, widths[model]):
                                infer(
                                    words,
                                    n,
                                    widths[model],
                                    load(model) if name != "Engine" else None,
                                )
                    finish51(family)
    show("Session complete.")
    if family:
        normalize_text_fields()
    save("Family" + name + "51" if family else "MicroAuto51" if auto else name + "51")
    print(name, len(A), bounds(A), flush=True)


def normalize_text_fields():
    # Text parameters are token strings. Avoid single attachment coercion in Ask UI.
    for action in A:
        params = action["WFWorkflowActionParameters"]
        if action["WFWorkflowActionIdentifier"].endswith(
            (".text.changecase", ".text.match")
        ):
            field = params["text"]
            if field.get("WFSerializationType") == "WFTextTokenAttachment":
                params["text"] = {
                    "WFSerializationType": "WFTextTokenString",
                    "Value": {
                        "string": "\ufffc",
                        "attachmentsByRange": {"{0, 1}": field["Value"]},
                    },
                }


def project(d, m, family=False):
    # Explicit numeric substitutions. The universal path takes all projections
    # from the selected model. Dedicated builds fold them into expressions.
    hidden = []
    for k in range(d):
        weight = (
            f"({m['mix'][k]:.6f})" if m else "(" + index("$mix", k + 1) + "/1000000)"
        )
        x = f"($x{k}+($x{(k-1)%d})*{weight})"
        if family:
            x = f"(($x{k}-50)+($x{(k-1)%d}-50)*{weight})"
        hidden.append(calc(f"(abs({x})+{x})/20"))
    sums = []
    for j in range(12):
        if m:
            terms = [f"({x})*({w:.6f})" for x, w in zip(hidden, m["head"][j])]
            sums.append(reduce_terms(terms) + f"+({m['bias'][j]:.6f})")
        else:
            terms = [f'({x})*({index("$h"+str(j),k+1)})' for k, x in enumerate(hidden)]
            sums.append(
                "("
                + reduce_terms(terms, 4)
                + "+("
                + index("$bias", j + 1)
                + "))/1000000"
            )
    return [calc(s) for s in sums]


def sample(z):
    put("code", number(1))
    for k, x in enumerate(z[:11]):
        with cond(x, 2, 0):
            put("code", calc(f"$code+{1<<k}"))
    # Independent Bernoulli logits. Second-best word differs at weakest bit.
    with cond("$temp", 2, 0):
        put("weak", number(1000000))
        for k, x in enumerate(z[:11]):
            mag = calc("abs(" + x + ")")
            with cond(mag, 0, "$weak"):
                put("weak", mag)
                put("flip", number(1 << k))
                with cond(x, 2, 0):
                    put("flip", number(-(1 << k)))
        # At this resolution no draw >= 1 can pass beyond 20 natural log units.
        with cond("$weak", 0, 10 * 4):
            chance = calc("1000000/(1+2.718281828459^($weak*10/$temp))")
            draw = emit(
                "number.random", WFRandomNumberMinimum=1, WFRandomNumberMaximum=1000000
            )
            with cond(draw, 1, chance):
                put("code", calc("$code+$flip"))


def infer(words, n, d, m, family=False, runtime=None, compact_rows=False):
    one = number(1)
    zero = number(0)
    if not m:
        for k in ["bias", "mix"] + ["h" + str(i) for i in range(12)]:
            put(k, value("$weights", k))
            guard(count("$" + k), 12 if k == "bias" else d, "Output layer")

    def attempt(key):
        r = value("$weights", "k" + key)
        with has(r):
            put("active", r)
            put("found", one)

    put("count", n)
    put("input", get(words, one))
    put("answer", txt(" "))
    for key in ["ended", "previousCode", "produced"]:
        put(key, zero)
    if family:
        put("steps", zero)
    j = put("j", one)
    with loop(calc("$count+$limit-1")):
        with cond("$ended", 4, 0):
            if family:
                put("steps", j)
            put("found", zero)
            if compact_rows:
                attempt("$input")
            else:
                with cond(j, 1, n):
                    with cond(j, 2, 1):
                        attempt("$last-$input")
                with cond("$found", 4, 0):
                    attempt("$input")
            with cond(j, 1, n):
                if not compact_rows:
                    put("last", get(matches("$input", "^."), one))
                with cond("$found", 4, 0):
                    if compact_rows:
                        put("last", get(matches("$input", "^."), one))
                    attempt("~$last")
                with cond("$found", 4, 0):
                    attempt("~")
                with cond("$found", 4, 0):
                    (
                        runtime.fault(203)
                        if runtime
                        else stop("Missing fallback embedding. Check the model file.")
                    )
            with cond("$found", 4, 0):
                put("ended", one)
            with cond("$ended", 4, 0):
                row = value(parse("$active"), "n")
                v = runtime.vector(row, d) if runtime else vector(row, d)
                with cond(j, 4, 1):
                    for k in range(d):
                        put(f"x{k}", index(v, k + 1) if family else update(v, k, d))
                with cond(j, 2, 1):
                    for k in range(d):
                        b = index(v, k + 1)
                        g = index(v, d + k + 1)
                        put(
                            f"x{k}",
                            calc(
                                f"(($x{k})-50)*({g})/70+({b})"
                                if family
                                else f"($x{k})*({g}-100)/70+({b}-150)"
                            ),
                        )
                with cond(j, 3, n):
                    z = project(d, m, family)
                    sample(z)
                    if runtime:
                        runtime.validate_token()
                    with cond("$code", 4, "$previousCode"):
                        put("ended", one)
                        if runtime:
                            runtime.fault(401, stop=False)
                    put("previousCode", "$code")
                    with cond("$ended", 4, 0):
                        w = get("$vocab", "$code")
                        if family:
                            token = txt(w)
                            with cond(count(matches(token, r"\S")), 4, 0):
                                (
                                    runtime.fault(301)
                                    if runtime
                                    else stop(
                                        "The output vocabulary returned empty text for token index [$code]."
                                    )
                                )
                            with cond("$produced", 4, 0):
                                put("answer", token)
                            with cond("$produced", 2, 0):
                                punctuation = count(matches(token, r"^[.?]$"))
                                with cond(punctuation, 4, 1):
                                    put("answer", txt("$answer" + token))
                                with cond(punctuation, 4, 0):
                                    put("answer", txt("$answer " + token))
                        else:
                            put("answer", txt("$answer " + w))
                        put("produced", calc("$produced+1"))
                        with cond(z[-1], 2, 0):
                            put("ended", one)
                        put("input", txt("_" + w))
                put("j", calc("$j+1"))
                with cond(j, 1, n):
                    put("input", get(words, j))


if __name__ == "__main__":
    for n in sys.argv[1:] or list(widths) + ["Engine"]:
        generate(n, n == "Nano")
