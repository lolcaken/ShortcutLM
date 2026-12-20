"""Controlled validation-only pilots. No test examples used for selection."""

from v2.train import *
from v2.evaluate import decode, active
from compiler import generate as g
from compiler.validate import run
import tempfile, os, gzip


def experiment(n, d, h, l, b, mixture):
    v, pool = prepare(n, "task")
    train = sets(v, rows)
    valid = sets(v, val)
    t.manual_seed(101)
    model = LM(n, d, h, l, b)
    # Same projection and task batch order across context variants.
    gen = t.Generator().manual_seed(104)
    opt = t.optim.AdamW(model.parameters(), lr=0.006)
    for i in range(180):
        z = train[t.randint(len(train), (96,), generator=gen)]
        opt.zero_grad()
        loss = ce(model, z, True)
        if mixture:
            other = pool[
                10000 + i * 16 * (l + 1) : 10000 + (i + 1) * 16 * (l + 1)
            ].view(16, l + 1)
            loss = loss + 0.15 * ce(model, other, False)
        loss.backward()
        nn.utils.clip_grad_norm_(model.parameters(), 1)
        opt.step()
    args = dict(
        d=d,
        h=h,
        l=l,
        b=b,
        v=v,
        w={k: p.tolist() for k, p in model.state_dict().items()},
        allowed=active(v),
    )
    qs, ys = zip(*val)
    score = sum(a == b for a, b in zip(ys, decode(model, v, qs, active(v))))
    home = os.getcwd()
    try:
        with tempfile.TemporaryDirectory() as f:
            os.chdir(f)
            Path("shortcuts/generated").mkdir(parents=True)
            Path("models/pilot2").mkdir(parents=True)
            Path("models/pilot2/native.json.gz").write_bytes(
                gzip.compress(json.dumps(args).encode())
            )
            g.generate("pilot2")
            _, _, steps, static = run("pilot2", ["hello", 1, 0])
    finally:
        os.chdir(home)
    print(
        n,
        d,
        h,
        l,
        b,
        mixture,
        sum(p.numel() for p in model.parameters()),
        score,
        round(ce(model, valid, True).item(), 4),
        steps,
        static,
        flush=True,
    )


if __name__ == "__main__":
    for config in [
        (448, 32, 2, 24, 1, 0),
        (448, 32, 2, 40, 1, 0),
        (448, 32, 2, 40, 1, 1),
        (448, 32, 2, 40, 2, 0),
        (704, 48, 3, 64, 2, 0),
        (704, 80, 4, 64, 3, 0),
    ]:
        experiment(*config)
