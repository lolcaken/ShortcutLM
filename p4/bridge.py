"""Teach the same relationship with multiple histories, including a different antecedent."""

from p4.conversation import *


def recover(name, steps=1800):
    rows, _, _, _, v, o, sub = extra()
    s = t.load(C / ("chat" + name + ".pt"), weights_only=True)
    assert s["v"] == v and s["o"] == o
    base = load("chat" + name)
    rng = random.Random(456)
    m = Student(base["width"], v, o)
    m.load_state_dict(s["snap"])
    protected = {norm(q) for n in ("blind", "probes") for _, q, _ in read(n)}
    protected.update(norm(q) for q, a in read("dev"))
    protected.update(
        json.loads(l)[0] for l in (P / "valid.jsonl").read_text().splitlines()
    )
    replay = rng.sample(rows, 14000)

    def add(q, a):
        if q not in protected and q.split(" next ")[-1] not in protected:
            replay.append((q, a))

    facts = []
    for q, a in rows:
        if (
            " next " not in q
            and len(tokens(q)) <= 8
            and 4 <= len(a) <= 11
            and a[0]
            not in ["I", "My", "You", "Hello!", "What", "Nice", "Why", "Sure!", "That"]
            and not any(w.startswith(("#", "!", "_")) for w in a)
        ):
            facts.append((q, a))

    def ctx(q, a):
        return (
            " ".join(tokens(q)[-5:] + ["rr"] + tokens(" ".join(a))[:4] + ["next"]) + " "
        )

    for _ in range(3100):
        q, a = rng.choice(facts)
        add(
            ctx(q, a)
            + rng.choice(
                [
                    "tell me more",
                    "how does it work",
                    "say that again",
                    "explain more simply",
                    "tell me again",
                    "please explain that",
                    "what does that mean",
                    "can you repeat that",
                    "explain that again",
                    "how come",
                    "make it simple",
                    "say it again",
                ]
            ),
            a,
        )
    for i, g in enumerate(ask):
        for q in g.split(";"):
            for _ in range(9):
                k = rng.randrange(10)
                old = rng.choice(ask[k].split(";"))
                add(
                    ctx(
                        old,
                        [
                            rng.choice(
                                [
                                    "ada",
                                    "purple",
                                    "blue",
                                    "dog",
                                    "football",
                                    "kim",
                                    "green",
                                    "john",
                                ]
                            )
                        ],
                    )
                    + q,
                    ["!m" + str(i)],
                )
            for _ in range(5):
                prev, ans = rng.choice(rows)
                add(ctx(prev, ans) + q, ["!m" + str(i)])
    for _ in range(4700):
        prev, ans = rng.choice(rows)
        q, a = rng.choice(rows)
        if " next " not in q and (a[0] not in ("!m0", "!m1") or rng.random() < 0.5):
            add(ctx(prev, ans) + q, a)
    lookup = {w: i for i, w in enumerate(o)}
    mask = t.zeros((len(o), len(o)), dtype=t.bool)
    for i, g in enumerate(base["routes"]):
        mask[i, g] = True
    X, p, y, r = pack(replay, v, o)
    opt = t.optim.AdamW(m.parameters(), lr=0.006, weight_decay=0.001)
    t.manual_seed(216)
    st = time.monotonic()
    pos = 0
    for i in range(steps):
        ix = t.randint(len(X), (40,))
        opt.param_groups[0]["lr"] = 0.006 * (0.15 + 0.85 * (1 - i / steps))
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
    (P / ("bridge" + name + ".json.gz")).write_bytes(
        gzip.compress(json.dumps(res, separators=(",", ":")).encode(), mtime=0)
    )
    stat = dict(
        sequences=len(replay), positions=pos, steps=steps, seconds=time.monotonic() - st
    )
    t.save(
        dict(model=m.state_dict(), opt=opt.state_dict(), rng=t.get_rng_state(), **stat),
        C / ("bridge" + name + ".pt"),
    )
    (B / ("bridge" + name + ".json")).write_text(json.dumps(stat, indent=2) + "\n")
    print(name, stat, flush=True)


if __name__ == "__main__":
    for name in sys.argv[1:]:
        recover(name)
