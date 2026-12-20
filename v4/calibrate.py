"""Tune first-word offsets only for public words absent from the question corpus."""

import json, hashlib, string
from pathlib import Path
import torch as t
from v4.data import plans, data, banned, tokens, aliases

t.set_num_threads(2)


def tune(name):
    root = Path("models", name)
    p = root / "rows.bin"
    file = root / "model.json"
    cfg = json.loads(file.read_text())
    if "adapted" in cfg:
        return
    d = cfg["d"]
    v = cfg["v"]
    out = cfg["out"]
    table = (
        t.frombuffer(bytearray(p.read_bytes()), dtype=t.uint8)
        .reshape(-1, d * 2)
        .float()
    )
    offsets = (table[:, :d] - 50) / 10
    gates = table[:, d:] / 70
    head = t.tensor(cfg["head"])
    bias = t.tensor(cfg["bias"])
    known = {s for q, a in data()[0] for s in tokens(q)}
    skip = (
        known
        | banned()
        | set(aliases)
        | {
            "hi",
            "hello",
            "yo",
            "sup",
            "hey",
            "heyy",
            "hiii",
            "hellooo",
            "wassup",
            "yoo",
            "helo",
            "hola",
        }
    )
    ids = t.tensor([i for i, w in enumerate(v) if w.isalpha() and w not in skip])
    # Each trained word keeps its individual vector and gate. The objective
    # encourages uncertainty for isolated words without labeled QA coverage.
    x0 = offsets[ids]
    x = x0.clone().requires_grad_()
    answer = "i do not know".split()
    y = t.tensor(
        [
            [(out.index(w) >> k) & 1 for k in range(8)] + [int(j == 3)]
            for j, w in enumerate(answer)
        ],
        dtype=t.float32,
    )
    opt = t.optim.Adam([x], lr=0.07)
    for step in range(75):
        h = x + ((x * 10).round().clamp(-50, 49) / 10 - x).detach()
        outputs = []
        for j, w in enumerate(answer):
            outputs.append(h.relu() @ head.T + bias)
            if j < 3:
                i = v.index("_" + w)
                h = h * gates[i] + offsets[i]
        z = t.stack(outputs, 1)
        loss = (
            t.nn.functional.binary_cross_entropy_with_logits(z, y.expand_as(z))
            + 0.002 * (x - x0).square().mean()
        )
        opt.zero_grad()
        loss.backward()
        opt.step()
        with t.no_grad():
            x.clamp_(-5, 4.9)
    table[ids, :d] = (x.detach() * 10 + 50).round()
    p.write_bytes(table.byte().numpy().tobytes())
    cfg.update(
        adapted=len(ids),
        adapt_steps=75,
        digest=hashlib.sha256(p.read_bytes()).hexdigest(),
    )
    file.write_text(json.dumps(cfg, separators=(",", ":")))
    print(name, len(ids), float(loss.detach()), flush=True)


if __name__ == "__main__":
    for name in plans:
        tune(name)
