"""Independent scalar reference and verified native deployment layout."""

from p4.data import *
import gzip, time
from p4.identity import *

NAMES = ["Nano", "Micro", "Experimental"]
CDN = "https://cdn.jsdelivr.net/gh/lolcaken/ShortcutLM@weights-564-r2/distribution/"
KEY = "FamilyConversation56"
TAG = "v5.6.0-preview.4"
dest = Path("shortcuts/packages")
B = Path("benchmarks/p4")


def load(name):
    path = P / (name + ".json.gz")
    raw = (
        path.read_bytes()
        if path.is_file()
        else b"".join(f.read_bytes() for f in sorted(P.glob(name + ".json.gz.*")))
    )
    return json.loads(gzip.decompress(raw))


def run(m, q, limit=16, trace=None, times=None):
    words = tokens(q)
    if not 1 <= len(words) <= 32:
        raise ValueError("input length")
    h = [0] * m["width"]

    def update(i):
        for j, (a, g) in enumerate(zip(m["add"][i], m["gate"][i])):
            h[j] = h[j] * g / 127 + a

    for word in words:
        update(m["lookup"].get(word, 0))
    code = 0
    reply = []
    for step in range(limit):
        x = [max(0, y) for y in h]
        logits = {
            i: m["bias"][i] + sum(w * y for w, y in zip(m["head"][i], x))
            for i in m["routes"][code]
            if not m["outputs"][i].startswith("#")
            or (
                len(words) > int(m["outputs"][i][1:])
                and words[-int(m["outputs"][i][1:]) - 1] in m["source"]
            )
        }
        if trace is not None:
            trace.append(logits)
        top = max(logits, key=logits.get)
        if not top:
            return " ".join(reply)
        if code == top:
            break
        code = top
        word = m["outputs"][code]
        if word.startswith("#"):
            ix = int(word[1:])
            if ix > len(words):
                raise ValueError("copy range")
            word = words[-ix]
        reply.append(word)
        if times is not None and step == 0:
            times.append(time.perf_counter_ns())
        update(len(m["inputs"]) + code)
    return " ".join(reply)


def ready(m):
    m["lookup"] = {w: i for i, w in enumerate(m["inputs"])}
    return m


def pack(name, conversation=False):
    m = load(checkpoint(name) if conversation else name)
    if conversation:
        name = ALIASES[name]
    d = m["width"]
    v = m["inputs"]
    o = m["outputs"]
    assert len(o) == len(m["routes"]) == len(m["head"]) == len(m["bias"])
    assert len(v) + len(o) == len(m["add"]) == len(m["gate"])
    assert v[0] == "~" and o[0] == "!end" and len(o) == len(set(o))
    assert m["format"] == 564 and m["params"] == 2 * d * (len(v) + len(o)) + (
        d + 1
    ) * len(o)
    for k in ["add", "gate", "head"]:
        assert all(
            len(row) == d
            and all(
                type(a) is int and (-127 if k != "gate" else 0) <= a <= 127 for a in row
            )
            for row in m[k]
        )
    assert all(len(r) >= 4 and 0 <= min(r) <= max(r) < len(o) for r in m["routes"])
    assert all(type(x) is int and abs(x) < 32768 for x in m["bias"])
    doc = {k: m[k] for k in ("format", "params", "width", "outputs")}
    compact = lambda x: json.dumps(x, separators=(",", ":"))
    # 1-based list IDs. Offset learned coefficients so iOS never parses a signed string.
    for i, word in enumerate(v + o):
        if i == len(v):
            continue
        key = "k" + word if i < len(v) else "y" + str(i - len(v) + 1)
        doc[key] = compact(dict(n=[x + 128 for x in m["add"][i]] + m["gate"][i]))
    for i, r in enumerate(m["routes"]):
        doc["s" + str(i + 1)] = [j + 1 for j in r]
        doc["w" + str(i + 1)] = compact(
            dict(n=[x + 128 for x in m["head"][i]] + [m["bias"][i] + 32768])
        )
    if conversation:
        from p4.memory import writer

        wm = writer()
        for key, row in wm["words"].items():
            doc["t" + key] = compact(dict(n=[v + 128 for line in row for v in line]))
    raw = compact(doc).encode("ascii")
    file = IDS[name] + ".weights.txt" if conversation else name + "base564.weights.txt"
    dest.mkdir(exist_ok=True, parents=True)
    (dest / file).write_bytes(raw)
    return dict(
        file=file,
        format=564,
        parameters=m["params"],
        width=d,
        outputs=len(o),
        rows=len(v) + len(o) - 1,
        numeric=m["params"]
        - 2 * d
        + len(o)
        + (40 * len(wm["words"]) if conversation else 0),
        bytes=len(raw),
        sha256=hashlib.sha256(raw).hexdigest(),
        cdn=CDN,
    )


def manifest():
    meta = {}
    for n in FAMILY:
        m = load(checkpoint(n))
        meta[n] = dict(
            pack(n, True),
            id=IDS[n],
            name=title(n),
            role=ROLE[n],
            architecture="SLM-R564-1",
            stage=STAGE[n],
            aliases=[OLD[n]],
            tokenizer="lex564-"
            + hashlib.sha256(
                json.dumps(
                    [pattern, m["inputs"], m["outputs"]], separators=(",", ":")
                ).encode()
            ).hexdigest(),
            tensors=dict(
                add_gate=[len(m["inputs"]) + len(m["outputs"]) - 1, 2 * m["width"]],
                head_bias=[len(m["outputs"]), m["width"] + 1],
                writer=[
                    len(
                        [
                            k
                            for k in json.loads(
                                (dest / (IDS[n] + ".weights.txt")).read_bytes()
                            )
                            if k.startswith("t")
                        ]
                    ),
                    5,
                    8,
                ],
            ),
            scale=dict(add=32, gate=127, head=32, bias=1024),
            offset=dict(add=128, head=128, writer=128, bias=32768),
            storage="ASCII JSON",
        )
    path = P / "family.json"
    if path.exists():
        assert meta == json.loads(path.read_text())
    else:
        path.write_text(json.dumps(meta, indent=2) + "\n")
    return meta


if __name__ == "__main__":
    print(manifest())
