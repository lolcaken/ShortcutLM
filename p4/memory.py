"""Linear temporal neural writer, optimized to skip provably inactive positions."""

from p4.data import *
from collections import Counter

C = Path(".cache/p4")
B = Path("benchmarks/p4")
# Labelled training utterances. Order is the output channel index.
teach = [
    "my name is;call me;my first name is;i am called;actually call me;you can call me;i go by;my real name is;my nickname is",
    "i like;i love;i enjoy;my hobby is;i really like;i prefer;my new hobby is;my interest is;i am into;i am interested in;i also like;my favourite activity is",
    "my favorite color is;my favourite colour is;my favorite colour is;my favourite color is;my new color is;my color is;my new favourite colour is;my preferred color is",
    "i live in;i moved to;my city is;i am from;i now live in;i have moved to;i relocated to;my new city is;my home is in",
    "my dog is called;my cat is called;my pet is named;my dog is named;my cat is named;my pet is called;my dog s name is;my cat s name is;my puppy is called;my kitten is named;my dog is;my cat is",
    "i dislike;i hate;i do not like;i don t like;i never liked;i do not enjoy;i don t enjoy;i cannot stand;i really dislike",
    "my friend is called;my friend is named;my friend s name is;my best friend is;my friend is;my sister is called;my brother is called;my pal is called",
    "my friend likes;my friend loves;she likes;he likes;they like;my friend enjoys;she enjoys;he enjoys;my friend prefers;she loves;he loves",
]
ask = [
    "what is my name;what am i called;do you remember my name;say my name;what was my name;can you recall my first name;who am i;what did i ask you to call me;what should you call me;my name please;remind me of my name",
    "what do i like;what do i enjoy;what is my hobby;what do i love;what do i prefer;what am i interested in;what is my new hobby;what activity do i like;what did i say i like",
    "what is my favorite color;what colour do i like;what is my favourite colour;what is my color;what is my preferred color;what color do i prefer;what is my favorite colour;which color do i like",
    "where do i live;where am i from;what city do i live in;what is my city;where did i move to;which city is my home;what is my current city",
    "what is my pet called;what s my dog s name;what is my cat named;what did i name my dog;what is my puppy called;what is my pet s name;what is the name of my dog;what is my cat called;what is my dog named",
    "what do i dislike;what don t i like;what do i hate;what do i not like;what can t i stand;what do i not enjoy",
    "what is my friend called;what is my friend s name;what did i call my friend;who is my friend;what is my sister called;what is his name;what is her name",
    "what does my friend like;what does she enjoy;what does he like;what do they like;what does my friend love;what does she like;what is his hobby;what is her hobby;what does he enjoy",
    "where did i live before;which city did i leave;what was my previous city;what city was i in before;where did i live first;what was my old city",
    "what was my original favorite color;what was my previous color;what colour did i like before;what was my old favorite color;what was my first color",
]


def data():
    rng = random.Random(3110)
    rest = json.loads((C / "public.json").read_text())["negative_context"]
    examples = []
    for i, line in enumerate(teach):
        for lead in line.split(";"):
            for pre in [
                "",
                "by the way",
                "actually",
                "no",
                "yes",
                "just so you know",
                "hey",
                "hello there",
                "please remember",
                "correction",
                "i changed my mind",
                "today",
                "hi",
                "oh",
                "remember that",
                "in fact",
            ]:
                s = tokens(pre + " " + lead)
                examples.append((s + ["zorig"], {len(s): i}))
    for s in [
        "what is my name now",
        "the sky is blue",
        "my name is not jo",
        "i would like help",
        "what is your name again",
        "i am happy today",
        "what do i like best",
        "what does my friend like now",
        "what is my favorite color again",
        "i like to read",
        "i like it",
        "what is it like in spring",
        "i am not from paris",
        "please tell me a joke",
        "i live with my friend",
        "i have a dog",
        "it is an animal",
        "call me by my name",
        "my dog is not green",
        "i do not live in london",
        "my favorite color is not red",
        "i do not like the cold",
        "i am not called zoe",
        "what do you think i like today",
        "it is a nice day",
    ]:
        examples.extend([(tokens(s), {})] * 17)
    for i, line in enumerate(teach):
        for lead in line.split(";"):
            for item in (
                "food travel cycling music coffee dogs art school coding hiking games reading history running painting books puzzles soccer ice dancing flowers cars"
            ).split():
                seq = tokens(lead + " " + item)
                examples.append((seq, {len(seq) - 1: i}))
    for s in rest:
        examples.append((tokens(s), {}))
    for line in ask:
        for q in line.split(";"):
            examples.extend([(tokens(q + " please"), {})] * 10)
    return examples


