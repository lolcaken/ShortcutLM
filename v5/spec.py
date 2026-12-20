from v4.spec import tokens


def encode(q, ix):
    words = tokens(q) or ["~"]
    prev = ""
    ids = []
    for w in words:
        ids.append(ix.get(prev + "_" + w, ix.get(w, ix["~"])))
        prev = w[0]
    return ids
