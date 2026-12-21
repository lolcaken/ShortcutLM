"""Repeated isolated reference runs. Read Linux per-process high water RSS."""

from v56.spec import *
import subprocess, sys, statistics, time
from v56.weights import dest


def run():
    record = {}
    order = [
        (t + s, v)
        for t in widths
        for s, v in [("", "51"), ("", "56"), ("Direct", "56")]
    ]
    for n, v in order:
        samples = [
            json.loads(
                subprocess.check_output([sys.executable, "-m", "v56.evaluate", n, v])
            )
            for _ in range(3)
        ]
        key = n + v
        raw = (dest / (n + ("56" if v == "56" else "") + ".weights.txt")).read_bytes()
        begin = time.perf_counter()
        sha = hashlib.sha256(raw).hexdigest()
        doc = json.loads(raw)
        opened = time.perf_counter() - begin
        # Compare lazy JSON rows to eager JSON and fixed-width decimal text.
        text = doc["khello"]
        row = json.loads(text)["n"]
        packed = "".join(f"{x:02d}" for x in row)
        times = {}
        for label, fn in [
            ("json", lambda: json.loads(text)["n"]),
            ("packed", lambda: list(map(int, re.findall("[0-9]{2}", packed)))),
            ("warm", lambda: row),
        ]:
            assert fn() == row
            start = time.perf_counter()
            for _ in range(4096):
                fn()
            times[label] = (time.perf_counter() - start) * 1e6 / 4096
        record[key] = dict(
            bytes=len(raw),
            sha256=sha,
            open_and_hash_s=opened,
            row_us=times,
            samples=samples,
        )
        print(
            key,
            round(statistics.median(s["median120"][0]["total_us"] for s in samples), 1),
            flush=True,
        )
        del raw, doc
    Path("benchmarks/56/performance.json").write_text(
        json.dumps(record, indent=2) + "\n"
    )


if __name__ == "__main__":
    run()
