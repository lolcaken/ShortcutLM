from fast.train import *
from v2.transfer import challenge
from training.tokenizer import encode
import re, csv


def load(name):
    return json.loads(Path("models", name, "model.json").read_text())


def predict(cfg, q, trace=None):
    vocab = cfg["v"]
    out = cfg["out"]
    h = [0.0] * cfg["d"]
    ans = []

    def update(i):
        for k, (b, g) in enumerate(zip(cfg["offset"][i], cfg["gate"][i])):
            h[k] = b + h[k] * g

    for w in re.findall("[a-z0-9]+", q.lower()):
        if w in vocab:
            update(vocab.index(w))
    for step in range(5):
        z = [
            b + sum(max(0, a) * w for a, w in zip(h, row))
            for b, row in zip(cfg["bias"], cfg["head"])
        ]
        if trace is not None:
            trace.append(z)
        i = sum((1 << j) for j in range(8) if z[j] > 0)
        if i >= len(out):
            break
        ans.append(out[i])
        if z[8] > 0:
            break
        update(len(vocab) + i)
    return " ".join(ans)


if __name__ == "__main__":
    for source, key in [("answers", "main"), ("transfer", "transfer")]:
        with open("benchmarks/" + source + ".tsv") as file:
            rows = list(csv.reader(file, delimiter="\t"))
        q = 1 if key == "main" else 0
        for name in sizes:
            m = load(name)
            rows[0].append(name)
            good = invalid = 0
            for r in rows[1:]:
                a = predict(m, r[q])
                r.append(a)
                good += a == r[q + 1]
                invalid += not a
            print(key, name, good, len(rows) - 1, invalid, flush=True)
        with open("benchmarks/fast-" + key + ".tsv", "w") as f:
            csv.writer(f, delimiter="\t", lineterminator="\n").writerows(rows)
    for name in sizes:
        m = load(name)
        print(
            name,
            [
                m[k]
                for k in [
                    "step",
                    "d",
                    "validation",
                    "positions",
                    "parameters",
                    "seconds",
                    "rows",
                ]
            ],
            len(m["out"]),
            len(m["v"]),
        )
        for q in [
            "hello",
            "what color is grass",
            "what is the capital of france",
            "how are you",
            "is 4 greater than 3",
            "what is your name",
        ]:
            print(q, predict(m, q))
