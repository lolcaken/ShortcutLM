"""Preview 4 conversation-aware reference. Commit state only after a complete answer."""

from p4.runtime import *
from p4.memory import writer, tags


def init(n):
    m = ready(load(checkpoint(n)))
    m["writer"] = writer()
    return m


def active(m):
    return {w for w, x in m["words"].items() if max(x[3]) >= 0}


def write(m, mem, seq):
    out = mem.copy()
    for i, k in tags(m, seq).items():
        if i and max(m["words"].get(seq[i - 1], m["words"]["~"])[3]) >= 0:
            if k in (2, 3) and out[k] != seq[i]:
                out[11 - k] = out[k]
            out[k] = seq[i]
    return out


def prompt(q, history, mode="hybrid", budget=24):
    current = tokens(q)
    if not current or len(current) > 32:
        raise ValueError("input")
    prefix = []
    if history and mode != "selective":
        if mode == "hybrid":
            a, b = history[-1]
            prefix = tokens(a)[-5:] + ["rr"] + tokens(b)[:4] + ["next"]
        else:
            for a, b in history:
                prefix += tokens(a) + ["rr"] + tokens(b) + ["next"]
        prefix = prefix[-budget:]
    return prefix + current


def infer(
    m,
    words,
    mem,
    limit=16,
    trace=None,
    times=None,
    ablate=False,
    temp=0,
    draw=500000,
    gains=None,
):
    h = [0] * m["width"]

    def consume(i):
        for j, (a, g) in enumerate(zip(m["add"][i], m["gate"][i])):
            h[j] = h[j] * g / 127 + a

    for w in words:
        consume(m["lookup"].get(w, 0))
    code = 0
    out = []
    ids = []
    for step in range(limit):
        z = [max(0, x) for x in h]
        if gains is not None:
            z = [h * g / 128 for h, g in zip(z, gains, strict=True)]
        scores = {}
        for i in m["routes"][code]:
            w = m["outputs"][i]
            if w.startswith("#"):
                j = int(w[1:])
                if j >= len(words) or words[-j - 1] not in m["source"]:
                    continue
            if w.startswith("!m") and not mem[int(w[2:])]:
                continue
            scores[i] = sum(v * w for v, w in zip(z, m["head"][i])) + m["bias"][i]
        if trace is not None:
            trace.append(scores)
        y = max(scores, key=scores.get)
        if temp:
            import math

            runner = max(
                (i for i in scores if scores[i] < scores[y]),
                key=scores.get,
                default=None,
            )
            if runner is not None:
                gap = (scores[y] - scores[runner]) * 10 / (1024 * temp)
                if gap < 20 and (draw() if callable(draw) else draw) <= 1000000 / (
                    1 + 2.718281828459**gap
                ):
                    y = runner
        if y == 0:
            break
        if y == code or len(ids) > 2 and y == ids[-2] and code == ids[-3]:
            break
        code = y
        ids.append(y)
        w = m["outputs"][y]
        if w.startswith("#"):
            w = words[-int(w[1:])]
        if w.startswith("!m"):
            w = mem[int(w[2:])]
        out.append(w)
        if times is not None and step == 0:
            times.append(time.perf_counter_ns())
        consume(len(m["inputs"]) + y)
    return " ".join(out).replace(" _", ""), len(ids)


class Chat:
    def __init__(self, m, mode="hybrid", budget=24):
        self.m = m
        self.history = []
        self.mem = [""] * 10
        self.mode = mode
        self.budget = budget

    def turn(self, q, **kw):
        w = prompt(q, self.history, self.mode, self.budget)
        mem = self.mem
        if self.mode == "recent":
            mem = [""] * 10
            left = self.budget
            prev = []
            for u, a in reversed(self.history):
                left -= len(tokens(a)) + 2
                if left <= 0:
                    break
                prev.append(tokens(u)[-left:])
                left -= len(tokens(u))
            for u in reversed(prev):
                mem = write(self.m["writer"], mem, u)
        mem = write(self.m["writer"], mem, tokens(q))
        a, self.length = infer(self.m, w, mem, **kw)
        if a:
            self.history.append((q, a))
            self.mem = mem
        return a
