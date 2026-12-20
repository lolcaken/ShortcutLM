"""Session UI and typed arithmetic for ShortcutLM 4.1."""

from compiler.generate import *


@contextmanager
def menu(prompt, items):
    g = str(uuid.uuid5(uuid.NAMESPACE_URL, "menu-" + uid())).upper()

    def mark(mode, **p):
        return emit("choosefrommenu", GroupingIdentifier=g, WFControlFlowMode=mode, **p)

    mark(0, WFMenuPrompt=fmt(prompt), WFMenuItems=items)
    used = []

    def option(title):
        used.append(title)
        mark(1, WFMenuItemTitle=title)

    yield option
    assert used == items
    mark(2)


def number(x):
    return emit("number", WFNumberActionNumber=x)


def math_action(x, op, y):
    return emit(
        "math",
        WFInput=attach(x),
        WFMathOperation=op,
        WFMathOperand=attach(y) if isinstance(y, str) else y,
    )


def vector(row, d):
    # Represent 00..99 as separate 100..199 integers so neither leading
    # zeroes nor Match Text objects enter the numeric update.
    spaced = emit(
        "text.replace",
        WFInput=attach(row),
        WFReplaceTextFind="([0-9]{2})",
        WFReplaceTextReplace=" 1$1 | ",
        WFReplaceTextRegularExpression=True,
        WFReplaceTextCaseSensitive=True,
    )
    nums = emit("detect.number", WFInput=attach(spaced))
    count = emit("count", Input=attach(nums), WFCountType="Items")
    for op in [0, 2]:
        with cond(count, op, 2 * d):
            show(
                f"Weight decoding stopped. Expected {2*d} numbers and found "
                + count
                + ". Run Diagnostics from the main menu."
            )
            emit("exit")
    return nums


def index(row, i):
    return emit(
        "getitemfromlist",
        WFInput=attach(row),
        WFItemSpecifier="Item At Index",
        WFItemIndex=i,
    )


def update(v, k, d, state=None):
    b = math_action(index(v, k + 1), "-", 150)
    if state is None:
        return b
    gate = math_action(index(v, d + k + 1), "-", 100)
    return math_action(math_action(math_action(state, "×", gate), "÷", 70), "+", b)


def diagnostics():
    # Exercise dimensional indexing and the actual recurrent arithmetic.
    v = vector(txt("v08097535"), 2)
    h = update(v, 0, 2)
    y = update(v, 1, 2, h)
    for op in [0, 2]:
        with cond(y, op, -62):
            show("Numeric check failed. Expected -62 and received " + y)
            emit("exit")
    show(
        "Numeric check passed • -62\nWeight decoding and state update worked. Try hello in Chat with AI next."
    )


def home(name, m):
    v5 = "mix" in m
    version = "5 preview" if v5 else "4.1"
    lengths = [16, 32, 64, 128, 256] if v5 else [1, 4, 8]
    note = (
        "Follow up includes the last question. "
        if v5
        else "Each question is processed independently. "
    )
    with menu(
        f"ShortcutLM {version}  •  " + name + "\nOffline  ·  Up to $limit words",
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
        put("question", ask("Chat with AI • Enter a short message"))
        put("send", number(1))
        choose("Example prompts")
        examples = [
            "Hello",
            "How are you",
            "What is the capital of France",
            "What color is grass",
        ]
        with menu("Choose a question to run", ["Back"] + examples) as example:
            example("Back")
            for q in examples:
                example(q)
                put("question", txt(q))
                put("send", number(1))
        choose("Chat history")
        with menu(
            "This session only • $turns replies",
            ["View history", "Clear history", "Back"],
        ) as history:
            history("View history")
            with cond("$turns", 4, 0):
                show("No replies yet. Start with Chat with AI.")
            with cond("$turns", 2, 0):
                show("$history")
            history("Clear history")
            put("history", txt(" "))
            put("turns", number(0))
            show("History cleared.")
            history("Back")
        choose("Settings")
        with menu(
            "Session settings • Up to $limit words",
            ["Reply length", "Reply details", "Restore defaults", "Back"],
        ) as setting:
            setting("Reply length")
            with menu(
                "Maximum reply length",
                [str(i) + (" word" if i == 1 else " words") for i in lengths]
                + ["Back"],
            ) as length:
                for i in lengths:
                    length(str(i) + (" word" if i == 1 else " words"))
                    put("limit", number(i))
                length("Back")
            setting("Reply details")
            with menu(
                "Show word counts after each reply?",
                ["Show counts", "Hide counts", "Back"],
            ) as details:
                details("Show counts")
                put("details", number(1))
                details("Hide counts")
                put("details", number(0))
                details("Back")
            setting("Restore defaults")
            put("limit", number(16 if v5 else 8))
            put("details", number(0))
            setting("Back")
        choose("Diagnostics")
        diagnostics()
        choose("About this model")
        show(
            f"{name} • ShortcutLM {version}\n{m['parameters']:,} parameters • Offline\nAsk up to 24 words. {note}History and settings disappear when you exit. Answers can be inaccurate."
        )
        choose("Done")
        emit("exit")


def finish(v5=False):
    put("answer", emit("text.trimwhitespace", WFInput=attach("$answer")))
    put("turns", calc("$turns+1"))
    put("history", txt("$history\nYou • $question\nAI • $answer\n"))
    put("reply", txt("AI • $answer"))
    with cond("$details", 4, 1):
        put("reply", txt("$reply\n\nInput words • $count\nReply words • $produced"))
    choices = ["Ask again", "Main menu", "Done"]
    if v5:
        choices.insert(1, "Follow up")
    with menu("$reply", choices) as choose:
        choose("Ask again")
        put("again", number(1))
        if v5:
            choose("Follow up")
            put("prior", txt("$question"))
            put("again", number(2))
        choose("Main menu")
        choose("Done")
        emit("exit")
