"""Matched generation, tokenizer and context checks on the selected models."""

from p4.evaluate import *
from p4.reserve import held
import random


def run_all():
    report = {}
    for n in FAMILY:
        ref = init(n)
        item = {}
        qs = [q for d in held() for g, q, k in d]
        words = [w for q in qs for w in tokens(q)]
        item["input"] = dict(
            count=len(words),
            unknown=sum(w not in ref["lookup"] for w in words),
            types=len(set(words)),
            split_letters=sum(map(len, words)),
        )
        for mode, budget in [
            ("recent", 24),
            ("recent", 64),
            ("recent", 128),
            ("selective", 0),
            ("hybrid", 10),
        ]:
            rows = []
            raw = stored = 0
            ms = []
            lengths = {}
            tokens_out = 0
            for d in held():
                ch = Chat(ref, mode, budget)
                for g, q, key in d:
                    raw += sum(
                        len(tokens(x)) + len(tokens(y)) + 2 for x, y in ch.history
                    )
                    stored += len(prompt(q, ch.history, mode, budget)) - len(tokens(q))
                    if mode != "recent":
                        stored += sum(bool(x) for x in ch.mem)
                    start = time.perf_counter_ns()
                    a = ch.turn(q)
                    ms.append((time.perf_counter_ns() - start) / 1e6)
                    tokens_out += ch.length
                    rows.append((g, q, key, a))
                lengths[len(d)] = score(rows[-len(d) :])["hits"]
            item[mode + str(budget)] = dict(
                score=score(rows),
                lengths=lengths,
                compression=raw / stored,
                median_ms=median(ms),
                tokens_s=tokens_out * 1000 / sum(ms),
                rows=rows,
            )
        sample = {}
        for temp in [0, 5, 10, 20]:
            sample[temp] = {}
            for q in [
                "hi",
                "hello",
                "yo yo yo",
                "sup",
                "im bored",
                "ok",
                "why?",
                "tell me more",
                "yeah",
            ]:
                answers = []
                for seed in range(8):
                    rng = random.Random(seed)
                    answers.append(
                        Chat(ref).turn(
                            q, temp=temp, draw=lambda: rng.randint(1, 1000000)
                        )
                    )
                sample[temp][q] = answers
        item["seeds"] = sample
        report[n] = item
        print(
            n,
            [
                (k, v["score"]["hits"], v["score"]["recall"])
                for k, v in item.items()
                if "score" in v
            ],
        )
    (B / "reserve.json").write_text(json.dumps(report, separators=(",", ":")) + "\n")
    rows = [report[n]["hybrid10"]["rows"] for n in FAMILY]
    (B / "dialogues.md").write_text(
        "# Preview 4 • unedited greedy conversations\n\n"
        + "\n".join(
            "### "
            + str(stop - start)
            + " turns\n\n|Turn|User|Spark|Orbit|Zenith|\n|---|---|---|---|---|\n"
            + "\n".join(
                "| "
                + " | ".join(
                    [str(i + 1 - start), rows[0][i][1]]
                    + [r[i][3].replace("|", "&#124;") for r in rows]
                )
                + " |"
                for i in range(start, stop)
            )
            + "\n"
            for start, stop in [(0, 5), (5, 15), (15, 35), (35, 65)]
        )
    )


if __name__ == "__main__":
    run_all()
