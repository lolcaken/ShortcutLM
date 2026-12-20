"""Public prefix pretraining and compact, quantization-aware reply tuning."""

from v4.data import *
import torch as t
from torch import nn
import numpy as np, time, sys, math, hashlib

t.set_num_threads(2)


def pretrain(v, d, name):
    file = cache / (name + "-foundation.pt")
    if file.exists():
        return t.load(file, weights_only=True)
    ix = {w: i for i, w in enumerate(v)}
    frequent = {w: i for i, (w, c) in enumerate(public()[0].most_common(126))}
    # Every word predicts a frequent next word, sentence end, or the tail class.
    x = []
    y = []
    held = banned()
    for s in stories():
        if s in held:
            continue
        words = s.split()
        prev = ""
        for i, w in enumerate(words):
            x.append(ix.get(prev + " " + w, ix.get(w, ix["~"])))
            y.append(frequent.get(words[i + 1], 126) if i + 1 < len(words) else 127)
            prev = w
    valid = len(x) // 8 * 8
    xx = t.tensor(x[:valid]).view(-1, 8)
    yy = t.tensor(y[:valid]).view(-1, 8)
    del x, y
    emb = nn.Embedding(len(v), 2 * d, sparse=True)
    nn.init.normal_(emb.weight, std=0.075)
    output = nn.Linear(d, 128)
    opt = t.optim.AdamW(output.parameters(), lr=0.013)
    sgd = t.optim.SGD(emb.parameters(), lr=2.0)
    start = time.monotonic()
    for i, b in enumerate(t.randperm(len(xx)).split(384)):
        a, z = emb(xx[b]).chunk(2, -1)
        g = 1.35 * t.sigmoid(z + 1.2)
        h = a[:, 0]
        states = [h]
        for j in range(1, 8):
            h = h * g[:, j] + a[:, j]
            states.append(h)
        loss = nn.functional.cross_entropy(
            output(t.stack(states, 1)).flatten(0, 1), yy[b].flatten()
        )
        opt.zero_grad()
        sgd.zero_grad()
        loss.backward()
        # Sparse SGD on token occurrences. Scale for the batch-mean objective.
        grad = emb.weight.grad.coalesce()
        grad.values().mul_(100).clamp_(-0.04, 0.04)
        emb.weight.grad = grad
        opt.step()
        sgd.step()
        if i % 400 == 0:
            print(name, "public", i, loss.item(), time.monotonic() - start, flush=True)
    res = (emb.weight.detach(), xx.unique(), valid, time.monotonic() - start)
    t.save(res, file)
    return res


def make_examples(rows, ix, out):
    seq = []
    target = []
    weights = []
    freq = collections.Counter(a for q, a in rows)
    for q, a in rows:
        ids = encode(q, ix)
        for j, w in enumerate(a.split()):
            code = out.index(w)
            seq.append(t.tensor(ids))
            target.append(
                [(code >> k) & 1 for k in range(8)] + [int(j == len(a.split()) - 1)]
            )
            weights.append(freq[a] ** (-0.34))
            if j + 1 < len(a.split()):
                ids = ids + [ix["_" + w]]
    return (
        nn.utils.rnn.pad_sequence(seq, batch_first=True, padding_value=-1),
        t.tensor(target, dtype=t.float32),
        t.tensor(weights),
    )


def quant(a, g):
    return ((a * 10).round() + 50).clamp(0, 99).sub(50) / 10, (g * 70).round().clamp(
        0, 99
    ) / 70


