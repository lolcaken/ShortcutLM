"""Emit an unsigned calibration workflow in this research directory."""
from pathlib import Path
import plistlib
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from compiler import generate as g


def clock():
    date = g.emit("date", WFDateActionMode="Current Date")
    return g.emit("format.date", WFDate=g.attach(date), WFDateFormatStyle="Custom",
                  WFDateFormat="A", WFTimeFormatStyle="None")


def build():
    g.A.clear()
    for count in (10, 100, 1000):
        for kind in ("empty", "affine", "dot8"):
            tag = f"{kind}{count}"
            g.put("state", g.calc(1))
            start = clock()
            with g.loop(count):
                if kind == "affine":
                    g.put("state", g.calc("$state*0.5+1"))
                if kind == "dot8":
                    g.put("state", g.calc("($state*0.5)+(1*1)+(2*1)+(3*1)+(4*1)+(5*1)+(6*1)+(7*1)"))
            end = clock()
            g.put(tag, g.txt(f"{kind},{count},{start},{end},$state"))
    result = "kind,repeats,start_ms_of_day,end_ms_of_day,result\n"
    result += "\n".join(f"${kind}{count}" for count in (10, 100, 1000)
                        for kind in ("empty", "affine", "dot8"))
    g.show(result)
    g.bounds(g.A)
    return plistlib.dumps(dict(
        WFWorkflowActions=g.A, WFWorkflowTypes=[], WFWorkflowInputContentItemClasses=[],
        WFWorkflowMinimumClientVersion=900,
        WFWorkflowIcon=dict(WFWorkflowIconStartColor=463140863, WFWorkflowIconGlyphNumber=59771),
    ), fmt=plistlib.FMT_BINARY)


if __name__ == "__main__":
    (HERE / "ShortcutLM Native Calibration.unsigned.shortcut").write_bytes(build())
