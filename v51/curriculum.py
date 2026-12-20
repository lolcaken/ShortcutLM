"""Build the inspectable original training examples and select public questions."""

import collections, hashlib, json, re, random, gzip, subprocess, string
from pathlib import Path
from v5.tasks import broaden, pairs, colors, names, objects
from v4.data import data, banned
from v5.prepare import bad
import pyarrow.parquet as pq

p = Path(".cache/51")
url = "https://huggingface.co/datasets/tau/commonsense_qa/resolve/94630fe30dad47192a8546eb75f094926d47e155/data/train-00000-of-00001.parquet"


def public():
    f = p / "qa.parquet"
    if not f.exists():
        subprocess.run(["curl", "-fsSL", "--retry", "3", url, "-o", str(f)], check=True)
    assert (
        hashlib.sha256(f.read_bytes()).hexdigest()
        == "b0449767ed986bfc2ca52b1244a46ef12f732756727f3cb0a4ab69ac8b3d282b"
    )
    for row in pq.read_table(f).to_pylist():
        q = row["question"].lower()
        a = row["choices"]["text"][
            row["choices"]["label"].index(row["answerKey"])
        ].lower()
        if bad.search(q + " " + a) or re.search(
            r"suicid|murder|alcohol|betting|drug|gambl|porn|tobacco|assault|weapon|cigarett|casino|adult|bomb|drunk|crime|sexual|rape|abuse|narcotic|prison",
            q + " " + a,
        ):
            continue
        if (
            not re.fullmatch("[a-z ]+", a)
            or len(a.split()) > 3
            or not 4 <= len(q.split()) <= 14
        ):
            continue
        yield " ".join(re.findall("[a-z]+", q)), a.strip()


def build():
    rng = random.Random(209)
    base = dict(broaden(pairs()))
    teach = {}
    for s in Path("v51/science.txt").read_text().splitlines():
        questions, answer = s.split("|")
        for question in questions.split(";"):
            for pre in [
                "",
                "please ",
                "can you tell me ",
                "tell me ",
                "please explain ",
                "can you explain ",
            ]:
                for end in ["", " please", " in simple words", " briefly", " for me"]:
                    teach[pre + question + end] = answer
    for person in names:
        for c in colors:
            for noun in objects:
                for pre in ["owns", "found", "carries", "bought"]:
                    teach[f"{person} {pre} a {c} {noun} which color is it"] = c
                teach[f"my new {noun} is {c} next tell me what color it is"] = c
                teach[f"i just got a {c} {noun} next what is its color"] = c
                other = rng.choice([x for x in colors if x != c])
                for x in [other, c]:
                    teach[f"{person} says the {noun} is {c} next is it {x}"] = (
                        "yes" if x == c else "no"
                    )
                teach[
                    f"{person} has a {c} {noun} and a {other} bag which color is the {noun}"
                ] = c
                teach[
                    f"{person} has a {c} {noun} and a {other} bag which color is the bag"
                ] = other
    for x in names:
        for y in names:
            if x == y:
                continue
            for v in ["helps", "sees", "follows", "finds", "visits"]:
                for suffix in [
                    "at night",
                    "after lunch",
                    "today at home",
                    "every day",
                    "in class",
                ]:
                    teach[f"{x} {v} {y} {suffix} tell me who {v} {y}"] = x
                    teach[f"{x} {v} {y} {suffix} who does {x} {v[:-1]} now"] = y
    for letter in string.ascii_lowercase:
        for i in range(4):
            s = letter + "qzx" + letter * i
            for form in [
                "{}",
                "define {}",
                "what is {}",
                "explain {}",
                "what does {} mean",
                "who invented {}",
                "who is {}",
                "where is {}",
            ]:
                teach[form.format(s)] = "i do not know"
    held = banned()
    for kind in ["v5-blind", "v5"]:
        held.update(
            line.split("\t")[1]
            for line in gzip.open("benchmarks/" + kind + ".tsv.gz", "rt")
        )
    held.update(
        line.split("|")[0] for line in Path("v51/new.txt").read_text().splitlines()
    )

    def norm(q):
        return " ".join(re.findall("[a-z]+|[0-9]{1,2}", q.lower()))

    held = set(map(norm, held))
    rows = {norm(q): (a, "base") for q, a in base.items() if norm(q) not in held}
    rows.update(
        {norm(q): (a, "extension") for q, a in teach.items() if norm(q) not in held}
    )
    old = json.load(open("models/NanoV5/model.json"))
    out = list(
        dict.fromkeys(old["out"] + [w for a, g in rows.values() for w in a.split()])
    )
    public_qa = list(public())
    dist = collections.Counter(w for q, a in public_qa for w in a.split())
    frequent = json.load(open(".cache/v5/vocab.json"))[:1400]
    out = list(dict.fromkeys(out + frequent + [w for w, c in dist.most_common()]))[
        :2048
    ]
    assert len(out) == 2048
    for word in out:
        for prefix in ["repeat", "say only"]:
            if prefix + " " + word not in held:
                rows[prefix + " " + word] = (word, "copy")

    def dump(path, examples):
        with open(path, "w") as f:
            for q, (a, g) in examples.items():
                print(json.dumps([q, a, g], separators=(",", ":")), file=f)

    dump(p / "custom.jsonl", rows)
    Path("v51/custom.jsonl.gz").write_bytes(
        gzip.compress((p / "custom.jsonl").read_bytes(), mtime=0)
    )
    vocab = set(out)
    for q, a in public_qa:
        if q not in held and set(a.split()) <= vocab:
            rows.setdefault(q, (a, "commonsenseqa"))
    dump(p / "all.jsonl", rows)
    (p / "out.json").write_text(json.dumps(out))
    print(
        len(rows),
        collections.Counter(g for a, g in rows.values()),
        sum(len(q.split()) + len(a.split()) for q, (a, g) in rows.items()),
    )


if __name__ == "__main__":
    build()
