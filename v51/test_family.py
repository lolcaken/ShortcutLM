"""Run the serialized family workflows with network and Files fixtures."""

from v51.audit import structural, run
from v51.family import *
from v51.predict import predict, rounded, load


def exercise(name):
    model = rounded(load(name))
    key = "Family" + name + "51"
    raw = (dest / (name + ".weights.txt")).read_text()
    steps, bounds = structural(key)
    storage = {}
    events = []
    calls = []

    links = urls(name, len(raw))

    def fetch(url):
        i = len(calls)
        assert url == links[i]
        calls.append(url)
        return raw[i * CHUNK : (i + 1) * CHUNK].encode("ascii")

    def play(args, download=None):
        events.clear()
        return run(key, args, storage=storage, fetch=download, events=events)

    prompts = ["hello", "why is the sky blue", "How are you?", "my hat is red"]
    metrics = []
    for i, q in enumerate(prompts):
        ref = []
        expected = predict(model, q, trace=ref)
        actual = []
        events.clear()
        result, _, cost, _ = run(
            key,
            ([] if i else ["Download weights"]) + [q, "Done"],
            storage=storage,
            fetch=fetch if not i else None,
            events=events,
            logits=actual,
            projection_size=12,
        )
        assert result == ["AI • " + expected], (q, result, expected)
        assert len(actual) == len(ref)
        assert max(abs(x - y) for a, b in zip(ref, actual) for x, y in zip(a, b)) < 1e-7
        assert [e for e in events if e[0] == "ask"] == [
            ("ask", "Chat with " + name + " • Enter a message")
        ]
        assert ("Downloading" in str(events)) == (i == 0)
        assert calls == links
        metrics.append(dict(prompt=q, answer=expected, actions=cost))
    assert len(storage) == 1
    assert play(["my hat is red", "Follow up", "what color is it", "Done"])[0][
        -1
    ] == "AI • " + predict(model, "my hat is red next what color is it")
    assert (
        play(["hello", "Main menu", "Chat with AI", "hello", "Done"])[0]
        == ["AI • " + predict(model, "hello")] * 2
    )
    assert len([e for e in events if e[0] == "ask"]) == 2
    storage[next(iter(storage))] = "damaged"
    assert "failed verification" in play(["Cancel"])[0][0]
    assert list(storage.values()) == ["damaged"]
    assert play(["Manual • Choose file", raw, "hello", "Done"])[0][-1:] == [
        "AI • " + predict(model, "hello")
    ]
    storage.clear()
    assert not play(["Cancel"])[0] and not storage
    messages = play(["Download weights"], lambda _: None)[0]
    assert "part 1" in messages[0] and "[]" in messages[0] and not storage
    assert (
        "Nothing saved" in play(["Download weights"], lambda _: "broken")[0][0]
        and not storage
    )
    assert (
        "Nothing saved" in play(["Manual • Choose file", "wrong model"])[0][0]
        and not storage
    )
    answer = ["AI • " + predict(model, "hello")]
    assert play(["Manual • Choose file", raw, "hello", "Done"])[0] == answer
    assert list(storage.values()) == [raw] and "Downloading" not in str(events)
    assert play(["hello", "Done"])[0] == answer and calls == links
    print(name, steps, metrics, flush=True)
    return dict(serialized=steps, samples=metrics)


if __name__ == "__main__":
    result = {n: exercise(n) for n in widths}
    Path("benchmarks/51/family.json").write_text(json.dumps(result, indent=2) + "\n")
