"""Offline test interpreter for our emitted plist subset only."""

import math, json, plistlib, re
from pathlib import Path
from functools import lru_cache


def run(
    name,
    answers=(),
    draw=500000,
    logits=None,
    projection_size=None,
    storage=None,
    fetch=None,
    events=None,
    inject=None,
    native=None,
    selected=None,
    observe=None,
):
    file = Path("shortcuts/generated/" + name + ".shortcut")
    actions, ends, menus = compiled(name, file.stat().st_mtime_ns)
    native = {} if native is None else native
    env = {}
    inputs = iter(answers)
    messages = []
    trace = []
    steps = 0

    def ref(v):
        return env[v.get("OutputUUID", v.get("VariableName"))]

    def read(v, expr=False):
        if not isinstance(v, dict):
            return v
        z = v["Value"]
        if "string" not in z:
            return ref(z)
        chars = list(z["string"])
        for key, r in z["attachmentsByRange"].items():
            k = int(key[1:].split(",")[0])
            assert chars[k] == "\ufffc"
            chars[k] = "(" + str(float(ref(r))) + ")" if expr else str(ref(r))
        return "".join(chars)

    def execute(i, end):
        nonlocal steps
        while i < end:
            a, p = actions[i]
            steps += 1
            if observe is not None:
                observe(a, p, env, steps)
            out = None

            def val(k="WFInput"):
                return read(p[k])

            if (
                a == "conditional"
                and p["WFCondition"] == 4
                and p.get("WFNumberValue") == 4
                and "id" in env
            ):
                trace.append((env["id"] - 1, env["best"]))
            if a == "exit":
                raise StopIteration
            elif a == "choosefrommenu":
                options = (
                    val("WFMenuItems")
                    if isinstance(p["WFMenuItems"], dict)
                    else p["WFMenuItems"]
                )
                if events is not None:
                    events.append(("menu", val("WFMenuPrompt")))
                choice = next(inputs, None)
                if choice is CANCEL:
                    raise StopIteration
                assert choice in options, (choice, options)
                if selected is not None:
                    selected(p["UUID"], choice)
                if "Ask again" in options:
                    messages.append(val("WFMenuPrompt"))
                k = options.index(choice)
                start = menus[i][k][1] + 1
                stop = menus[i][k + 1][1] if k + 1 < len(options) else ends[i]
                execute(start, stop)
                steps += 2
                i = ends[i]
            elif a == "runworkflow":
                assert p["WFWorkflowName"] == p["WFWorkflow"]["workflowName"]
                messages.append("launch " + p["WFWorkflowName"])
            elif a == "getitemtype":
                out = type(val()).__name__
            elif a == "setclipboard":
                messages.append(val())
            elif a == "hash":
                import hashlib

                source = val()
                if source is None:
                    out = ""
                else:
                    data = source if isinstance(source, bytes) else source.encode()
                    out = hashlib.sha256(data).hexdigest()
            elif a == "number":
                if (
                    logits is not None
                    and projection_size == 12
                    and i >= 12
                    and all(k == "calculateexpression" for k, _ in actions[i - 12 : i])
                ):
                    logits.append([env[b["UUID"]] for _, b in actions[i - 12 : i]])
                out = val("WFNumberActionNumber")
            elif a == "math":
                x = val()
                y = val("WFMathOperand")
                assert isinstance(x, (int, float)) and isinstance(y, (int, float))
                op = p["WFMathOperation"]
                out = {
                    "+": lambda: x + y,
                    "-": lambda: x - y,
                    "×": lambda: x * y,
                    "÷": lambda: x / y,
                }[op]()
            elif a == "text.replace" and not p["WFReplaceTextRegularExpression"]:
                out = val().replace(p["WFReplaceTextFind"], p["WFReplaceTextReplace"])
            elif a == "text.replace":
                assert (
                    p["WFReplaceTextRegularExpression"]
                    and p["WFReplaceTextReplace"] == " 1$1 | "
                )
                out = re.sub(
                    p["WFReplaceTextFind"], lambda m: " 1" + m.group(1) + " | ", val()
                )
            elif a == "detect.number":
                out = [int(x) for x in re.findall(r"[0-9]+", val())]
            elif a == "showresult":
                messages.append(val("Text"))
            elif a == "date":
                out = next(native.get("dates", iter(())), "time")
            elif a == "format.date":
                assert p["WFDateFormat"] == "A"
                out = val("WFDate")
            elif a == "getbatterylevel":
                out = native.get("battery")
            elif a == "ask":
                if events is not None:
                    events.append(("ask", val("WFAskActionPrompt")))
                out = next(inputs, 0)
                if out is CANCEL:
                    raise StopIteration
            elif a == "file.select":
                out = next(inputs)
                if out is CANCEL:
                    raise StopIteration
            elif a == "detect.text":
                source = val()
                out = source.decode("utf-8") if isinstance(source, bytes) else source
            elif a == "notification":
                if events is not None:
                    events.append(("status", val("WFNotificationActionBody")))
            elif a == "downloadurl":
                assert p["WFHTTPMethod"] == "GET" and fetch is not None
                out = fetch(val("WFURL"))
            elif a == "documentpicker.open":
                assert (
                    p["WFShowFilePicker"] is False and p["WFGetFolderContents"] is False
                )
                assert storage is not None and not p["WFFileErrorIfNotFound"]
                out = storage.get(p["WFGetFilePath"])
            elif a == "documentpicker.save" and not p["WFAskWhereToSave"]:
                assert storage is not None and p["WFSaveFileOverwrite"]
                storage[p["WFFileDestinationPath"]] = val()
            elif a == "documentpicker.save":
                messages.append("saved " + val())
            elif a == "gettext":
                out = val("WFTextActionText")
            elif a == "text.trimwhitespace":
                out = val().strip()
            elif a == "text.combine":
                out = val("WFTextCustomSeparator").join(val("text"))
            elif a == "text.split":
                out = val("text").split(p["WFTextCustomSeparator"])
            elif a == "text.match":
                out = re.findall(val("WFMatchTextPattern"), str(val("text")))
            elif a == "text.changecase":
                out = val("text").lower()
            elif a == "detect.dictionary":
                out = json.loads(val())
            elif a == "getvalueforkey":
                out = val().get(val("WFDictionaryKey"))
            elif a == "count":
                out = len(val("Input"))
            elif a == "getitemfromlist":
                k = int(val("WFItemIndex"))
                assert k > 0
                out = val()[k - 1]
            elif a == "number.random":
                out = draw() if callable(draw) else draw
            elif a == "calculateexpression":
                s = read(p["Input"], True).replace("^", "**")
                assert re.fullmatch(
                    r"[0-9.e+*/() -]+",
                    s.replace("abs", "").replace("sqrt", "").replace("floor", ""),
                )
                out = eval(
                    s,
                    {
                        "__builtins__": {},
                        "abs": abs,
                        "sqrt": math.sqrt,
                        "floor": math.floor,
                    },
                )
                assert math.isfinite(out)
                if isinstance(out, float) and out.is_integer():
                    out = int(out)
            elif a in ("setvariable", "appendvariable"):
                key = p["WFVariableName"]
                if (
                    key in ("best", "code")
                    and (key != "code" or actions[i - 2][0] == "calculateexpression")
                    and actions[i - 1][0] == "calculateexpression"
                    and logits is not None
                    and projection_size != 12
                ):
                    size = projection_size or len(
                        next(
                            x
                            for x in env.values()
                            if isinstance(x, list) and x[0] == "_pad"
                        )
                    )
                    logits.append([env[u["UUID"]] for _, u in actions[i - size : i]])
                if a == "setvariable":
                    env[key] = val() if inject is None else inject(key, val(), env)
                else:
                    env.setdefault(key, []).append(val())
            elif a in ("conditional", "repeat.count"):
                if a == "repeat.count":
                    count = int(val("WFRepeatCount"))
                else:
                    x = read(p["WFInput"]["Variable"])
                    c = p["WFCondition"]
                    if "WFConditionalActionString" in p:
                        assert c == 4
                        count = int(x == val("WFConditionalActionString"))
                    elif c == 100:
                        count = int(x is not None)
                    else:
                        y = val("WFNumberValue")
                        count = int(
                            {0: x < y, 1: x <= y, 2: x > y, 3: x >= y, 4: x == y}[c]
                        )
                for _ in range(count):
                    execute(i + 1, ends[i])
                    steps += 1
                i = ends[i]
            else:
                raise ValueError(a)
            env[p["UUID"]] = out
            i += 1

    try:
        execute(0, len(actions))
    except StopIteration:
        pass
    return messages, trace, steps, len(actions)