def train(name):
    d, n = plans[name]
    v, out = vocab(name)
    ix = {w: i for i, w in enumerate(v)}
    t.manual_seed(813)
    table, seen, count, duration = pretrain(v, d, name)
    t.manual_seed(101)
    rows, val = data()
    # Teach uncertain replies for unsupported prompts, including unseen spellings.
    rng = random.Random(719)
    rare = [w for w in v if w.isalpha() and w not in {""} and len(w) > 3][-2500:]
    for c in string.ascii_lowercase:
        for i in range(6):
            rows.append((c + "zzunknown" + " zzz" * i, "i do not know"))
    rows += [
        ("🙂", "i do not know"),
        ("🤔 🤔", "i do not know"),
        ("?!", "i do not know"),
    ]
    for w in rare:
        if w not in banned_cached:
            rows.append((w, "i do not know"))
    for w in [
        "hey",
        "hello",
        "yo",
        "sup",
        "hi",
        "hiii",
        "heyy",
        "hellooo",
        "wassup",
        "yoo",
        "helo",
        "hola",
    ]:
        for x in ["", " bestie", " pal", " bro", " there", " xyz", "!!"]:
            rows.append((w + x, "hello there"))
    # Rehearse word-only backoff on questions that also have phrase entries.
    tr, targets, weights = make_examples(rows, ix, out)
    va, vt, _ = make_examples(val, ix, out)
    active = t.cat([tr.flatten(), va.flatten()]).unique()
    active = active[active >= 0]
    mapping = t.zeros(n + 1, dtype=t.long)
    mapping[active] = t.arange(1, len(active) + 1)
    tr = mapping[tr]
    va = mapping[va]
    emb = nn.Embedding(len(active) + 1, 2 * d, padding_idx=0)
    with t.no_grad():
        emb.weight[1:] = table[active] * 1.8
    head = nn.Linear(d, 9)

    def forward(x, q):
        a, g = emb(x).chunk(2, -1)
        g = 1.35 * t.sigmoid(g + 1.2)
        if q:
            with t.no_grad():
                u, w = quant(a, g)
            a = a + (u - a).detach()
            g = g + (w - g).detach()
        g = t.where(x[:, :, None] == 0, 1.0, g)
        h = a[:, 0]
        for j in range(1, x.size(1)):
            h = h * g[:, j] + a[:, j]
        return head(h.relu())

    steps = {"NanoV4": 8500, "MicroV4": 10000, "ExperimentalV4": 12000}[name]
    opt = t.optim.AdamW(
        [*emb.parameters(), *head.parameters()], lr=0.032, weight_decay=0.003
    )
    sched = t.optim.lr_scheduler.CosineAnnealingLR(opt, steps, eta_min=0.001)
    samples = t.multinomial(weights, steps * 224, replacement=True).view(steps, 224)
    start = time.monotonic()
    best = -1
    processed = 0
    checkpoint = cache / (name + "-qa.pt")
    first = 0
    if checkpoint.exists():
        state = t.load(checkpoint, weights_only=True)
        first = state["step"]
        processed = state["processed"]
        best = state["best"]
        snapshot = state["snapshot"]
        start -= state["elapsed"]
        opt.load_state_dict(state["opt"])
        sched.load_state_dict(state["sched"])
        head.load_state_dict(state["head"])
        emb.load_state_dict(state["emb"])
    t.set_num_threads(1)
    for i in range(first, steps):
        idx = samples[i]
        x = tr[idx]
        y = targets[idx]
        processed += int(x.ne(0).sum())
        pred = forward(x, i >= steps * 0.60)
        loss = nn.functional.binary_cross_entropy_with_logits(pred, y)
        opt.zero_grad()
        loss.backward()
        nn.utils.clip_grad_norm_([*emb.parameters(), *head.parameters()], 1.0)
        opt.step()
        sched.step()
        if (i + 1) % 500 == 0:
            with t.no_grad():
                z = forward(va, True)
                score = int((z.gt(0) == vt.bool()).all(1).sum())
                ce = float(nn.functional.binary_cross_entropy_with_logits(z, vt))
                if score - ce > best:
                    best = score - ce
                    snapshot = [
                        emb.weight[1:].clone(),
                        head.weight.clone(),
                        head.bias.clone(),
                        i + 1,
                        score,
                        ce,
                    ]
            elapsed = time.monotonic() - start
            print(name, i + 1, score, ce, processed, elapsed, flush=True)
            t.save(
                dict(
                    step=i + 1,
                    best=best,
                    processed=processed,
                    elapsed=elapsed,
                    snapshot=snapshot,
                    opt=opt.state_dict(),
                    sched=sched.state_dict(),
                    emb=emb.state_dict(),
                    head=head.state_dict(),
                ),
                checkpoint.with_suffix(".tmp"),
            )
            checkpoint.with_suffix(".tmp").replace(checkpoint)
    table[active] = snapshot[0]
    b, g = table.chunk(2, -1)
    b, g = quant(b, 1.35 * t.sigmoid(g + 1.2))
    folder = Path("models") / name
    folder.mkdir(exist_ok=True)
    p = folder / "rows.bin"
    p.write_bytes(
        t.cat([(b * 10 + 50).round(), (g * 70).round()], dim=1).byte().numpy().tobytes()
    )
    m = dict(
        d=d,
        name=name,
        v=v,
        out=out,
        head=snapshot[1].tolist(),
        bias=snapshot[2].tolist(),
        step=snapshot[3],
        validation=snapshot[4:],
        public=count,
        public_seconds=duration,
        qa=processed,
        qa_seconds=elapsed,
        steps=steps,
        parameters=n * d * 2 + 9 * (d + 1),
        exposed=len(t.cat([seen, active]).unique()),
        digest=hashlib.sha256(p.read_bytes()).hexdigest(),
    )
    (folder / "model.json").write_text(json.dumps(m, separators=(",", ":")))
    t.set_num_threads(2)


if __name__ == "__main__":
    banned_cached = banned()
    for name in sys.argv[1:] or plans:
        train(name)
