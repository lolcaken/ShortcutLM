"""Deployment experiment with straight-through fake quantization and reply loss."""

from v2.evaluate import *
from v2.train import rows

for name in plans:
    m, v, l = load(name)
    train = sets(v, rows)
    valid = sets(v, val)

    def fake():
        return {k: w + (quant(w, 4) - w).detach() for k, w in m.named_parameters()}

    def evaluate():
        trial = load(name)[0]
        trial.load_state_dict(fake())
        qs, ys = zip(*val)
        return ce(trial, valid, True).item(), exact(ys, decode(trial, v, qs, active(v)))

    t.manual_seed(331)
    opt = t.optim.AdamW(m.parameters(), lr=0.0003)
    before = evaluate()
    for _ in range(120):
        z = train[t.randint(len(train), (96,))]
        x = z[:, :-1]
        logits = t.func.functional_call(m, fake(), (x,))
        mask = (x.eq(2).cumsum(1) > 0) & z[:, 1:].ne(0)
        loss = t.nn.functional.cross_entropy(logits[mask], z[:, 1:][mask])
        opt.zero_grad()
        loss.backward()
        t.nn.utils.clip_grad_norm_(m.parameters(), 1)
        opt.step()
    print(name, before, evaluate(), flush=True)
