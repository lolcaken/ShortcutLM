import re, collections


def fit(rows, n):
    c = collections.Counter(w for pair in rows for s in pair for w in s.split())
    return ["_pad", "_start", "_reply", "_end", "_unknown"] + [
        x for x, _ in c.most_common(n - 5)
    ]


def encode(v, s):
    if not isinstance(s, str):
        raise TypeError
    return [v.index(w) if w in v else 4 for w in re.findall("[a-z0-9]+", s.lower())]
