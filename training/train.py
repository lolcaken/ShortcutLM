from training.model import *
from training.dataset import data
from training.tokenizer import *
import json, time, math, pathlib

t.set_num_threads(2)
train, val = data()
for name, (n, d, h, l, b) in configs.items():
    t.manual_seed(42)
    v = fit(train, n)
    folder = pathlib.Path("models") / name
    folder.mkdir(exist_ok=True)
    model = LM(len(v), d, h, l, b)

    def batch(rows):
        seq = [[1] + encode(v, q) + [2] + encode(v, a) + [3] for q, a in rows]
        return nn.utils.rnn.pad_sequence([t.tensor(x) for x in seq], batch_first=True)

    x, y = map(batch, [train, val])

    def loss(z):
        return nn.functional.cross_entropy(
            model(z[:, :-1]).transpose(1, 2),
            z[:, 1:] * (z[:, :-1].eq(2).cumsum(1) > 0),
            ignore_index=0,
        )

    opt = t.optim.AdamW(model.parameters(), lr=0.015)
    sched = t.optim.lr_scheduler.CosineAnnealingLR(opt, 140)
    start = time.perf_counter()
    best = 100
    for epoch in range(140):
        for z in x[t.randperm(len(x))].split(64):
            opt.zero_grad()
            loss(z).backward()
            opt.step()
        sched.step()
        with t.no_grad():
            score = loss(y).item()
        if score < best:
            best = score
            at = epoch
            t.save(model.state_dict(), folder / "best.pt")
        if epoch - at >= 25:
            break
    model.load_state_dict(t.load(folder / "best.pt", weights_only=True))
    report = dict(
        name=name,
        seconds=time.perf_counter() - start,
        epoch=at + 1,
        loss=best,
        ppl=math.exp(best),
        parameters=sum(p.numel() for p in model.parameters()),
        vocabulary=len(v),
    )
    print(report, flush=True)
    (folder / "report.json").write_text(json.dumps(report, indent=2))
    (folder / "model.json").write_text(
        json.dumps(
            dict(
                v=v,
                d=d,
                h=h,
                l=l,
                b=b,
                w={k: p.tolist() for k, p in model.state_dict().items()},
            ),
            separators=(",", ":"),
        )
    )
