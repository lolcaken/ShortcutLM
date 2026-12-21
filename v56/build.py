"""SLMBuild. Two selectable students in a dedicated per-tier native workflow."""

from v56.guard import *
from v56.weights import manifest, load
from v56.spec import pattern
from v51.build import defaults, home, infer, finish51, normalize_text_fields


def choose_model(g):
    with menu(
        g.name
        + " 5.6 preview • Choose a student\nCompact uses fewer actions. Direct adapts 5.1.",
        ["Compact", "Direct", "Options", "Done"],
    ) as choice:
        choice("Compact")
        put("direct", number(0))
        choice("Direct")
        put("direct", number(1))
        choice("Options")
        options = [
            "Safe mode",
            "Debug mode",
            "Repair",
            "Switch model",
            "Self-test",
            "Done",
        ]
        with menu("Session options", options) as option:
            option("Safe mode")
            put("safe", number(1))
            option("Debug mode")
            put("debug", number(1))
            option("Repair")
            put("repair", number(1))
            option("Switch model")
            tiers = [n + "56" for n in widths if n != g.name]
            with menu(
                "Requires the selected shortcut under its original name.",
                tiers + ["Cancel"],
            ) as model:
                for tier in tiers:
                    model(tier)
                    emit(
                        "runworkflow",
                        WFWorkflowName=tier,
                        WFWorkflow={"workflowName": tier, "isSelf": False},
                        WFInput=attach(txt(" ")),
                    )
                    emit("exit")
                model("Cancel")
                emit("exit")
            option("Self-test")
            g.check()
            g.support()
            emit("exit")
            option("Done")
            emit("exit")
        with menu("Choose the student for this run", ["Compact", "Direct"]) as variant:
            variant("Compact")
            put("direct", number(0))
            variant("Direct")
            put("direct", number(1))
        choice("Done")
        emit("exit")


def generate(name, meta):
    A.clear()
    g = Guard(name)
    g.start()
    choose_model(g)
    variants = [name, name + "Direct"]
    for k, variant in enumerate(variants):
        with cond("$direct", 4, k):
            g.setup(variant, meta[variant])
    defaults()
    put("history", txt(" "))
    put("prior", txt(" "))
    put("turns", number(0))
    put("again", number(1))
    with loop(100):
        put("send", number(0))
        with cond("$again", 4, 0):
            home(True, g)
        with cond("$again", 2, 0):
            put("question", ask("Chat with " + name + " • Enter a message"))
            put("send", "$again")
            put("again", number(0))
        with cond("$send", 2, 0):
            with cond("$safe", 4, 1):
                put("limit", number(16))
                put("cap", number(16))
                put("temp", number(0))
            for key, allowed in [
                ("cap", "16|24|32"),
                ("limit", "16|32|64|128|256"),
                ("temp", "0|5|10|20"),
            ]:
                with cond(count(matches("$" + key, "^(?:" + allowed + ")$")), 4, 0):
                    g.fault(600)
            put("combined", txt("$question"))
            with cond("$send", 4, 2):
                with cond(count(matches("$question", r"\S")), 4, 0):
                    g.fault(100)
                put("combined", txt("$prior next $question"))
            lower = emit(
                "text.changecase",
                text=attach("$combined"),
                WFCaseType="lowercase",
                **{"Show-text": True}
            )
            words = matches(lower, pattern)
            n = count(words)
            with cond(n, 2, "$cap"):
                g.fault(100, False)
            with cond(n, 4, 0):
                g.fault(100, False)
            with cond(n, 2, 0):
                with cond(n, 1, "$cap"):
                    g.mark("inference")
                    announce(name, "Generating on this device…")
                    for k, variant in enumerate(variants):
                        with cond("$direct", 4, k):
                            infer(
                                words,
                                n,
                                meta[variant]["width"],
                                load(variant),
                                family=True,
                                runtime=g,
                                compact_rows=not k,
                            )
                    with cond(count(matches("$answer", r"\S")), 4, 0):
                        g.fault(400)
                    with cond("$ended", 4, 0):
                        g.fault(302, False)
                    g.mark()
                    finish51(True)
    show("Session complete.")
    normalize_text_fields()
    save("Family" + name + "56")
    print(name, len(A), bounds(A))


def assemble():
    meta = manifest()
    for n in widths:
        generate(n, meta)


if __name__ == "__main__":
    assemble()
