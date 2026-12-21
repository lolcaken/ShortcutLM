"""Generated action checks. Does not emulate iOS coercion, file UI or localization."""

import hashlib, plistlib, sys, time, random
from v51.predict import *
from v51.package import dest
from compiler.validate import run
from compiler.generate import bounds
from v51.test_diag import build

root = Path("shortcuts/generated")
fields = """date WFDateActionMode
format.date WFDate WFDateFormatStyle WFTimeFormatStyle WFDateFormat
getbatterylevel
gettext WFTextActionText
setvariable WFInput WFVariableName
appendvariable WFInput WFVariableName
text.combine Show-text WFTextSeparator WFTextCustomSeparator text
number WFNumberActionNumber
runworkflow WFWorkflowName WFWorkflow WFInput
ask WFAskActionPrompt WFInputType
showresult Text
documentpicker.save WFAskWhereToSave WFInput WFSaveFileOverwrite
file.select SelectMultiple
documentpicker.open WFGetFilePath WFFileErrorIfNotFound WFShowFilePicker WFFile WFGetFolderContents
downloadurl WFURL WFHTTPMethod
notification WFNotificationActionTitle WFNotificationActionBody WFNotificationActionSound
detect.text WFInput
hash WFInput WFHashType
text.match WFMatchTextPattern text
count Input WFCountType
detect.dictionary WFInput
getvalueforkey WFDictionaryKey WFGetDictionaryValueType WFInput
exit
getitemfromlist WFInput WFItemIndex WFItemSpecifier
math WFInput WFMathOperand WFMathOperation
text.changecase Show-text WFCaseType text
calculateexpression Input
number.random WFRandomNumberMaximum WFRandomNumberMinimum
text.trimwhitespace WFInput
text.replace WFInput WFReplaceTextCaseSensitive WFReplaceTextFind WFReplaceTextRegularExpression WFReplaceTextReplace
getitemtype WFInput
text.split WFTextCustomSeparator WFTextSeparator text
setclipboard WFInput WFLocalOnly"""
schema = {k: set(v) for k, *v in (s.split() for s in fields.splitlines())}


def structural(name):
    actions = plistlib.loads((root / (name + ".shortcut")).read_bytes())[
        "WFWorkflowActions"
    ]
    known = {}
    variables = set()
    groups = []

    def walk(d):
        if isinstance(d, list):
            for x in d:
                walk(x)
        if not isinstance(d, dict):
            return
        if "OutputUUID" in d:
            assert d["OutputUUID"] in known
        if "VariableName" in d:
            assert d["VariableName"] in variables or (
                d["VariableName"] == "last"
                and any(a == "repeat.count" for a, _ in groups)
            ), d
        for addr in d.get("attachmentsByRange", {}):
            assert d["string"][int(addr[1:].split(",")[0])] == "\ufffc"
        for v in d.values():
            walk(v)

    for a in actions:
        p = a["WFWorkflowActionParameters"]
        kind = a["WFWorkflowActionIdentifier"].removeprefix("is.workflow.actions.")
        walk(p)
        if "GroupingIdentifier" in p:
            mode = p["WFControlFlowMode"]
            g = p["GroupingIdentifier"]
            if mode == 0:
                groups.append((kind, g))
            else:
                assert groups[-1] == (kind, g)
                if mode == 2:
                    groups.pop()
            expected = {"WFControlFlowMode", "GroupingIdentifier"}
            if mode == 0:
                expected.update(
                    {
                        "repeat.count": {"WFRepeatCount"},
                        "conditional": {"WFCondition", "WFInput"},
                        "choosefrommenu": {"WFMenuItems", "WFMenuPrompt"},
                    }[kind]
                )
                if (
                    name.startswith("Family")
                    and kind == "conditional"
                    and "WFNumberValue" in p
                ):
                    reference = p["WFInput"]["Variable"]["Value"]
                    source = known.get(reference.get("OutputUUID"))
                    assert (
                        source != "getvalueforkey"
                    ), "Use a typed numeric action before comparing a Dictionary Value"
                if kind == "conditional" and p["WFCondition"] != 100:
                    expected.add(
                        "WFConditionalActionString"
                        if "WFConditionalActionString" in p
                        else "WFNumberValue"
                    )
            if mode == 1:
                expected.add("WFMenuItemTitle")
        else:
            expected = schema[kind].copy()
            if kind == "text.split" and name.endswith("56"):
                expected.add("Show-text")
            if kind == "documentpicker.save" and not p["WFAskWhereToSave"]:
                expected.add("WFFileDestinationPath")
        assert set(p) == expected | {"UUID"}, (kind, list(p))
        if "WFVariableName" in p:
            variables.add(p["WFVariableName"])
        assert p["UUID"] not in known
        known[p["UUID"]] = kind
    assert not groups
    return len(actions), bounds(actions)


