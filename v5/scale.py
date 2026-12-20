"""Estimate deployment costs and measure support for additional context routes."""

import json
from pathlib import Path
import numpy as np

p = Path(".cache/v5")
v = json.loads((p / "vocab.json").read_text())
word = {w: i for i, w in enumerate(v)}
# Optimistic upper bound. Count all base tokens including core task words
# and cross-sentence transitions, as the foundation stream does.
base = np.array([word[w.split("_")[-1]] for w in v], dtype=np.int64)
letters = np.array([ord(w[0]) - 96 if w != "~" else 0 for w in v], dtype=np.int64)
stream = np.memmap(p / "stream", dtype="<i4", mode="r").reshape(-1, 2)
rows = base[stream[:, 0]]
prev = letters[rows]
report = {}
code = rows.copy()
for order in (1, 2, 3):
    code *= 27
    code[order:] += prev[:-order]
    counts = np.unique(code[order:], return_counts=True)[1]
    report[str(order)] = {str(n): int((counts >= n).sum()) for n in [1, 3, 10, 100]}
report["targets"] = []
for size in [5, 25, 100, 500, 1000]:
    report["targets"].append(
        dict(
            millions=size,
            budget_millions=20 * size,
            seconds_at_nano_rate=round(20 * size * 0.84467),
            row_target=round((size * 1000000 - 489) / 96),
            decimal_MB_excluding_keys=size * 2,
        )
    )
print(report)
Path("benchmarks/v5-scale.json").write_text(json.dumps(report, indent=2))
