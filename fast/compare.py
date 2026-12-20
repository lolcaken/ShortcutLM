"""Evaluate previously released V2 exports on the same fresh prompt set."""

from fast.audit import probes
from v2.evaluate import decode, load
from pathlib import Path
import csv, json, gzip, torch as t

qs, ys = zip(*probes())
names = ["nano2", "micro2", "experimental2"]
outputs = []
for name in names:
    m, v, _ = load(name)
    cfg = json.loads(
        gzip.decompress(Path("models", name, "native.json.gz").read_bytes())
    )
    m.load_state_dict({k: t.tensor(x) for k, x in cfg["w"].items()})
    out = decode(m, v, qs, cfg["allowed"])
    print(name, sum(x == y for x, y in zip(out, ys)), len(qs))
    outputs.append(out)
with open("benchmarks/fast-v2-fresh.tsv", "w") as f:
    w = csv.writer(f, delimiter="\t", lineterminator="\n")
    w.writerow(["prompt", "target"] + names)
    w.writerows(zip(qs, ys, *outputs))
