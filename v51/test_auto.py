"""No live Apple runtime. Exercise the signed-source graph with file and network fixtures."""

import hashlib, plistlib
from pathlib import Path
from compiler.validate import run
from v51.audit import structural
from v51.automatic import URL, CACHE
from v51.build import metadata
from v51.predict import predict, rounded, load

name = "MicroAuto51"
raw = Path("shortcuts/packages/Micro51.json").read_text()
model = rounded(load("Micro"))
assert hashlib.sha256(raw.encode()).hexdigest() == metadata("Micro")["sha256"]
structural(name)
actions = plistlib.load(open("shortcuts/generated/" + name + ".shortcut", "rb"))[
    "WFWorkflowActions"
]
net = [
    i
    for i, a in enumerate(actions)
    if a["WFWorkflowActionIdentifier"].endswith(".downloadurl")
]
assert len(net) == 1 and net[0] < next(
    i for i, a in enumerate(actions) if a["WFWorkflowActionIdentifier"].endswith(".ask")
)
requested = []


def fetch(url):
    assert url == URL
    requested.append(url)
    return raw


cache = {}


def session(*args):
    return run(name, args, storage=cache, fetch=fetch)[0]


assert session("hello", "Done") == ["AI • " + predict(model, "hello")]
assert cache == {CACHE: raw} and requested == [URL]
assert run(
    name, ["my hat is red", "Follow up", "what color is it", "Done"], storage=cache
)[0][-1] == "AI • " + predict(model, "my hat is red next what color is it")
cache[CACHE] = "wrong"
assert not session("Cancel") and requested == [URL]
assert session("Download again", "how are you", "Done") == [
    "AI • " + predict(model, "how are you")
]
assert len(requested) == 2 and cache[CACHE] == raw
cache.clear()
assert (
    "Nothing was saved" in run(name, storage=cache, fetch=lambda url: "error")[0][0]
    and not cache
)
print(
    "Passed first load, cached follow-up with no network, cancellation, re-download and invalid response."
)
