from training.evaluate import *
from training.dataset import data
from compiler.validate import run
import tempfile


def check():
    assert set(data()[0]).isdisjoint(data()[1])
    for name in configs:
        model, v, l = load(name)
        assert encode(v, "HELLO!? zzz") == [v.index("hello"), 4]
        try:
            encode(v, None)
            assert False
        except TypeError:
            pass
        assert t.allclose(norm(t.zeros(4)), t.zeros(4))
        assert t.allclose(norm(t.ones(4)), t.ones(4), atol=1e-5)
        a = t.tensor([[1, 2, 3, 4]])
        assert t.allclose(model(a)[:, :2], model(a[:, :2]), atol=1e-5)
        assert t.allclose(model.out(t.eye(model.e.embedding_dim)), model.out.weight.T)
        assert t.isfinite(t.tensor([-10000.0, 10000.0]).softmax(0)).all()
        errors = []
        for q, n, temp in [
            ("hello", 1, 0),
            ("hello", 5, 0),
            ("what color is grass", 3, 1),
            ("Zzz!", 2, 0),
            (" ".join(["hi"] * (l - 2)), 3, 0),
        ]:
            logits = []
            messages, trace, count, size = run(name, [q, n, temp], logits=logits)
            answer, expected = predict(model, v, l, q, n, temp)
            assert messages[0].split("|")[1].splitlines()[0].strip() == answer, (
                messages,
                answer,
            )
            assert len(trace) == len(expected) == len(logits)
            ids = [1] + encode(v, q) + [2]
            for (i, x), (j, y), z in zip(trace, expected, logits):
                assert i == j and abs(x - y) < 0.0002
                errors.append(
                    float(
                        (model(t.tensor([ids]))[0, -1].detach() - t.tensor(z))
                        .abs()
                        .max()
                    )
                )
                ids.append(i)
            if q == "hello":
                print(
                    name,
                    "static",
                    size,
                    "limit",
                    n,
                    "steps",
                    count,
                    "tokens incl EOS",
                    len(trace),
                    "answer",
                    answer,
                )
        print(
            "max logit error",
            max(errors),
            "JSON bytes",
            Path("models/" + name + "/model.json").stat().st_size,
        )
        assert max(errors) < 0.0002
        for q in ("!!!", "hi " * l):
            assert not run(name, [q, 2, 0])[1]
    assert "ID 69" in run("Diagnostic")[0][0]
    assert run("nano", ["2 plus 3", 1, 0, 0, 1])[0][0].startswith(
        "Symbolic sum only = 5"
    )
    assert run("nano", ["hi", 1, 0, 2, 0, "hello"])[0][-1].startswith("saved hello hi")
    assert not run("nano", ["hi", 0, 0])[1]
    with tempfile.TemporaryDirectory() as folder:
        p = Path(folder) / "model.json"
        for err in (FileNotFoundError, json.JSONDecodeError, RuntimeError):
            if err == json.JSONDecodeError:
                p.write_text("!")
            if err == RuntimeError:
                m = json.loads(Path("models/nano/model.json").read_text())
                m["w"] = {}
                p.write_text(json.dumps(m))
            try:
                load(folder)
                assert False
            except err:
                pass
    print("PASS")


if __name__ == "__main__":
    check()
