"""Selective public examples. Keep source samples out of the repository."""

from p4.resources import root, get
from p4.data import *
from collections import Counter
import pyarrow.parquet as pq

C = Path(".cache/p4")


def clean(s, cap):
    if not isinstance(s, str) or not 1 <= len(s.split()) <= cap:
        return False
    if not re.fullmatch(r"[A-Za-z][a-zA-Z0-9 ,.!'?\\-]*", s):
        return False
    return not re.search(
        r"(?i)http|www|[0-9]{3}|@|murder|kill|shoot|drug|hate|attack|sex|wine|beer|alcohol|gambl|betting|smok|weapon|injur|die\b|violence|blood|politic|porn|terror|danger|hack|casino|suicid|password|medical|illness|health|address|phone number|self harm|war\b|crime|adult|disease|racis|i live|my name|contact|as an ai|i am an ai",
        s,
    )


def collect():
    get("long.json", "https://huggingface.co/api/datasets/xiaowu0162/longmemeval")
    get(
        "oracle.json",
        "https://huggingface.co/datasets/xiaowu0162/longmemeval/resolve/2ec2a557f339b6c0369619b1ed5793734cc87533/longmemeval_oracle",
    )
    held = {norm(q) for n in ("blind", "probes") for _, q, _ in read(n)}
    held.update(norm(q) for q, a in read("dev"))
    held.update(
        json.loads(line)[0] for line in (P / "valid.jsonl").read_text().splitlines()
    )
    seen = set()
    dialogs = []
    context = []
    prefs = []
    docs = []
    stats = Counter()

    def examples(name, rows, quota):
        for ms in rows:
            if stats[name] >= quota:
                break
            prev = ""
            for q, a in zip(ms[::2], ms[1::2]):
                if q.get("role") != "user" or a.get("role") != "assistant":
                    continue
                x = q["content"].strip()
                y = a["content"].strip()
                if clean(x, 18) and norm(x) not in held:
                    if len(context) < 6000:
                        context.append(norm(x))
                    if (
                        clean(y, 13)
                        and y[-1] in ".?!"
                        and norm(x) not in seen
                        and len(norm(x).split()) >= 3
                        and ("?" in x or len(y.split()) > 3)
                    ):
                        if (
                            len(y) > 1
                            and y.count(".") <= 2
                            and x != y
                            and y.count(",") < 3
                        ):
                            seen.add(norm(x))
                            dialogs.append((prev + norm(x), y, name))
                            stats[name] += 1
                            if prev:
                                stats["paired"] += 1
                prev = (
                    (
                        " ".join(tokens(x)[-6:])
                        + " rr "
                        + " ".join(tokens(y)[:4])
                        + " next "
                    )
                    if clean(x, 20) and clean(y, 35) and norm(x) not in held
                    else ""
                )

    def parquet(n, cap):
        f = pq.ParquetFile(root / (n + ".parquet"))
        for batch in f.iter_batches(batch_size=512, columns=["messages"]):
            for m in batch.to_pylist():
                cap -= 1
                if cap < 0:
                    return
                yield m["messages"]

    examples("everyday", parquet("everyday-conversations-llama3.1-2k", 2260), 300)
    examples("magpie", parquet("smoltalk", 16000), 100)

    def sample(n):
        return [
            x["row"]
            for x in json.loads((root / (n + "-sample.json")).read_text())["rows"]
        ]

    examples("ultrachat", (x["messages"] for x in sample("ultrachat_200k")), 30)
    examples(
        "oasst",
        (
            x["messages"]
            for x in sample("tulu-3-sft-mixture")
            if x["source"] == "ai2-adapt-dev/oasst1_converted"
        ),
        20,
    )
    for r in json.loads((root / "oracle.json").read_text()):
        q = norm(r["question"])
        a = str(r["answer"]).strip()
        if (
            r["question_type"]
            not in ("knowledge-update", "single-session-user", "multi-session")
            or q in held
        ):
            continue
        if not clean(a, 3) or not clean(r["question"], 16):
            continue
        # Derive short topic-changing examples from the answer-bearing turns.
        for session in reversed(r["haystack_sessions"]):
            hits = [
                s["content"]
                for s in session
                if s["role"] == "user"
                and (" " + norm(a) + " ") in (" " + norm(s["content"]) + " ")
            ]
            if not hits:
                continue
            x = norm(hits[-1])
            if x in held:
                break
            i = x.index(norm(a))
            w = " ".join(x[:i].split()[-3:] + x[i:].split()[:4])
            if clean(w, 8) and q not in seen:
                seen.add(q)
                context.append(w)
                dialogs.append((w + " rr next " + q, a, "long-" + r["question_type"]))
                stats["long-" + r["question_type"]] += 1
            break
    for n in ("smollm-corpus", "finemath", "fineweb-edu"):
        for r in sample(n):
            for phrase in re.split(r"(?<=\.)\s+", r["text"]):
                if (
                    clean(phrase, 12)
                    and len(phrase.split()) >= 6
                    and phrase.endswith(".")
                    and norm(phrase) not in held
                ):
                    docs.append(phrase)
                    stats[n] += 1
                    break
    for r in sample("ultrafeedback_binarized"):
        q = r["prompt"]
        good = r["chosen"][-1]["content"]
        bad = r["rejected"][-1]["content"]
        if (
            r["score_chosen"] > r["score_rejected"]
            and clean(q, 30)
            and norm(q) not in held
        ):
            # Preference spans are auxiliary language supervision only.
            a, b = [s.split(".")[0].strip() + "." for s in [good, bad]]
            if a != b and clean(a, 23) and clean(b, 23):
                prefs.append([norm(q), a, b])
                stats["prefs"] += 1
    data = dict(
        dialogs=dialogs, negative_context=sorted(set(context)), prefs=prefs, docs=docs
    )
    raw = json.dumps(data, ensure_ascii=False).encode()
    (C / "public.json").write_bytes(raw)
    print(stats, len(data["negative_context"]), flush=True)
    files = {
        f.name: hashlib.sha256(f.read_bytes()).hexdigest()
        for f in root.iterdir()
        if f.suffix == ".parquet"
        or f.name.endswith("-sample.json")
        or f.name in ["oracle.json", "playbook.mdx"]
    }
    (P / "public_manifest.json").write_text(
        json.dumps(
            dict(counts=stats, digest=hashlib.sha256(raw).hexdigest(), files=files),
            indent=2,
        )
        + "\n"
    )


if __name__ == "__main__":
    collect()
