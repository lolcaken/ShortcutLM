"""Native, bounded state. Strict shape checks precede every conversion."""

from v56.guard import *
from v56.weights import names
from v51.build import defaults

CONFIG = "ShortcutLM-56-settings.txt"
CHAT = "ShortcutLM-56-chats.txt"
SEP = "~slm56~"
SEAL = "~seal56~"
fields = {
    "tier": "[1-6]",
    "limit": "16|32|64|128|256",
    "cap": "16|24|32",
    "temp": "0|5|10|20",
    "context": "[01]",
    "autosave": "[01]",
    "details": "[01]",
    "debug": "[01]",
    "stream": "[01]",
}


def setn(k, v):
    put(k, number(v))


def sett(k, v):
    put(k, txt(v))


def ismatch(x, rex):
    return count(matches(txt(x), rex))


def split(x, sep):
    return emit(
        "text.split",
        text=attach(x),
        WFTextSeparator="Custom",
        WFTextCustomSeparator=sep,
        **{"Show-text": True},
    )


def item(seq, i):
    return get(seq, number(i))


def shape(body, config, tiers=6):
    if config:
        spec = SEP.join(
            "(?:" + v + ")" for v in [f"[1-{tiers}]", *list(fields.values())[1:]]
        )
        return ismatch(body, "^P56" + SEP + spec + "$")
    return ismatch(
        body,
        r"(?s)^H56"
        + SEP
        + "(?:[0-9]|1[0-2])"
        + SEP
        + (".{1,512}" if tiers == 6 else ".{1,8192}")
        + SEP
        + ".{1,80000}"
        + SEP
        + ".{1,80000}$",
    )


def backup(path):
    # Save File may add a text extension when its input is text.
    return path + ".bak.txt"


def same_hash(left, right):
    # Only the input contains magic variables. The pattern is constant.
    # Fail closed even if both hash outputs are empty.
    pair = txt(left + ":" + right)
    return count(matches(pair, r"(?i)^\s*([0-9a-f]{64})\s*:\s*\1\s*$"))


def init_settings():
    defaults()
    for k, n in [
        ("tier", 1),
        ("context", 1),
        ("autosave", 1),
        ("debug", 0),
        ("stream", 1),
    ]:
        setn(k, n)


def empty_chat():
    for k in ["prior", "history", "older"]:
        sett(k, "—")
    setn("turns", 0)


