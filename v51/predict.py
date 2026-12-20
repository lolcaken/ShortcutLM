from v51.spec import *
import math


def predict(m, q, limit=16, temperature=0, draw=1_000_000, trace=None):
    d = m["d"]
    ix = m["rows"]
    h = [0.0] * d

    def update(row):
        for k in range(d):
            h[k] = h[k] * row[d + k] / 70 + row[k] - 50

    for row in encode(q, ix):
        update(row)
    tokens = []
    for _ in range(limit):
        hid = [max(0, h[i] + h[i - 1] * m["mix"][i]) / 10 for i in range(d)]
        z = [
            b + sum(x * w for x, w in zip(hid, weights))
            for weights, b in zip(m["head"], m["bias"])
        ]
        if trace != None:
            trace.append(z)
        code = sum(1 << k for k, x in enumerate(z[:11]) if x > 0)
        if temperature:
            k = min(range(11), key=lambda k: abs(z[k]))
            if draw <= 1000000 / (1 + math.exp(min(40, abs(z[k]) / temperature))):
                code ^= 1 << k
        word = m["out"][code]
        if tokens and tokens[-1] == word:
            break
        tokens.append(word)
        if z[11] > 0 or "_" + word not in ix:
            break
        update(ix["_" + word])
    return " ".join(tokens).replace(" .", ".").replace(" ?", "?")


def rounded(m):
    return dict(
        m,
        mix=[round(x, 6) for x in m["mix"]],
        bias=[round(x, 6) for x in m["bias"]],
        head=[[round(x, 6) for x in r] for r in m["head"]],
    )
