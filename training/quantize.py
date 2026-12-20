from training.evaluate import *
from training.dataset import data


@t.no_grad()
def bench():
    for name in configs:
        model, v, l = load(name)
        orig = model.state_dict()
        x = nn.utils.rnn.pad_sequence(
            [t.tensor([1] + encode(v, q) + [2]) for q, _ in data()[1]], batch_first=True
        )
        row = t.arange(len(x))
        col = (x != 0).sum(1) - 1
        z = model(x)[row, col]
        for bits in (8, 4):
            lim = 2 ** (bits - 1) - 1
            pairs = []
            for k, w in orig.items():
                scale = w.abs().max() / lim
                pairs.append((k, (w / scale).round().to(t.int8), scale))
            start = time.perf_counter()
            for _ in range(300):
                state = {k: a.float() * s for k, a, s in pairs}
            us = (time.perf_counter() - start) * 1e6 / 300
            approx = load(name)[0]
            approx.load_state_dict(state)
            y = approx(x)[row, col]
            assert all(
                (state[k] - orig[k]).abs().max() <= s * 0.501 for k, a, s in pairs
            )
            print(
                name,
                bits,
                "packed bytes estimate",
                sum((a.numel() * bits + 7) // 8 + 4 for k, a, s in pairs),
                "CPU unpacked int8 to float us",
                round(us, 2),
                "logit RMSE",
                float((z - y).square().mean().sqrt()),
                "raw top1 matches /50",
                int((z.argmax(1) == y.argmax(1)).sum()),
            )


if __name__ == "__main__":
    bench()