class Session(Guard):
    def __init__(self, tiers=6):
        self.tiers = tiers
        self.chat_path = CHAT if tiers == 6 else "ShortcutLM-564-chats.txt"
        self.settings = CONFIG if tiers == 6 else "ShortcutLM-564-settings.txt"
        super().__init__("ShortcutLM")
        self.journal = (
            "ShortcutLM-56-stage.txt" if tiers == 6 else "ShortcutLM-564-stage.txt"
        )

    def mark(self, stage="idle"):
        write(self.journal, txt(stage + "|$lastError"))

    def verify_saved(self, path, sha):
        # Never replace verified in-memory bytes with an untrusted disk read.
        setn("verified", 0)
        for _ in range(2):
            with cond("$verified", 4, 0):
                fd = read(path)
                with has(fd):
                    contents = text_of(fd)
                    with has(contents):
                        put("verified", matches_digest(contents, sha))

    def fault(self, code, stop=True):
        sett("lastError", f"SLM-{code:03d}")
        if code == 401:
            setn("timeValid", 0)
        item = report("$model", code)
        if self.tiers == 3 and code == 201:
            item["hint"] = (
                "Choose the matching P4 weights in Manual or download a fresh copy. Previous verified files are kept."
            )
        if self.tiers == 3 and code == 206:
            item["hint"] = (
                "Check the model ID, width and SHA-256. Restore Base to stop using a custom adapter."
            )
        if code == 204:
            item["message"] = "The saved weight file failed verification."
            item["hint"] = (
                "Open Model Manager and verify the model again. No unverified weights were loaded."
            )
        if code == 100:
            item["hint"] = (
                "Use up to $cap tokens including context. Start New Chat to reset it."
                if self.tiers == 6
                else "Send 1 to $cap input tokens. Shorten the message or change Settings → Conversation."
            )
        sett("log", json.dumps(item, separators=(",", ":")))
        if stop or code in (100, 500, 600):
            self.mark()
        with cond("$debug", 4, 1):
            copy("$log")
        show(item["code"] + " • " + item["message"] + " " + item["hint"])
        if stop:
            emit("exit")

    def boot(self):
        init_settings()
        empty_chat()
        for key in [
            "safe",
            "repair",
            "loaded",
            "screen",
            "dirty",
            "historyBlocked",
            "settingsBlocked",
            "historyReady",
            "regen",
            "fresh",
            "clockReady",
            "pauseHistory",
            "pauseSettings",
            "saveTurn",
            "quit",
        ]:
            setn(key, 0)
        sett("lastError", "None")
        sett("model", "ShortcutLM")
        sett("status", "Not loaded")
        sett(
            "log",
            json.dumps(report(self.name, 0, "ready") | {"message": "Session started."}),
        )
        sett("snapshot", "No snapshot yet. Choose Refresh Status.")
        f = read(self.journal)
        with has(f):
            x = text_of(f)
            with cond(ismatch(x, r"^[a-z]+[|](?:None|SLM-[0-9]{3})$"), 4, 1):
                put("lastError", item(split(x, "|"), 2))
            with cond(ismatch(x, r"^turn[|]"), 4, 1):
                # Cancel in Ask for Input stops iOS before a turn can be committed.
                announce(
                    "ShortcutLM",
                    "Last turn was cancelled or interrupted. Your previous saved chat is available if present.",
                )
                self.mark()
            with cond(ismatch(x, r"^(?:idle|turn)[|](?:None|SLM-[0-9]{3})$"), 4, 0):
                self.fault(700, False)
                for stage in [
                    "weights",
                    "download",
                    "install",
                    "inference",
                    "history",
                    "settings",
                    "check",
                    "monitor",
                ]:
                    with cond(ismatch(x, "^" + stage + r"[|]"), 4, 1):
                        show("Last stage • " + stage)
                self.mark()
        self.restore(True)

    def restore(self, config):
        path = self.settings if config else self.chat_path
        code = 600 if config else 500
        setn("valid", 0)
        setn("damaged", 0)
        for which, f in enumerate([path, backup(path), path + ".bak"]):
            with cond("$valid", 4, 0):
                fd = read(f)
                with has(fd):
                    setn("damaged", 1)
                    sealed = text_of(fd)
                    chunks = split(sealed, SEAL)
                    with cond(count(chunks), 4, 2):
                        body = item(chunks, 1)
                        checksum = item(chunks, 2)
                        with cond(shape(body, config, self.tiers), 4, 1):
                            entries = split(body, SEP)
                            with cond(count(entries), 4, 10 if config else 5):
                                with cond(same_hash(checksum, digest(body)), 4, 1):
                                    if config:
                                        for i, k in enumerate(fields, 2):
                                            put(k, calc(item(entries, i) + "+0"))
                                    else:
                                        put("turns", calc(item(entries, 2) + "+0"))
                                        for i, k in enumerate(
                                            ["prior", "history", "older"], 3
                                        ):
                                            put(k, item(entries, i))
                                    setn("valid", 1)
                                    if which:
                                        show(
                                            f"SLM-{code} • Recovered the verified backup. The primary copy will be repaired on the next save."
                                        )
                                        sett("lastError", f"SLM-{code}")
        with cond("$valid", 4, 0):
            with cond("$damaged", 4, 1):
                setn("settingsBlocked" if config else "historyBlocked", 1)
                self.fault(code, False)
                if config:
                    setn("autosave", 0)
                show(
                    "Both copies are invalid. Automatic overwrites are blocked. Use Reset & Recovery."
                )
        if not config:
            setn("historyReady", 1)

    def save_problem(self, config, clearing):
        code = 601 if config else 501
        setn("pauseSettings" if config else "pauseHistory", 1)
        sett("lastError", f"SLM-{code}")
        info = report("$model", code)
        info["copy"] = "$savingCopy"
        info["reason"] = "$saveReason"
        if clearing:
            info["message"] = "Clearing chat files could not be confirmed."
            info["hint"] = (
                "Check the saved files in Files. Older copies may still exist."
            )
        sett("log", json.dumps(info, separators=(",", ":")))
        with cond("$debug", 4, 1):
            copy("$log")
        notice = info["code"] + " • " + info["message"] + " " + info["hint"]
        if config or clearing:
            show(notice)
        else:
            announce("ShortcutLM", notice)
            sett("reply", "$reply\nSession only · history save unconfirmed")

    def persist(self, config, clearing=False):
        path = self.settings if config else self.chat_path
        keys = list(fields) if config else ["turns", "prior", "history", "older"]
        payload = txt(
            ("P56" if config else "H56") + SEP + SEP.join("$" + k for k in keys)
        )
        self.mark("settings" if config else "history")
        put("writeOK", shape(payload, config, self.tiers))
        sett("savingCopy", "payload")
        sett("saveReason", "invalid shape")
        with cond("$writeOK", 4, 1):
            sealed = txt(payload + SEAL + digest(payload))
            expected = digest(sealed)
            # One retry for a stale provider read. Never rewrite a failed
            # backup or advance to the primary on an unverified read.
            for target, label in [(backup(path), "backup"), (path, "primary")]:
                with cond("$writeOK", 4, 1):
                    sett("savingCopy", label)
                    sett("saveReason", "missing file")
                    write(target, sealed)
                    setn("writeOK", 0)
                    for _ in range(2):
                        with cond("$writeOK", 4, 0):
                            disk = read(target)
                            with has(disk):
                                saved = text_of(disk)
                                sett("saveReason", "empty text")
                                with has(saved):
                                    sett("saveReason", "digest mismatch")
                                    put("writeOK", same_hash(digest(saved), expected))
        with cond("$writeOK", 4, 0):
            self.save_problem(config, clearing)
        self.mark()