def audit(n, shared=False):
    m = rounded(load(n))
    name = "Engine51" if shared else n + "51"
    static, limits = structural(name)
    raw = (dest / (n + "51.json")).read_text()
    meta = json.load(open("models/" + n + "51/manifest.json"))
    assert hashlib.sha256(raw.encode()).hexdigest() == meta["sha256"]
    weights = json.loads(raw)
    for w, row in m["rows"].items():
        key = w.replace("_", "-", 1) if w[1:2] == "_" else w
        assert json.loads(weights["k" + key])["n"] == [v + 100 for v in row]
    prefix = [] if name == "Nano51" else ["Open installed model", raw]

    def session(*args, **kwargs):
        return run(name, prefix + list(args), **kwargs)

    if prefix:
        assert "failed" in run(name, ["Open installed model", raw[:-3]])[0][-1]
        assert "SHA-256" in run(name, ["Validate model", raw])[0][0]
        assert run(name, ["Install a copy", raw])[0][0].startswith("saved ")
        if shared:
            assert run(
                name,
                [
                    "Load compatible update",
                    raw,
                    meta["sha256"],
                    "Chat with AI",
                    "hello",
                    "Done",
                ],
            )[0][-1] == "AI • " + predict(m, "hello")
    if not shared:
        assert "passed" in session("Diagnostics", "Done")[0][0]
        assert "too long" in session("Chat with AI", "yes " * 33, "Done")[0][0].lower()
        assert "Enter a word" in session("Chat with AI", "???", "Done")[0][0]
        replies = session(
            "Example prompts",
            "Hello",
            "Ask again",
            "my hat is red",
            "Follow up",
            "what color is it",
            "Main menu",
            "Chat history",
            "View",
            "Chat history",
            "Clear and reset",
            "Chat history",
            "View",
            "Done",
        )[0]
        assert (
            replies[2] == "AI • " + predict(m, "my hat is red next what color is it")
            and replies[2] in replies[3]
            and "No messages" in replies[-1]
        )
        assert (
            "Unrecognized"
            in session("Chat history", "Read transcript", "damaged", "Done")[0][0]
        )
        assert session(
            "About this model",
            "Settings",
            "Reply counts",
            "Show counts",
            "Settings",
            "Input limit",
            "32 tokens",
            "Settings",
            "Reply length",
            "256 tokens",
            "Settings",
            "Restore defaults",
            "Done",
        )[0]
        a = session(
            "Settings",
            "Sampling",
            "Top 2 • T 1",
            "Chat with AI",
            "hello",
            "Done",
            draw=1,
        )[0][-1]
        assert a == "AI • " + predict(m, "hello", temperature=1, draw=1), (
            a,
            predict(m, "hello", temperature=1, draw=1),
        )
    cases = []
    for q in [
        "hello",
        "why is the sky blue",
        "what is the capital of japan",
        "my hat is red next what color is it",
        "zyxql",
        "2 plus 2",
        "how are you",
        "what is your name",
        "I’m feeling OK!",
        "你好",
        "the little cat",
        "tell me a story",
    ][: 3 if shared else 12]:
        z = []
        y = []
        gold = predict(m, q, trace=z)
        start = time.monotonic()
        msg, _, cost, _ = session(
            "Chat with AI", q, "Done", logits=y, projection_size=12
        )
        sec = time.monotonic() - start
        assert msg == ["AI • " + gold] and len(z) == len(y), (
            n,
            q,
            msg,
            gold,
            len(z),
            len(y),
        )
        err = max(abs(a - b) for u, v in zip(z, y) for a, b in zip(u, v))
        assert err < 1e-5, (q, err)
        cases.append(dict(prompt=q, answer=gold, actions=cost, seconds=sec, error=err))
    file = Path("benchmarks/51", name + ("-" + n if shared else "") + "-native.json")
    file.write_text(
        json.dumps(dict(static=static, bounds=limits, cases=cases), indent=2)
    )
    print(name, n, cases[0], flush=True)


if __name__ == "__main__":
    structural("ShortcutLM-Diagnostics")
    for name in sys.argv[1:] or list(widths):
        audit(name.removeprefix("Engine"), name.startswith("Engine"))
