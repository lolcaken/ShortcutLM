from training.model import *
from training.tokenizer import encode
from pathlib import Path
import json, time

t.set_num_threads(1)


def load(name):
    m = json.loads((Path("models") / name / "model.json").read_text())
    model = LM(len(m["v"]), m["d"], m["h"], m["l"], m["b"])
    model.load_state_dict({k: t.tensor(a) for k, a in m["w"].items()})
    return model, m["v"], m["l"]


@t.no_grad()
def predict(model, v, l, q, n=5, temp=0, draw=500000):
    ids = [1] + encode(v, q) + [2]
    if len(ids) > l:
        raise ValueError
    trace = []
    words = []
    for _ in range(min(n, l - len(ids) + 1)):
        z = model(t.tensor([ids]))[0, -1].double()
        z[[0, 1, 2, 4]] = -t.inf
        i = (
            int(z.argmax())
            if not temp
            else int(
                t.searchsorted((z / temp).softmax(0).cumsum(0), (draw + 0.5) / 1e6)
            )
        )
        trace.append((i, float(z.max())))
        if i == 3:
            break
        ids.append(i)
        words.append(v[i])
    return " ".join(words), trace


cases = {
    "fact": ("capital of france", "paris"),
    "sense": ("a book in water gets", "wet"),
    "grammar": ("the child sleeps now", "it sleeps"),
    "logic": ("every bird is an animal joe is a bird therefore", "joe is an animal"),
    "conversation": ("hi there", "hello there"),
    "math": ("what is 2 plus 3", "5"),
}
if __name__ == "__main__":
    from training.dataset import data

    for name in configs:
        args = load(name)
        assert not set(x[0] for x in cases.values()) & set(
            q for q, a in sum(data(), [])
        )
        print(name)
        for key, (q, a) in cases.items():
            print(key, q, "expected", a, "got", repr(predict(*args, q)[0]))
        start = time.perf_counter()
        for _ in range(300):
            predict(*args, "hello", 1)
        print("hello first token/s CPU", 300 / (time.perf_counter() - start))