def monitor(g, meta):
    with menu(
        "SLMMonitor • $model\n$status · last error $lastError\n$snapshot",
        ["Refresh Status", "Back"],
    ) as choose:
        choose("Refresh Status")
        g.mark("monitor")
        sett("power", "N/A")
        battery = emit("getbatterylevel")
        with has(battery):
            with cond(ismatch(battery, r"^(?:[0-9]{1,2}|100)$"), 4, 1):
                sett("power", battery + "%")
        sett("speed", "N/A")
        sett("memory", "N/A")
        sett("footprint", "N/A")
        for i, n in enumerate(meta, 1):
            with cond("$tier", 4, i):
                m = meta[n]
                f = read(cache_name(n, m))
                with has(f):
                    with cond(matches_digest(text_of(f), m["sha256"]), 4, 1):
                        sett("memory", f"{m['bytes']:,} B verified • primary file")
                    with cond(
                        count(matches("$actual", r"(?i)^\s*" + m["sha256"] + r"\s*$")),
                        4,
                        0,
                    ):
                        sett("memory", "Invalid file • use Repair")
                        sett("lastError", "SLM-201")
                raw = (
                    m.get("numeric")
                    or m["rows"] * 2 * m["width"] + (m["width"] * 13 + 12) * 4
                )
                sett("footprint", f"{raw:,} B estimated numeric payload")
        with cond("$clockReady", 4, 1):

            def millis(x):
                return emit(
                    "format.date",
                    WFDate=attach(x),
                    WFDateFormatStyle="Custom",
                    WFDateFormat="A",
                    WFTimeFormatStyle="None",
                )

            a, b = millis("$started"), millis("$finished")
            with cond(ismatch(a, "^[0-9]{1,8}$"), 4, 1):
                with cond(ismatch(b, "^[0-9]{1,8}$"), 4, 1):
                    diff = calc(b + "-" + a)
                    with cond(diff, 2, 0):
                        with cond(diff, 0, 86400000):
                            rate = calc("floor(100000*$lastTokens/" + diff + ")/100")
                            sett(
                                "speed",
                                "$timedModel • " + diff + " ms · " + rate + " tokens/s",
                            )
        now = emit("date", WFDateActionMode="Current Date")
        sett(
            "snapshot",
            "Updated "
            + now
            + "\nBattery $power\nWeights $memory\n$footprint\nLast inference $speed\nCPU, RAM and free space • N/A",
        )
        g.mark()
        show("SLMMonitor • $model\n$status · last error $lastError\n$snapshot")
        choose("Back")


def cache_name(n, m):
    return "ShortcutLM-" + n + "-56-" + m["sha256"][:12] + ".txt"
