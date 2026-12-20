"""Quantization-aware adaptation with short queries and varied nouns."""

from v4.train import *
from v4.build import load_model


def extra():
    base, _ = data()
    rows = {}

    def add(q, a):
        rows.setdefault(q, a)

    for q, a in base:
        if q.startswith("what kind of thing is a ") or q.startswith("define "):
            x = q.split()[-1]
            for form in [
                x,
                f"a {x}",
                f"name the group of a {x}",
                f"what class does a {x} belong to",
                f"what is the type of a {x}",
                f"what type is the {x}",
                f"which kind of thing is the {x}",
                f"which group does the {x} belong to",
                f"the {x} is what kind of thing",
                f"is a {x} what kind of thing",
                f"what sort of thing is a {x}",
            ]:
                add(form, a)
    for (
        x
    ) in "clock bike tree chair door plate table cake bread flower train pen window phone pillow sock lamp shoe".split():
        for y, z in [
            ("water", "wet"),
            ("rain", "wet"),
            ("fire", "hot"),
            ("sun", "warm"),
            ("ice", "cold"),
            ("snow", "cold"),
        ]:
            for f in [
                f"the {x} in {y} gets",
                f"the {x} left in the {y} gets",
                f"the {x} in the {y} becomes",
                f"a {x} left in {y} gets",
                f"if you put a {x} in {y} it gets",
                f"the {x} in the {y} feels",
                f"what happens when the {x} is in the {y}",
            ]:
                add(f, z)
    for x in "girl man lady student child bird horse dog cat".split():
        for y in "runs sleeps plays drinks sits eats jumps reads sings walks".split():
            for f in [
                f"now a {x} {y}",
                f"now the little {x} {y}",
                f"this {x} {y}",
                f"the {x} {y} now",
            ]:
                add(f, "it " + y)
    for (
        w
    ) in "hey yo hello hi heyy heyyy heyyyy sup wassup hola helo hiya greetings howdy".split():
        for p in [
            "",
            " dude",
            " bro",
            " friend",
            " man",
            " world",
            " chat",
            " bot",
            " buddy",
            " guys",
            " again",
            " there",
            " model",
            " today",
            " new friend",
            " my friend",
            " there friend",
            " there buddy",
            " mate",
            " you",
        ]:
            add(w + p, "hello there")
    for x in [
        "what",
        "why",
        "where",
        "who",
        "when",
        "which",
        "how",
        "more",
        "really",
        "no idea",
        "tell me more",
        "what do you mean",
        "huh",
        "no",
        "yes",
        "maybe",
        "what now",
        "hmm",
        "why is that",
        "idk",
        "i dont know",
        "what else",
        "i do not know",
        "nothing",
    ]:
        for p in ["", "ok ", "well ", "but ", "so "]:
            add(p + x, "i do not know")
    for w in ["bro", "bruh", "dude", "friend", "chat", "bot", "pal"]:
        add(w, "hello there")
    for q, a in [
        ("i love you", "that is good"),
        ("can you help", "yes i can"),
        ("hello how are you", "i am fine"),
        ("what do you do", "i can help"),
        ("do you understand", "i can help"),
        ("tell me about yourself", "i am a model"),
        ("how is it going", "i am fine"),
        ("what s up", "hello there"),
        ("you there", "i am here"),
        ("goodbye", "good bye"),
        ("how are things", "i am fine"),
        ("my name", "i do not know"),
    ]:
        for p in ["", "hey ", "yo ", "hi ", "well ", "please ", "so "]:
            for t0 in ["", " now", " bro", " today", " friend", " dude"]:
                add(p + q + t0, a)
    held = banned()
    return [(q, a) for q, a in rows.items() if q not in held and q not in dict_base]


def refine(name):
    m = load_model(name)
    d = m["d"]
    v = m["v"]
    out = m["out"]
    if m.get("refinement"):
        return
    t.set_num_threads(1)
    t.manual_seed(900)
    ix = {w: i for i, w in enumerate(v)}
    raw = t.tensor([list(m["rows"][w]) for w in v], dtype=t.float32)
    raw[:, :d] = (raw[:, :d] - 50) / 10
    raw[:, d:] /= 70
    base, val = data()
    additions = extra()
    # Rehearse fallback behavior.
    additions += [
        (c + "zzunknown", "i do not know") for c in string.ascii_lowercase
    ] + [("🤔", "i do not know")]
    tr, targets, weights = make_examples(base + additions, ix, out)
    va, vt, _ = make_examples(val, ix, out)
    active = t.cat([tr.flatten(), va.flatten()]).unique()[1:]
    remap = t.zeros(len(v) + 1, dtype=t.long)
    remap[active] = t.arange(1, len(active) + 1)
    tr = remap[tr]
    va = remap[va]
    original = t.cat([t.zeros(1, 2 * d), raw[active]])
    emb = nn.Embedding.from_pretrained(original.clone(), freeze=False, padding_idx=0)
    W = t.tensor(m["head"])
    B = t.tensor(m["bias"])

    def forward(x):
        a, g = emb(x).chunk(2, -1)
        with t.no_grad():
            u, w = quant(a, g)
        a = a + (u - a).detach()
        g = g + (w - g).detach()
        g = t.where(x[:, :, None] == 0, 1.0, g)
        h = a[:, 0]
        for j in range(1, x.size(1)):
            h = h * g[:, j] + a[:, j]
        return h.relu() @ W.T + B

    opt = t.optim.Adam([emb.weight], lr=0.012)
    steps = 1700
    schedule = t.optim.lr_scheduler.CosineAnnealingLR(opt, steps)
    weights[-sum(len(a.split()) for q, a in additions) :] *= 3
    samples = t.multinomial(weights, steps * 160, replacement=True).view(steps, 160)
    start = time.monotonic()
    best = 1e8
    for i, b in enumerate(samples):
        opt.zero_grad()
        loss = (
            nn.functional.binary_cross_entropy_with_logits(forward(tr[b]), targets[b])
            + 0.02 * (emb.weight - original).square().mean()
        )
        loss.backward()
        opt.step()
        schedule.step()
        if i % 100 == 99:
            with t.no_grad():
                loss = (
                    nn.functional.binary_cross_entropy_with_logits(
                        forward(va), vt
                    ).item()
                    + 0.15
                    * nn.functional.binary_cross_entropy_with_logits(
                        forward(tr[b]), targets[b]
                    ).item()
                )
                if loss < best:
                    best = loss
                    chosen = emb.weight[1:].clone()
                    idx = i + 1
    raw[active] = chosen
    a, g = quant(*raw.chunk(2, -1))
    packed = (
        t.cat([(a * 10 + 50).round(), (g * 70).round()], 1).byte().numpy().tobytes()
    )
    path = Path("models", name)
    (path / "rows.bin").write_bytes(packed)
    m.pop("rows")
    m.update(
        digest=hashlib.sha256(packed).hexdigest(),
        refinement=dict(
            steps=steps,
            selected=idx,
            extra=len(additions),
            seconds=time.monotonic() - start,
        ),
    )
    (path / "model.json").write_text(json.dumps(m, separators=(",", ":")))
    print(name, m["refinement"], flush=True)


dict_base = dict(data()[0])
if __name__ == "__main__":
    for name in plans:
        refine(name)
