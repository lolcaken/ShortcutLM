"""Diagonal recurrent decoder. No external model or response lookup."""

from v2.data import tasks
from pathlib import Path
import json, random, math, time, sys, collections
import torch as t
from torch import nn

t.set_num_threads(1)
sizes = {"NanoFast": 16, "MicroFast": 32, "ExperimentalFast": 64}


def corpus(expand=True):
    splits, val, test = tasks()
    base = sum(splits.values(), [])
    # Additional general examples, retaining the original evaluation split.
    extra = {}

    def add(q, a):
        if q not in extra:
            extra[q] = a

    countries = {}
    for q, a in base:
        if q.startswith("what is the capital of "):
            countries[q.split()[-1]] = a
    for k, v in countries.items():
        for q in [
            f"{v} is in which country",
            f"where is {v}",
            f"{v} is the capital of which country",
            f"which country is {v} in",
            f"country of {v}",
        ]:
            add(q, k)
    for x in range(13):
        for y in range(13):
            if x == y:
                continue
            for q in [
                f"what is greater {x} or {y}",
                f"which is bigger {x} or {y}",
                f"greater between {x} and {y}",
            ]:
                add(q, str(max(x, y)))
            for q in [
                f"{x} and {y} more is",
                f"i have {x} then get {y} more",
                f"add {x} and {y}",
            ]:
                add(q, str(x + y))
    colors = "red green blue yellow pink brown white black".split()
    for item in "car pen bag shirt kite".split():
        for x in colors:
            for y in colors:
                if x == y:
                    continue
                for p in ["", "the "]:
                    add(f"{p}{item} is {x} ball is {y} what color is {item}", x)
                    add(f"{p}{item} is {x} ball is {y} what color is ball", y)
    for q, a in base:
        if q.startswith("opposite of "):
            add("what word means the opposite of " + q.split()[-1], a)
        if q.startswith("the ") and a.startswith("it "):
            add("say it instead of the subject " + q, a)
        if q.startswith("what is a "):
            add("what kind is " + q.split()[-1], a)
    if expand:
        # Vary noun phrases and question forms. Use independent object and name slots.
        for who in "kate nick lucy jack pat alex jim adam".split():
            for c in colors:
                for thing in "bike door boat box cup train flower bed".split():
                    for q in [
                        f"{who} owns a {c} {thing} what color is the {thing}",
                        f"{who} has a {c} {thing} what color is this",
                        f"what color is a {c} {thing}",
                        f"the {thing} is {c} name its color",
                        f"{who} has a {c} {thing} can you tell me its color",
                    ]:
                        add(q, c)
        for q, a in base:
            if q.startswith(
                (
                    "what color is",
                    "what is the capital",
                    "what is a ",
                    "what do ",
                    "what is the opposite ",
                    "the color of",
                    "where do ",
                    "why ",
                )
            ):
                for pre in [
                    "do you know",
                    "please answer",
                    "i wonder",
                    "could you say",
                    "in one word",
                    "just answer",
                    "can you say",
                ]:
                    add(pre + " " + q, a)
        for k, v in countries.items():
            for p in [
                "tell me",
                "give me",
                "please name",
                "find",
                "do you know",
                "i want to know",
                "what is",
            ]:
                for thing in ["the capital", "the capital city", "the main capital"]:
                    add(f"{p} {thing} of {k}", v)
                    add(f"{p} the country whose capital is {v}", k)
        for (
            x
        ) in "apple sky leaf banana grass milk snow lemon ocean cloud coal sun carrot".split():
            for q, a in base:
                if q == "what color is " + x:
                    for prompt in [
                        "which color describes",
                        "which color do you see on",
                        "say the color of",
                        "name the color of",
                        "what is the color of",
                        "what colour is",
                    ]:
                        for art in ["", "the "]:
                            add(f"{prompt} {art}{x}", a)
    from v2.transfer import challenge

    banned = {q for q, _ in val + challenge()} | {q for _, q, _ in test}
    assert not set(extra) & banned
    assert not {q for q, _ in base} & banned
    return base + list(extra.items()), val


