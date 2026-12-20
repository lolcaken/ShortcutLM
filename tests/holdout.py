from training.evaluate import *
from training.dataset import data

questions = [
    ("fact", "the capital of japan", "tokyo"),
    ("sense", "a coat in ice gets", "cold"),
    ("logic", "every dog is an animal mia is a dog so", "mia is an animal"),
    ("grammar", "the girl walks today", "it walks"),
    ("math", "please 4 plus 1", "5"),
    ("conversation", "hello hello", "hello there"),
    ("context", "joe has a blue hat what color", "blue"),
]
for name in configs:
    args = load(name)
    correct = 0
    for category, q, a in questions:
        assert all(x != q for x, y in sum(data(), []))
        answer = predict(*args, q)[0]
        print(name, category, q, "expected", a, "got", repr(answer))
        correct += int(answer == a)
    print("exact matches", correct, len(questions))
