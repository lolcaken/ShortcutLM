"""Build a deduplicated, pinned training stream. Each high-support word can
specialize by the preceding token's initial, never by a stored phrase."""

from pathlib import Path
import re, hashlib, json, subprocess, collections
import numpy as np
from v4.data import stories, banned, data
from v4.refine import extra
import pyarrow.parquet as pq

p = Path(".cache/v5")
p.mkdir(exist_ok=True, parents=True)
url = "https://huggingface.co/datasets/SimpleStories/SimpleStories/resolve/e63b8adc3b1a1bdc7cac5b500d150b71346b0628/data/train-00000-of-00007.parquet"
bad = re.compile(
    r"[@/0-9]|www|phone|address|blood|kill|death|died|dead|gun|sword|knife|fight|sex|naked|beer|wine|smoke|hate|stupid|hurt|idiot|war\b",
    re.I,
)


def clean():
    f = p / "simple.parquet"
    if not f.exists() or f.stat().st_size < 238015938:
        subprocess.run(
            ["curl", "-fLsS", "--retry", "3", "-C", "-", url, "-o", str(f)], check=True
        )
    assert (
        hashlib.sha256(f.read_bytes()).hexdigest()
        == "ca33531b99f3bebb4125e82f56017c223a4900331b55bcf7cde1b0f750d88fd4"
    )
    seen = banned() | {
        s.split("\t")[1]
        for s in Path("benchmarks/v4-challenge.tsv").read_text().splitlines()[1:]
    }
    with (p / "tmp").open("w") as out:

        def add(s):
            if s not in seen:
                seen.add(s)
                print(s, file=out)

        for s in stories():
            add(s)
        for i, b in enumerate(pq.ParquetFile(f).iter_batches(2048, columns=["story"])):
            if i == 80:
                break
            for story in b.column(0).to_pylist():
                for line in re.split("[.!?]", story or ""):
                    if bad.search(line):
                        continue
                    words = re.findall("[a-z]+", line.lower())
                    if 4 <= len(words) <= 24:
                        add(" ".join(words))
    (p / "tmp").replace(p / "text")


def main():
    if not (p / "text").exists():
        clean()
    expected = "0e8bc1e30909937e2dfac0da3ce9d9cbc8ecec13657b28230b79c6c64b225816"
    if (
        (p / "vocab.json").exists()
        and (p / "stream").exists()
        and hashlib.sha256((p / "stream").read_bytes()).hexdigest() == expected
    ):
        return
    counts = collections.Counter()
    routes = collections.Counter()
    # Preserve a common path for core curriculum vocabulary.
    core = set(w for q, a in data()[0] + extra() for w in q.split())
    for line in (p / "text").open():
        words = line.split()
        counts.update(words)
        routes.update(x[0] + "_" + y for x, y in zip(words, words[1:]) if y not in core)
    v = [w for w, c in counts.most_common(16500) if c >= 4]
    keys = set(v)
    for word, c in routes.most_common():
        if len(v) >= 51800:
            break
        if word[2:] in keys and c >= 3:
            v.append(word)
    v.append("~")
    ix = {w: i for i, w in enumerate(v)}
    buf = []
    n = 0
    with (p / "stream").open("wb") as out:
        for line in (p / "text").open():
            prev = ""
            for w in line.split():
                k = ix.get(w, len(v) - 1)
                buf.append((ix.get(prev + "_" + w, k), min(8191, k)))
                prev = w[0]
                n += 1
            if len(buf) >= 250000:
                np.asarray(buf, dtype="<i4").tofile(out)
                buf = []
        np.asarray(buf, dtype="<i4").tofile(out)
    (p / "vocab.json").write_text(json.dumps(v))
    assert hashlib.sha256((p / "stream").read_bytes()).hexdigest() == expected
    print(n, len(v), len(keys))


if __name__ == "__main__":
    main()
