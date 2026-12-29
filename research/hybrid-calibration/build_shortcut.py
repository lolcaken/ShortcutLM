"""Compile the isolated ShortcutLM Calibration workflow with the project emitter."""
import json
import plistlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from compiler import generate as g
from v4.build import has
from v4.interface import menu, number
from v51.rows import count, digest, matches, parse, value
from v56.guard import read, text_of, write
from v56.state import same_hash, split

NAME = "ShortcutLM Calibration"
URL = "https://lolcaken.github.io/ShortcutLM/calibration/"
NATIVE = "ShortcutLM-Calibration-native.json"
BROWSER = "ShortcutLM-Calibration-browser.json"
PENDING = "ShortcutLM-Calibration-pending.txt"
MENU = {
    "Run all supported tests": "all",
    "Native computation benchmark": "native",
    "WASM and SIMD compatibility": "wasm",
    "WebGPU compatibility": "gpu",
    "Local binary loading": "file",
    "Memory calibration": "memory",
    "Offline execution": "offline",
    "Runtime communication": "ipc",
    "View and export results": "results",
}
WEB_TESTS = ("wasm", "simd", "gpu", "file", "memory", "offline", "ipc")


def text(name, expression):
    return g.put(name, g.txt(expression))


def compact(value_):
    return json.dumps(value_, separators=(",", ":"), ensure_ascii=True)


def stop(message):
    g.show(message)
    g.emit("exit")


def date(style):
    current = g.emit("date", WFDateActionMode="Current Date")
    return g.emit("format.date", WFDate=g.attach(current), WFDateFormatStyle="Custom",
                  WFDateFormat=style, WFTimeFormatStyle="None")


def clock():
    return date("A")


def match(x, pattern):
    return count(matches(x, pattern))


def read_text(path, target, default):
    text(target, default)
    handle = read(path)
    with has(handle):
        g.put(target, text_of(handle))


def save_verified(path, source):
    named = g.emit("setitemname", WFInput=g.attach(source), WFName=path,
                   WFDontIncludeFileExtension=False)
    write(path, named)
    saved = read(path)
    with g.cond(same_hash(digest(saved), digest(source)), 4, 0):
        stop("Could not verify the calibration file. Check Shortcuts folder access and local storage.")


def native():
    for repeats in (10, 100, 1000):
        for kind in ("empty", "affine", "dot8"):
            key = kind + str(repeats)
            g.put("state", number(1))
            start = clock()
            with g.loop(repeats):
                if kind == "affine":
                    g.put("state", g.calc("$state*0.5+1"))
                if kind == "dot8":
                    g.put("state", g.calc("($state*0.5)+(1*1)+(2*1)+(3*1)+(4*1)+(5*1)+(6*1)+(7*1)"))
            end = clock()
            text("elapsed", "null")
            text("timing", "clock_unavailable")
            with g.cond(match(start, r"^[0-9]{1,8}$"), 4, 1):
                with g.cond(match(end, r"^[0-9]{1,8}$"), 4, 1):
                    elapsed = g.calc(end + "-" + start)
                    with g.cond(elapsed, 2, 0):
                        g.put("elapsed", elapsed)
                        text("timing", "ok")

            equilibrium = {"empty": 1, "affine": 2, "dot8": 56}[kind]
            expected = equilibrium + (1 - equilibrium) * 0.5 ** repeats
            error = g.calc(f"abs($state-({expected:.12f}))")
            text("status", "fail")
            text("error", "arithmetic_mismatch")
            with g.cond(g.calc(error + "*10000"), 0, 1):
                text("status", "pass")
                text("error", "$timing")
                with g.cond(match("$elapsed", "^null$"), 4, 1):
                    text("status", "inconclusive")
            text("observed", "null")
            with g.cond(match("$state", r"^-?[0-9]+(?:\.[0-9]+)?$"), 4, 1):
                g.put("observed", "$state")
            text(key, f'{{"kind":"{kind}","repeats":{repeats},'
                      '"status":"$status","detail":"$error","elapsed_ms":$elapsed,'
                      f'"expected":{expected},"observed":$observed}}')

    model = g.emit("getdevicedetails", WFDeviceDetail="Device Model")
    os_version = g.emit("getdevicedetails", WFDeviceDetail="System Version")
    for ref, key in [(model, "device"), (os_version, "osVersion")]:
        text(key, "null")
        with has(ref):
            with g.cond(match(ref, r"^[A-Za-z0-9 .,_()-]{1,80}$"), 4, 1):
                text(key, '"' + ref + '"')
    rows = ",".join(f"${kind}{n}" for n in (10, 100, 1000)
                    for kind in ("empty", "affine", "dot8"))
    return text("nativeReport",
                '{"schema":1,"device":$device,"os_version":$osVersion,"test":"native",'
                '"run_id":"$nonce","rows":[' + rows + ']}')


