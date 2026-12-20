"""Build V2 workflows without changing V1. Exercise the deployed projection."""

import sys, json, gzip, time
import torch as t
from pathlib import Path
from compiler.generate import generate
from compiler.validate import run
from training.evaluate import load
from training.tokenizer import encode
from v2.train import plans


@t.no_grad()
def check(name):
    m, v, l = load(name)
    cfg = json.loads(
        gzip.decompress(Path("models", name, "native.json.gz").read_bytes())
    )
    m.load_state_dict({k: t.tensor(a) for k, a in cfg["w"].items()})
    allowed = cfg["allowed"]
    generate(name)
    size = Path("shortcuts/generated", name + ".shortcut").stat().st_size
    cases = []
    for q, n, temp in [
        ("hello", 1, 0),
        ("hello", 5, 0),
        ("what color is grass", 3, 0.7),
        ("is 4 greater than 3", 2, 0),
        ("hi " * l, 1, 0),
    ]:
        logits = []
        messages, trace, count, static = run(
            name, [q, n, temp], logits=logits, projection_size=len(allowed)
        )
        if q == "hi " * l:
            assert not trace and "at most" in messages[0]
            continue
        assert len(trace) == len(logits) > 0
        ids = [1] + encode(v, q) + [2]
        words = []
        err = 0.0
        for (i, score), out in zip(trace, logits):
            z = m(t.tensor([ids]))[0, -1, allowed].double()
            err = max(err, float((t.tensor(out) - z).abs().max()))
            j = (
                int(t.searchsorted((z / temp).softmax(0).cumsum(0), 0.5000005))
                if temp
                else int(z.argmax())
            )
            assert allowed[j] == i and err < 0.0005, (q, i, j, err)
            if i == 3:
                break
            words.append(v[i])
            ids.append(i)
        assert len(trace) == n or trace[-1][0] == 3
        assert messages[0].split("|")[1].splitlines()[0].strip() == " ".join(words)
        cases.append(
            dict(
                prompt=q,
                limit=n,
                temp=temp,
                steps=count,
                tokens=len(trace),
                max_error=err,
                answer=" ".join(words),
            )
        )
    report = dict(name=name, bytes=size, static=static, cases=cases)
    print(report, flush=True)
    Path("benchmarks/" + name + "-native.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    for name in sys.argv[1:] or plans:
        check(name)
