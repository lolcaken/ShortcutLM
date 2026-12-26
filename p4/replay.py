"""Continuation experiment with true deployment serialization, replay and no new lexicon."""

from p4.conversation import *
from p4.reserve import held
from p4.suite import suite
from p4.inference import Chat, ready, writer, NAMES
from p4.compare import dev


def sample():
    rows, _, _, _, v, o, _ = extra()
    used = {q.split(" next ")[-1] for q, a in rows}
    assert not used.intersection(norm(q) for d in held() for g, q, k in d)
    omit = {norm(q) for d in suite() for g, q, k in d}
    omit.update(norm(q) for d in held() for g, q, k in d)
    omit.update(norm(q) for file in ("probes", "blind") for g, q, k in read(file))
    omit.update(norm(q) for q, k in read("dev"))
    rng = random.Random(992)
    # Synthetic chains over original examples. Supervise all positions through learned EOS.
    original = [
        (q, a)
        for q, a in rows
        if " next " not in q and not any(w.startswith(("#", "_")) for w in a)
    ]
    known = [r for r in original if not r[1][0].startswith("!")]
    facts = [
        (q, a)
        for q, a in known
        if 4 <= len(a) <= 10
        and 3 <= len(tokens(q)) <= 8
        and any(x in q.split() for x in ["why", "how", "what"])
        and "?" not in " ".join(a)
    ]
    memories = [r for r in original if r[1][0].startswith("!m")]
    replay = rng.sample(rows, 22000)
    for _ in range(640):
        prev = ""
        for i in range(rng.choice([5, 10, 20, 30])):
            q, a = rng.choice(
                memories if i % 6 == 4 else facts if i % 6 == 1 else known
            )
            if i % 6 == 2:
                q = rng.choice(
                    [
                        "tell me more",
                        "why",
                        "yeah say more",
                        "say that again",
                        "explain more simply",
                        "make it simpler",
                        "i meant what does that mean",
                        "expand on that",
                    ]
                )
                a = ans
            if len(tokens(prev + q)) <= 32:
                replay.append((prev + q, a))
            prev = (
                " ".join(tokens(q)[-5:] + ["rr"] + tokens(" ".join(a))[:4] + ["next"])
                + " "
            )
            ans = a
    replay = [
        (q, a) for q, a in replay if q.split(" next ")[-1] not in omit and q not in omit
    ]
    return replay, v, o


def recover(name, steps=2400):
    replay, v, o = sample()
    base = load("chat" + name)
    s = t.load(C / ("chat" + name + ".pt"), weights_only=True)
    m = Student(base["width"], v, o)
    m.load_state_dict(s["snap"])
    assert v == base["inputs"] and o == base["outputs"]
    mask = t.zeros((len(o), len(o)), dtype=t.bool)
    for i, g in enumerate(base["routes"]):
        mask[i, g] = True
    X, p, y, r = pack(replay, v, o)
    opt = t.optim.AdamW(m.parameters(), lr=0.0016, weight_decay=0.001)
    t.manual_seed(216)
    st = time.monotonic()
    pos = 0
    for i in range(steps):
        ix = t.randint(len(X), (40,))
        opt.param_groups[0]["lr"] = 0.0016 * (0.15 + 0.85 * (1 - i / steps))
        valid = y[ix] >= 0
        a, g, w, b = m.weights(8)
        x = t.zeros(len(ix), m.head.shape[1])
        hs = []
        for aa, gg in zip(a[X[ix]].unbind(1), g[X[ix]].unbind(1)):
            x = x * gg + aa
            hs.append(x)
        u, j = valid.nonzero(as_tuple=True)
        z = F.linear(t.stack(hs, 1)[u, p[ix][u, j]].relu(), w, b)
        z = z.masked_fill(~mask[r[ix][u, j]], -1000)
        loss = F.cross_entropy(z, y[ix][valid])
        opt.zero_grad(set_to_none=True)
        loss.backward()
        t.nn.utils.clip_grad_norm_(m.parameters(), 2)
        opt.step()
        pos += int((X[ix] >= 0).sum())
    a, g, w, b = m.weights(8)

    def ints(x, s):
        return (x.detach() * s).round().int().tolist()

    res = dict(
        base, add=ints(a, 32), gate=ints(g, 127), head=ints(w, 32), bias=ints(b, 1024)
    )
    (P / ("replay" + name + ".json.gz")).write_bytes(
        gzip.compress(json.dumps(res, separators=(",", ":")).encode(), mtime=0)
    )
    stat = dict(
        sequences=len(replay), positions=pos, steps=steps, seconds=time.monotonic() - st
    )
    t.save(
        dict(model=m.state_dict(), opt=opt.state_dict(), rng=t.get_rng_state(), **stat),
        C / ("replay" + name + ".pt"),
    )
    (B / ("replay" + name + ".json")).write_text(json.dumps(stat, indent=2) + "\n")
    print(name, stat, flush=True)


def score(prefix, n):
    m = ready(load(prefix + n))
    m["writer"] = writer()
    c = Chat(m)
    hits = [int(bool(re.search(k, c.turn(q).lower()))) for q, k in next(dev())]
    exact = sum(Chat(m).turn(q) == a for q, a in read("dev"))
    return dict(
        total=sum(hits) + exact,
        memory=sum(hits[10:18]),
        dialogue=sum(hits),
        exact=exact,
    )


if __name__ == "__main__":
    for n in NAMES:
        recover(n)
        print(n, {k: score(k, n) for k in ["chat", "bridge", "replay"]}, flush=True)