def shortcut_input():
    source = {"WFSerializationType": "WFTextTokenAttachment",
              "Value": {"Type": "ExtensionInput"}}
    return g.emit("detect.text", WFInput=source)


def callback(input_):
    with g.cond(match(input_, r"\S"), 2, 0):
        with g.cond(match(input_, r"^SLMC1\|[0-9]{1,8}-[0-9]{1,8}\|\{[^\r\n|]{1,5400}\}$"), 4, 1):
            fields = split(input_, "|")
            nonce = g.get(fields, number(2))
            payload = g.get(fields, number(3))
            read_text(PENDING, "pending", "none")
            pair = text("pair", nonce + ":$pending")
            with g.cond(match(pair, r"^(\d{1,8}-\d{1,8}):\1$"), 4, 0):
                stop("This Safari result does not match the current calibration run.")
            data = parse(payload)
            protocol = value(data, "schema")
            with g.cond(match(protocol, "^1$"), 4, 0):
                stop("The browser returned an unsupported report format.")
            save_verified(BROWSER, payload)
            write(PENDING, g.txt("none"))
            stop("Browser results saved. Open View and export results to see the JSON.")
        stop("Invalid calibration callback. Open the tile directly to start a new test.")


def begin():
    a = g.emit("number.random", WFRandomNumberMinimum=1000000, WFRandomNumberMaximum=9999999)
    b = g.emit("number.random", WFRandomNumberMinimum=1000000, WFRandomNumberMaximum=9999999)
    text("nonce", a + "-" + b)


def launch(mode):
    pending = {k: {"status": "inconclusive",
                   "detail": "awaiting_browser_return" if mode in ("all", k) or (mode == "wasm" and k == "simd")
                   else "not_requested"} for k in WEB_TESTS}
    pending["ipc"]["detail"] = "awaiting_browser_return"
    partial = text("browserReport",
                   compact({"schema": 1, "run_id": "$nonce", "tests": pending}))
    save_verified(BROWSER, partial)
    save_verified(PENDING, g.txt("$nonce"))
    link = g.txt(URL + "#mode=" + mode + "&nonce=$nonce")
    g.emit("openurl", WFInput=g.attach(link), **{"Show-WFInput": True})


def export_results():
    read_text(NATIVE, "nativeReport", "null")
    read_text(BROWSER, "browserReport", "null")
    report = text("export", '{"schema":1,"native":$nativeReport,"browser":$browserReport}')
    with menu("Calibration results", ["View JSON", "Export JSON", "Done"]) as choice:
        choice("View JSON")
        g.show(report)
        choice("Export JSON")
        named = g.emit("setitemname", WFInput=g.attach(report),
                       WFName="ShortcutLM-Calibration-results.json", WFDontIncludeFileExtension=False)
        g.emit("documentpicker.save", WFInput=g.attach(named),
               WFAskWhereToSave=True, WFSaveFileOverwrite=False)
        choice("Done")


def build():
    g.A.clear()
    callback(shortcut_input())
    picked = text("picked", "none")
    with menu(NAME, list(MENU)) as choice:
        for title, mode in MENU.items():
            choice(title)
            text("picked", mode)
    begin()
    with g.cond(match(picked, r"^(?:all|native)$"), 4, 1):
        save_verified(NATIVE, native())
    with g.cond(match(picked, "^native$"), 4, 1):
        stop("Native benchmark saved. Open View and export results.")
    with g.cond(match(picked, "^results$"), 4, 1):
        export_results()
    for mode in ("all", "wasm", "gpu", "file", "memory", "offline", "ipc"):
        with g.cond(match(picked, "^" + mode + "$"), 4, 1):
            launch(mode)
    g.bounds(g.A)
    return plistlib.dumps(dict(
        WFWorkflowActions=g.A, WFWorkflowTypes=[],
        WFWorkflowInputContentItemClasses=["WFStringContentItem"],
        WFWorkflowHasShortcutInputVariables=True,
        WFWorkflowClientVersion="3218.0.4.100",
        WFWorkflowMinimumClientVersion=900,
        WFWorkflowIcon=dict(WFWorkflowIconStartColor=463140863, WFWorkflowIconGlyphNumber=59771),
    ), fmt=plistlib.FMT_BINARY)


if __name__ == "__main__":
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / (NAME + ".unsigned.shortcut")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(build())
