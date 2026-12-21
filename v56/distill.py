"""Produce teacher next-token distributions over the shared one-token lexicon."""

from v56.teacher import Teacher, cache, t, Path, json, time
import collections
from v51.spec import words


def run():
    start = time.monotonic()
    m = Teacher(1)
    rows = [json.loads(s) for s in Path(".cache/51/all.jsonl").read_text().splitlines()]
    vocab = json.loads(Path(".cache/51/out.json").read_text())
    # Exclude validation and select public QA plus a cross-section of custom prompts.
    subset = [
        (q, a)
        for i, (q, a, g) in enumerate(rows)
        if (g == "commonsenseqa" or (i % 18 == 0 and g != "copy"))
        and not (i % 149 == 10 and g == "extension")
    ]
    lex = sorted(set(w for q, a, _ in rows for w in words(q)) | set(vocab))
    pca = m.project(lex)
    candidates = [
        (j, m.encode(" " + w)[0])
        for j, w in enumerate(vocab)
        if len(m.encode(" " + w)) == 1
    ]
    mapping = t.tensor([i for i, _ in candidates])
    head = m.emb[[j for _, j in candidates]].float()
    sequences = sorted(
        [(m.prompt(q + "?"), q) for q, a in subset], key=lambda item: len(item[0])
    )
    result = {}
    for i in range(0, len(sequences), 48):
        batch = sequences[i : i + 48]
        file = cache / f"soft-{i:05d}.pt"
        if not file.exists():
            logits = m.hidden([x for x, q in batch]) @ head.T
            values, ids = logits.topk(12)
            part = {
                q: (mapping[idx], scores)
                for (_, q), idx, scores in zip(batch, ids, values)
            }
            t.save(part, file.with_suffix(".tmp"))
            file.with_suffix(".tmp").replace(file)
        result.update(t.load(file, weights_only=True))
        if i % 480 == 0:
            print(i, round(time.monotonic() - start, 1), flush=True)
    assert set(result) == {q for q, a in subset}
    t.save(result, cache / "soft.pt")
    meta = dict(
        teacher=m.name,
        examples=len(result),
        choices=len(candidates),
        pca=pca,
        seconds=time.monotonic() - start,
    )
    Path("v56/distillation.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(meta)


if __name__ == "__main__":
    run()
