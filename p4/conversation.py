"""Additional training pass from frozen student checkpoints. No external runtime."""

from p4.train import *
from p4.memory import ask, teach
from p4.runtime import load
import gzip
from torch.nn.utils.rnn import pad_sequence
from collections import Counter


def extra():
    r = random.Random(246)
    pub = json.loads((C / "public.json").read_text())
    frozen = load("Nano")
    held = {norm(q) for n in ("blind", "probes") for _, q, _ in read(n)}
    held.update(norm(q) for q, a in read("dev"))
    held.update(
        json.loads(line)[0] for line in (P / "valid.jsonl").read_text().splitlines()
    )
    docs = []
    pairs = []
    rows = []
    dev = []

    def add(q, a, target=rows):
        q = norm(q)
        if (
            q
            and q not in held
            and q.split(" next ")[-1] not in held
            and len(tokens(q)) <= 32
        ):
            target.append((q, a))

    core = [
        tuple(json.loads(s))
        for f in ["train", "recovery"]
        for s in (P / (f + ".jsonl")).read_text().splitlines()
    ]
    for q, a in core:
        if q in held:
            continue
        if q.split(" next ")[-1] in held:
            continue
        if " next " not in q or a.startswith("#") or r.random() < 0.4:
            rows.append((q, a))
    dialogs = pub["dialogs"]
    # Keep response polarity, grammar and case. Training-only lightweight subword vocabulary.
    for q, a, n in dialogs:
        add(q, a)
    for s in pub["docs"]:
        words = s.split()
        add(" ".join(words[:3]), " ".join(words[3:]), docs)
    for q, a, b in pub["prefs"]:
        if q not in held:
            pairs.append((q, a, b))

    def prefix():
        q, a, _ = r.choice(dialogs)
        return " ".join(tokens(q)[-5:] + ["rr"] + tokens(a)[:4] + ["next"]) + " "

    def turn(q, a):
        for _ in range(4):
            add(prefix() + q, a)
        add(q, a)

    for i, group in enumerate(ask):
        for key in group.split(";"):
            for pre in (
                "",
                "please ",
                "ok ",
                "wait ",
                "now ",
                "tell me ",
                "can you tell me ",
                "hey ",
                "and ",
                "so ",
                "remind me ",
                "quick question ",
                "again ",
            ):
                # Labels denote relative attention heads, never strings for an individual person.
                q = pre + key
                for _ in range(3):
                    add(prefix() + q, "!m" + str(i))
                add(q, "!m" + str(i))
                add("user " + q, "!m" + str(i))
            for lead in ("well", "really", "hey again"):
                add(prefix() + lead + " " + key, "!m" + str(i), dev)
    for i, group in enumerate(teach):
        for lead in group.split(";"):
            for k in range(35):
                name = "".join(r.choices("abcdefhijklmnostruvwy", k=r.randrange(4, 9)))
                q = (
                    r.choice(
                        [
                            "",
                            "no ",
                            "actually ",
                            "well ",
                            "hi ",
                            "i am fine ",
                            "hello ",
                            "just remember ",
                            "please remember ",
                            "sorry ",
                        ]
                    )
                    + lead
                    + " "
                    + name
                )
                a = [
                    "Nice to meet you!",
                    "What do you like about it?",
                    "Got it.",
                    "Got it.",
                    "That is a nice name.",
                    "Got it.",
                    "Got it.",
                    "Got it.",
                ][i]
                add(q if k % 3 == 0 else prefix() + q, a)
    for qs, a in [
        (
            "what is python;what is python used for;what does python do;python programming;explain python;describe python;what is the python language",
            "Python is a programming language used to write software.",
        ),
        (
            "what is programming;what is coding;explain code;how does programming work",
            "Programming means writing instructions for a computer.",
        ),
        (
            "what is a language model;explain language models;what does a language model do",
            "A language model learns to predict text.",
        ),
        (
            "what is a planet;define planet;what does planet mean",
            "A planet is a world that orbits a star.",
        ),
        (
            "how are you doing;how are things;how is your day;how you doing",
            "I am doing well, thanks!",
        ),
        (
            "what do you like;do you like anything;do you have hobbies;what are your hobbies",
            "I do not have personal preferences.",
        ),
        (
            "what do you know about me;do you know who i am;what can you remember",
            "I can remember a few things you tell me.",
        ),
        (
            "that is wrong;you made a mistake;that is not right;you are wrong",
            "Sorry. Can you tell me what I got wrong?",
        ),
        (
            "tell me about water;why do humans need water",
            "Our bodies need water to work.",
        ),
        ("what is a laptop;describe a laptop", "A laptop is a portable computer."),
        (
            "what is a pet;tell me about pets",
            "A pet is an animal that lives with people.",
        ),
        ("what is light;explain light", "Light is a form of energy."),
        ("i do not know;idk;no idea;not really", "That is okay."),
        (
            "can you give an example;what are you talking about;can you clarify;please explain more",
            "What topic should I explain?",
        ),
    ]:
        for q in qs.split(";"):
            for pre in ["", "well ", "hey ", "okay ", "please ", "can you tell me "]:
                turn(pre + q, a)
    # Conversation switching remains an autoregressive training task.
    for q, a in r.sample(core, 9000):
        if " next " not in q and not a.startswith("#"):
            add(prefix() + q, a)
    for q, a in r.sample(core, 5000):
        if " next " not in q and not a.startswith("#"):
            add("user " + q, a)
    # Curriculum replay. Avoid drowning out short forms with longer public utterances.
    for q, a in r.sample(core, 5000):
        if " next " not in q and not a.startswith("#"):
            add(q, a)
    # Rare new words use short pieces. Existing teacher-aligned pieces keep their IDs.
    base = set(frozen["outputs"])
    freq = Counter(w for q, a in rows + docs for w in a.split())

    def sub(a):
        result = []
        for w in a.split():
            if w in base or w.startswith("!m") or freq[w] >= 6:
                result.append(w)
                continue
            first = True
            for p in re.findall(r"[A-Za-z0-9]{1,3}|[^A-Za-z0-9]", w):
                result.append(("" if first else "_") + p)
                first = False
        return result

    def conv(rows):
        return [(q, sub(a)) for q, a in rows if len(sub(a)) <= 20]

    rows = conv(rows)
    docs = conv(docs)
    dev = conv(dev)
    vocab = frozen["inputs"]
    out = frozen["outputs"]
    wc = Counter(w for q, a in rows + docs for w in tokens(q))
    v = vocab + sorted(w for w in wc if wc[w] >= 2 and w not in vocab)
    o = out + sorted(set(w for q, a in rows + docs for w in a) - set(out))
    return rows, docs, dev, pairs, v, o, sub