def train():
    import torch as t
    from torch.nn import functional as F

    t.set_num_threads(1)
    t.manual_seed(752)
    examples = data()
    # Ordered 4-token receptive field, including the candidate value.
    c = Counter(w for seq, _ in examples for w in seq)
    lex = ["~"] + sorted(w for w in c if c[w] >= 7 and w != "zorig")
    ids = {w: i for i, w in enumerate(lex)}
    xs = []
    ys = []
    for seq, labels in examples:
        seq = [0] * 4 + [ids.get(w, 0) for w in seq]
        for j in range(len(seq) - 4):
            xs.append(seq[j : j + 5])
            ys.append(labels.get(j, -1) + 1)
    x = t.tensor(xs)
    y = t.tensor(ys)
    emb = t.nn.Embedding(len(lex), 5 * 8)
    t.nn.init.zeros_(emb.weight)
    opt = t.optim.AdamW(emb.parameters(), lr=0.125, weight_decay=0.015)
    positive = (y > 0).nonzero().flatten()

    def logits(z):
        return emb(z).view(-1, 5, 5, 8).diagonal(dim1=1, dim2=2).sum(-1) - 4

    for k in range(1350):
        ix = t.cat(
            [t.randint(len(x), (384,)), positive[t.randint(len(positive), (96,))]]
        )
        z = x[ix].clone()
        z[-84:, 4] = t.randint(len(lex), (84,))
        score = logits(z)
        loss = F.binary_cross_entropy_with_logits(
            score, F.one_hot(y[ix], 9)[:, 1:].float()
        )
        opt.zero_grad()
        loss.backward()
        opt.step()
    raw = (emb.weight.detach().view(-1, 5, 8) * 8).round().clamp(-127, 127).int()
    # For each last pair, pool the remaining temporal contributions at run time.
    m = dict(words={w: r.tolist() for w, r in zip(lex, raw)}, bias=-32, threshold=0)
    truth = right = fp = 0
    for seq, labs in examples:
        pred = tags(m, seq)
        truth += len(labs)
        right += sum(labs.get(i) == v for i, v in pred.items())
        fp += sum(labs.get(i) != v for i, v in pred.items())
    print("writer", len(lex), truth, right, fp)
    (P / "writer.json.gz").write_bytes(
        __import__("gzip").compress(
            json.dumps(m, separators=(",", ":")).encode(), mtime=0
        )
    )
    (B / "writer.json").write_text(
        json.dumps(
            dict(
                steps=1350,
                training_labels=truth,
                training_correct=right,
                false_writes=fp,
                words=len(lex),
                positions=len(xs),
            ),
            indent=2,
        )
        + "\n"
    )


def tags(m, seq):
    weights = m["words"]
    unknown = weights["~"]
    xx = [unknown] * 4 + [weights.get(w, unknown) for w in seq]
    result = {}
    for i in range(len(seq)):
        z = [m["bias"] + sum(xx[i + j][j][k] for j in range(5)) for k in range(8)]
        if max(z) > m["threshold"]:
            result[i] = z.index(max(z))
    return result


def update(m, mem, q):
    out = mem.copy()
    seq = tokens(q)
    for i, k in tags(m, seq).items():
        if out[k] != seq[i] and k in (2, 3):
            out[11 - k] = out[k]
        out[k] = seq[i]
    return out


def writer():
    return json.loads(
        __import__("gzip").decompress((P / "writer.json.gz").read_bytes())
    )


if __name__ == "__main__":
    train()
