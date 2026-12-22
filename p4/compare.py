from p4.inference import *
import statistics


def dev():
    for i in range(3):
        yield [
            ("hey there", "hello"),
            ("please call me sprig", "meet"),
            ("i love camping", "like|got"),
            ("my dog is called cocoa", "name|got"),
            ("what is a computer", "machine"),
            ("i moved to bern", "got"),
            ("i dislike jazz", "got"),
            ("my friend is called jay", "got"),
            ("my favorite color is green", "got"),
            ("my new color is black", "got"),
            ("what was my old favorite color", "green"),
            ("what is my color", "black"),
            ("what is my pet called", "cocoa"),
            ("what is my friend called", "jay"),
            ("what is my city", "bern"),
            ("what is my name", "sprig"),
            ("what do i like", "camping"),
            ("what do i dislike", "jazz"),
            ("where does rain come from", "cloud"),
            ("tell me more", "water|rain"),
        ]


def compare():
    results = {}
    for n in NAMES:
        m = init(n)
        for mode, budget in [
            ("recent", 8),
            ("recent", 24),
            ("recent", 48),
            ("selective", 0),
            ("hybrid", 10),
        ]:
            responses = []
            ms = []
            for convo in dev():
                ch = Chat(m, mode, budget)
                for q, expected in convo:
                    st = time.perf_counter_ns()
                    a = ch.turn(q)
                    ms.append((time.perf_counter_ns() - st) * 1e-6)
                    responses.append([a, bool(re.search(expected, a.lower()))])
            results[n + "-" + mode + str(budget)] = dict(
                hit=sum(ok for a, ok in responses[:20]),
                memory=sum(ok for a, ok in responses[10:18]),
                followup=responses[19],
                median=round(statistics.median(ms), 3),
                raw=responses[:20],
            )
            print(
                n,
                mode,
                budget,
                list(results.values())[-1]["hit"],
                list(results.values())[-1]["memory"],
                responses[19],
            )
    (B / "mode_selection.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    compare()
