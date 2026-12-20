from compiler.validate import run
from v51.diag import build
from pathlib import Path

if __name__ == "__main__":
    build()
    for option in [
        ["Open probe.json", Path("v51/probe.json").read_text()],
        ["Skip file"],
    ]:
        shown, copy = run("ShortcutLM-Diagnostics", option + ["Copy report"])[0]
        assert (
            shown == copy
            and "FAIL" not in shown
            and "-62" in shown
            and shown.count("PASS") == 14 + len(option)
        )
    print("Diagnostic flow passed")