def vocab(rows):
    tokens = ["_unk"] + sorted({x for q, a in rows for x in q.split()})
    outputs = list(dict.fromkeys(x for q, a in rows for x in a.split()))
    assert len(outputs) <= 256
    return tokens, outputs


def tensor(rows, v, out):
    ix = {w: i for i, w in enumerate(v)}
    seq = []
    targets = []
    for q, a in rows:
        xx = [ix.get(w, 0) for w in q.split()]
        words = a.split()
        for j, w in enumerate(words):
            seq.append(t.tensor(xx))
            n = out.index(w) if w in out else 255
            targets.append([n >> i & 1 for i in range(8)] + [int(j + 1 == len(words))])
            xx = xx + [len(v) + n]
    return nn.utils.rnn.pad_sequence(seq, batch_first=True), t.tensor(
        targets, dtype=t.float32
    )


class Fast(nn.Module):
    def __init__(self, n, d):
        super().__init__()
        self.embed = nn.Embedding(n, 2 * d, padding_idx=0)
        self.head = nn.Linear(d, 9)

    def forward(self, ids):
        b, g = self.embed(ids).chunk(2, -1)
        # Identity padding and unknown word. Gates are folded into export.
        gates = 1.35 * t.sigmoid(g + 1.2)
        gates = t.where(ids[:, :, None] == 0, 1.0, gates)
        h = b[:, 0]
        for j in range(1, ids.size(1)):
            h = h * gates[:, j] + b[:, j]
        return self.head(t.relu(h))

    def export(self):
        b, g = self.embed.weight.detach().chunk(2, -1)
        g = 1.35 * t.sigmoid(g + 1.2)
        g[0] = 1
        return dict(
            offset=b.tolist(),
            gate=g.tolist(),
            head=self.head.weight.tolist(),
            bias=self.head.bias.tolist(),
        )


def train(name, d, steps):
    rows, val = corpus("--pilot" not in sys.argv)
    v, out = vocab(rows)
    x, y = tensor(rows, v, out)
    a, b = tensor(val, v, out)
    t.manual_seed(72)
    model = Fast(len(v) + len(out), d)
    opt = t.optim.AdamW(model.parameters(), lr=0.035, weight_decay=0.002)
    schedule = t.optim.lr_scheduler.CosineAnnealingLR(opt, steps, eta_min=0.002)
    # Give short, less frequent replies more representation.
    freq = collections.Counter(ans for q, ans in rows)
    weights = t.tensor([freq[ans] ** (-0.35) for q, ans in rows for _ in ans.split()])
    sample = t.multinomial(weights, steps * 192, replacement=True).view(steps, 192)
    best = -1
    started = time.perf_counter()
    tokens = 0
    folder = Path("models", name)
    folder.mkdir(exist_ok=True)
    for step, idx in enumerate(sample, 1):
        xx = x[idx]
        yy = y[idx]
        tokens += int(xx.ne(0).sum())
        loss = nn.functional.binary_cross_entropy_with_logits(model(xx), yy)
        opt.zero_grad()
        loss.backward()
        nn.utils.clip_grad_norm_(model.parameters(), 1)
        opt.step()
        schedule.step()
        if step % 250 == 0:
            with t.no_grad():
                z = model(a)
                score = int((z.gt(0) == b.bool()).all(1).sum())
                ce = float(nn.functional.binary_cross_entropy_with_logits(z, b))
            if score - ce > best:
                best = score - ce
                cfg = dict(
                    name=name,
                    v=v,
                    out=out,
                    d=d,
                    step=step,
                    validation=[score, len(a), ce],
                    parameters=sum(p.numel() for p in model.parameters()),
                    **model.export(),
                )
                t.save(model.state_dict(), folder / "weights.pth")
            print(
                name,
                step,
                score,
                len(a),
                round(ce, 4),
                round(time.perf_counter() - started, 1),
                flush=True,
            )
    cfg.update(
        steps=steps,
        seconds=time.perf_counter() - started,
        positions=tokens,
        rows=len(rows),
    )
    (folder / "model.json").write_text(json.dumps(cfg, separators=(",", ":")))


if __name__ == "__main__":
    for name, d in sizes.items():
        train(name, d, 3500 if "--pilot" in sys.argv else 5500)
