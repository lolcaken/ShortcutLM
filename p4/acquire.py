from p4.resources import *
import urllib.parse as u


def fetch(n, c, s):
    d = json.loads((root / (n + ".json")).read_text())
    query = u.urlencode(dict(dataset=d["id"], config=c, split=s, offset=0, length=100))
    raw = get(
        n + "-sample.json", "https://datasets-server.huggingface.co/rows?" + query
    )
    print(n, len(json.loads(raw)["rows"]), flush=True)


def full(n, path):
    d = json.loads((root / (n + ".json")).read_text())
    buf = get(
        n + ".parquet",
        "https://huggingface.co/datasets/"
        + d["id"]
        + "/resolve/"
        + d["sha"]
        + "/"
        + path,
    )
    print(n, len(buf), flush=True)


if __name__ == "__main__":
    jobs = [
        ("ultrachat_200k", "default", "train_sft"),
        ("ultrafeedback_binarized", "default", "train_prefs"),
        ("finemath", "finemath-4plus", "train"),
        ("smollm-corpus", "cosmopedia-v2", "train"),
        ("fineweb-edu", "sample-10BT", "train"),
        ("tulu-3-sft-mixture", "default", "train"),
    ]
    with ThreadPoolExecutor(5) as pool:
        tasks = [pool.submit(fetch, *j) for j in jobs] + [
            pool.submit(
                full,
                "everyday-conversations-llama3.1-2k",
                "data/train_sft-00000-of-00001.parquet",
            ),
            pool.submit(
                full, "smoltalk", "data/smol-magpie-ultra/train-00000-of-00006.parquet"
            ),
        ]
        for j in tasks:
            if j.exception():
                print(str(j.exception())[:160])
