"""Small, independent native checks, with optional file picker."""

from v51.rows import *


def report(label, x, want, src):
    put("result", txt("FAIL • unexpected value or no output"))
    with cond(x, 4, want):
        put("result", txt("PASS"))
    typ = emit("getitemtype", WFInput=attach(x))
    put(
        "log",
        txt(
            "$log\n"
            + label
            + " • $result\n"
            + src
            + " → "
            + typ
            + " • expected "
            + str(want)
            + " • actual "
            + x
            + "\n"
        ),
    )


def build():
    A.clear()
    put(
        "log",
        txt(
            "ShortcutLM 5.1 • offline checks\nSwitch on Airplane Mode to test offline operation."
        ),
    )
    f = parse(txt(json.dumps(fixture())))
    report("01 dictionary", value(f, "version"), 51, "JSON")
    nested = value(f, "nested")
    report("02 nested signed", value(nested, "signed"), -42, "Dictionary")
    report(
        "03 decimal × 4",
        math_action(value(nested, "decimal"), "×", 4),
        5,
        "JSON number",
    )
    report("04 split", count(table(["a", "b", "c"])), 3, "Text")
    report("05 regex", count(matches(txt("a23 b34"), r"[0-9]{2}")), 2, "Text")
    x = number(-62)
    report("06 magic reference", math_action(x, "+", 0), -62, "Number")
    for label, key, n in [("07", "four", 4), ("08", "wide", 96)]:
        r = value(f, key)
        size = count(r)
        report(label + " list size", size, n, "Array")
        with cond(size, 4, n):
            report(
                label + " last coefficient",
                index(r, n),
                135 if n == 4 else 195,
                "Array",
            )
            if n == 4:
                h = update(r, 0, 2)
                y = update(r, 1, 2, h)
                report("09 quantized offset", h, -42, "Array")
                report("10 recurrent state", y, -62, "Number")
                z = calc("(" + y + ")*(-2)-100")
                report("11 projection", z, 24, "Number")
                put("token", number(0))
                with cond(z, 2, 0):
                    put("token", number(1))
                report("12 token bit", "$token", 1, "Number")
    report("13 independent arithmetic", calc("(-42)*35/70-41"), -62, "Expression")
    with menu("Optional local file check", ["Skip file", "Open probe.json"]) as option:
        option("Skip file")
        put("log", txt("$log\n14 file • SKIPPED"))
        option("Open probe.json")
        item = file_input()
        report("14 local file", value(parse(item), "version"), 51, "File")
    show("$log")
    with menu("Report", ["Copy report", "Done"]) as option:
        option("Copy report")
        emit("setclipboard", WFInput=attach("$log"), WFLocalOnly=True)
        option("Done")
    save("ShortcutLM-Diagnostics")


if __name__ == "__main__":
    Path("v51/probe.json").write_text(json.dumps(fixture(), separators=(",", ":")))
    build()
