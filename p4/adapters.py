"""P4 channel gain weights. The only dynamic expression inputs are validated integers."""

from v56.state import *
from p4.runtime import ALIASES, manifest
import hashlib

# Only public jsDelivr GitHub files, no URL escapes, query, credentials or chat text.
URL = r"^https://cdn\.jsdelivr\.net/gh/[A-Za-z0-9-]+/[A-Za-z0-9_-]+@[A-Za-z0-9_.-]+/(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_-]+\.slma\.txt\Z"


def key(m):
    return (
        "|".join(
            [
                "SLMA1",
                m["id"],
                m["architecture"],
                m["tokenizer"],
                m["sha256"],
                str(m["width"]),
                "128",
            ]
        )
        + "|"
    )


def export(m, values):
    if len(values) != m["width"] or any(
        type(x) != int or not 100 <= x <= 159 for x in values
    ):
        raise ValueError("Expected one integer gain per channel, 100..159")
    data = key(m) + ",".join(map(str, values))
    return data + "|" + hashlib.sha256(data.encode()).hexdigest()


def path(m):
    return m["id"] + "-gain.txt"


def verify_adapter(g, m, raw):
    # Exact length and ASCII syntax precede every array read and numeric conversion.
    pattern = (
        r"^"
        + re.escape(key(m))
        + r"1[0-5][0-9](?:,1[0-5][0-9]){"
        + str(m["width"] - 1)
        + r"}\|[0-9a-f]{64}\Z"
    )
    # ICU backslash escapes are only needed for pipes and dots.
    with cond(ismatch(raw, pattern.replace(r"\-", "-")), 4, 0):
        g.fault(206)
    parts = split(raw, "|")
    vals = index(parts, 8)
    with cond(same_hash(digest(txt(key(m) + vals)), index(parts, 9)), 4, 0):
        g.fault(206)
    return split(vals, ",")


def attach_gains(g, m):
    for j in range(m["width"]):
        setn("gain" + str(j), 128)
    f = read(path(m))
    with has(f):
        vals = verify_adapter(g, m, text_of(f))
        for j in range(m["width"]):
            put("gain" + str(j), calc(index(vals, j + 1) + "+0"))


def custom(g, meta):
    setn("operation", 0)
    with menu(
        "$model · Output gains\nImport only from trusted sources. This changes the decoder, keeping the base weights.",
        ["From Files", "From jsDelivr", "Restore Base", "Back"],
    ) as c:
        c("From Files")
        put("adapter", text_of(file_input()))
        setn("operation", 1)
        c("From jsDelivr")
        url = emit(
            "ask",
            WFAskActionPrompt="Public jsDelivr GitHub URL ending in .slma.txt",
            WFInputType="Text",
        )
        with cond(ismatch(url, URL), 4, 0):
            g.fault(206)
        g.mark("download")
        put("adapter", text_of(emit("downloadurl", WFURL=fmt(url), WFHTTPMethod="GET")))
        setn("operation", 1)
        c("Restore Base")
        with menu(
            "Replace custom channel gains with neutral gains?", ["Restore", "Back"]
        ) as yes:
            yes("Restore")
            setn("operation", 2)
            yes("Back")
        c("Back")
    with cond("$operation", 2, 0):
        for i, m in enumerate(meta.values(), 1):
            with cond("$tier", 4, i):
                f = path(m)
                with cond("$operation", 4, 2):
                    sett("adapter", export(m, [128] * m["width"]))
                verify_adapter(g, m, "$adapter")
                g.mark("install")
                for dest in (f + ".staged.txt", f):
                    write(dest, "$adapter")
                    setn("wrote", 0)
                    fd = read(dest)
                    with has(fd):
                        put("wrote", same_hash(digest(text_of(fd)), digest("$adapter")))
                    with cond("$wrote", 4, 0):
                        g.fault(204)
                g.mark()
                setn("loaded", 0)
                sett("status", "Reload required")
                show("Channel gains saved. The next chat will reload the model.")


if __name__ == "__main__":
    import sys

    name, source, out = sys.argv[1:]
    m = manifest()[ALIASES[name]]
    Path(out).write_text(export(m, json.loads(Path(source).read_text())))