@lru_cache(maxsize=2)
def compiled(name, modified):
    actions = plistlib.loads(
        Path("shortcuts/generated/" + name + ".shortcut").read_bytes()
    )["WFWorkflowActions"]
    actions = [
        (
            a["WFWorkflowActionIdentifier"].split("actions.")[1],
            a["WFWorkflowActionParameters"],
        )
        for a in actions
    ]
    assert len(set(p["UUID"] for _, p in actions)) == len(actions)
    stack = []
    ends = {}
    menus = {}
    for i, (a, p) in enumerate(actions):
        if p.get("WFControlFlowMode") == 0:
            stack.append((i, p["GroupingIdentifier"]))
        if a == "choosefrommenu" and p.get("WFControlFlowMode") == 1:
            owner, g = stack[-1]
            assert g == p["GroupingIdentifier"]
            menus.setdefault(owner, []).append((p["WFMenuItemTitle"], i))
        if p.get("WFControlFlowMode") == 2:
            j, g = stack.pop()
            assert g == p["GroupingIdentifier"] and actions[j][0] == a
            ends[j] = i
    assert not stack
    for owner, branches in menus.items():
        assert actions[owner][1]["WFMenuItems"] == [title for title, _ in branches]

    return actions, ends, menus


CANCEL = object()