def pack(rows, v, o):
    vi = {w: i for i, w in enumerate(v)}
    oi = {w: i for i, w in enumerate(o)}
    X = []
    P = []
    Y = []
    R = []
    for q, a in rows:
        x = [vi.get(w, 0) for w in tokens(q)]
        y = [oi.get(w, 0) for w in a]
        X.append(t.tensor(x + [len(v) + i for i in y]))
        P.append(t.arange(len(x) - 1, len(x) + len(y)))
        Y.append(t.tensor(y + [0]))
        R.append(t.tensor([0] + y))
    return [
        pad_sequence(z, True, padding_value=p)
        for z, p in zip([X, P, Y, R], [-1, -1, -1, 0])
    ]


def train(name, steps):
    start = time.monotonic()
    t.manual_seed(884)
    rows, docs, dev, pairs, v, o, sub = extra()
    base = load(name)
    d = base["width"]
    nv = len(base["inputs"])
    no = len(base["outputs"])
    model = Student(d, v, o)
    with t.no_grad():
        init = t.load(C / ("tuned" + name + ".pt"), weights_only=True)["beststate"]
        for k in ("add", "gate"):
            m = getattr(model, k)
            m[:nv].copy_(init[k][:nv])
            m[len(v) : len(v) + no].copy_(init[k][nv:])
        model.head[:no].copy_(init["head"])
        model.bias[:no].copy_(init["bias"])
    # Warm-start language recovery, then full-sequence SFT with replay.
    idx = {w: i for i, w in enumerate(o)}
    groups = [set(r) for r in base["routes"]] + [set() for _ in range(len(o) - no)]
    for q, a in rows:
        yy = [0] + [idx[w] for w in a] + [0]
        for i, j in zip(yy, yy[1:]):
            groups[i].add(j)
    mask = t.zeros(len(o), len(o), dtype=t.bool)
    for i, g in enumerate(groups):
        if i:
            g.add(0)
        for w in ("the", "a", "is", "I"):
            if len(g) < 4:
                g.add(idx[w])
        mask[i, sorted(g)] = True
    general = [(q, a.split()) for q, a in read("dev")]
    devpack = pack(dev + general, v, o)
    order = pack(rows, v, o)
    recovery = pack(docs, v, o)
    print(name, len(rows), len(docs), len(v), len(o), len(groups[0]), flush=True)

    def score(batch, ix, language=False, grad=True):
        X, p, y, r = [w[ix] for w in batch]
        use = y >= 0
        if grad:
            sup = t.rand(X.shape) < 0.018
            X = X.masked_fill(sup & (X > 0) & (X < len(v)), 0)
        a, g, w, b = model.weights(8)
        # Time loop updates only live recurrent states. Project supervised steps only.
        x = t.zeros(len(ix), d)
        hs = []
        for aa, gg in zip(a[X].unbind(1), g[X].unbind(1)):
            x = aa + gg * x
            hs.append(x)
        i, j = use.nonzero(as_tuple=True)
        z = F.linear(t.stack(hs, 1)[i, p[i, j]].relu(), w, b)
        if not language:
            z = z.masked_fill(~mask[r[i, j]], -1000)
        return z, y[i, j], i

    @t.no_grad()
    def evaluate():
        z, y, i = score(devpack, t.arange(len(dev) + len(general)), grad=False)
        wrong = set(i[z.argmax(1) != y].tolist())
        return [
            float(F.cross_entropy(z, y)),
            len(dev) - sum(k < len(dev) for k in wrong),
            len(general) - sum(k >= len(dev) for k in wrong),
        ]

    # Negative examples are other in-vocabulary next words, including premature EOS.
    opt = t.optim.AdamW(model.parameters(), lr=0.012, weight_decay=0.002)
    path = C / ("chat" + name + ".pt")
    pos = 0
    best = 1e9
    log = []
    failed = 0
    seconds = 0
    old = 0
    if path.exists():
        z = t.load(path, weights_only=True)
        assert z["steps"] == steps and z["v"] == v and z["o"] == o
        model.load_state_dict(z["model"])
        opt.load_state_dict(z["opt"])
        t.set_rng_state(z["rng"])
        log = z["history"]
        best = z["best"]
        snap = z["snap"]
        old = z["step"]
        seconds = z["seconds"]
        pos = z["positions"]
        beststep = z["beststep"]
    # Use response comparisons to calibrate a margin on paired first-piece preferences.
    preferences = [
        (q, sub(a)[0], sub(b)[0])
        for q, a, b in pairs
        if sub(a)[0] in idx and sub(b)[0] in idx and sub(a)[0] != sub(b)[0]
    ]
    # Additional contrastive pairs train against mixing up distinct relations.
    for j in range(10):
        for q in ask[j].split(";"):
            preferences.append((q, "!m" + str(j), "!m" + str((j + 1) % 10)))
    pref = pack([(q, [a]) for q, a, b in preferences], v, o)
    loser = t.tensor([idx[b] for q, a, b in preferences])
    for k in range(old + 1, steps + 1):
        lang = k <= 80
        batch = recovery if lang else order
        ix = t.randint(len(batch[0]), (24 if lang else 42,))
        opt.param_groups[0]["lr"] = (
            0.002
            if lang
            else 0.012 * (0.12 + 0.88 * (1 + math.cos(math.pi * k / steps)) / 2)
        )
        z, y, i = score(batch, ix, lang)
        loss = F.cross_entropy(z, y)
        if k > steps * 0.72 and k % 3 == 0:
            pick = t.randint(len(preferences), (14,))
            f = model(pref[0][pick], pref[1][pick], 8)[:, 0]
            ind = t.arange(len(pick))
            loss = (
                loss
                + 0.04
                * F.softplus(2 - f[ind, pref[2][pick, 0]] + f[ind, loser[pick]]).mean()
            )
        opt.zero_grad(set_to_none=True)
        loss.backward()
        t.nn.utils.clip_grad_norm_(model.parameters(), 2.0)
        opt.step()
        pos += int((batch[0][ix] >= 0).sum())
        if k % 400 == 0 or k == steps:
            result = evaluate()
            log.append([k, *result])
            metric = result[0] - 0.007 * result[2]
            if metric < best and k >= 0.75 * steps:
                best = metric
                snap = {w: x.detach().clone() for w, x in model.state_dict().items()}
                beststep = k
            if k < steps * 0.75:
                snap = None
                beststep = 0
            print(name, k, result, round(time.monotonic() - start, 2), flush=True)
            t.save(
                dict(
                    model=model.state_dict(),
                    opt=opt.state_dict(),
                    rng=t.get_rng_state(),
                    step=k,
                    steps=steps,
                    positions=pos,
                    seconds=seconds + time.monotonic() - start,
                    history=log,
                    best=best,
                    beststep=beststep,
                    snap=snap,
                    v=v,
                    o=o,
                ),
                path.with_suffix(".tmp"),
            )
            path.with_suffix(".tmp").replace(path)
    model.load_state_dict(snap)
    a, g, w, b = model.weights(8)

    def ints(x, s):
        return (x.detach() * s).round().int().tolist()

    res = dict(
        base,
        inputs=v,
        outputs=o,
        add=ints(a, 32),
        gate=ints(g, 127),
        head=ints(w, 32),
        bias=ints(b, 1024),
        routes=[sorted(g) for g in groups],
        params=sum(p.numel() for p in model.parameters()),
    )
    dump = json.dumps(res, separators=(",", ":")).encode()
    (P / ("chat" + name + ".json.gz")).write_bytes(gzip.compress(dump, mtime=0))
    report = dict(
        steps=steps,
        selected=beststep,
        positions=pos,
        seconds=t.load(path, weights_only=True)["seconds"],
        width=d,
        inputs=len(v),
        outputs=len(o),
        slots=10,
        parameters=res["params"],
        history=log,
        preference_pairs=len(preferences),
        general=len(general),
        memory_dev=len(dev),
        sft=len(rows),
        docs=len(docs),
    )
    (B / ("chat" + name + ".json")).write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    for name in sys.argv[1:]:
        train(name, dict(Nano=3600, Micro=4000, Experimental=4400)[name])
