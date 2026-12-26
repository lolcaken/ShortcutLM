"""SLMGuard, SLMTrace and SLMMemory. Emit only native actions."""

from v51.rows import *
from v51.build import copyfile
from v51.family import matches_digest, verify
from v4.build import has
from v56.weights import CDN, widths

errors = {
    206: ("adapter", "Invalid custom weights.", "Use a compatible adapter."),
    100: (
        "input",
        "Empty or over the input limit.",
        "Use a shorter message containing words or numbers.",
    ),
    200: ("install", "No local weights.", "Choose Download weights or Manual."),
    201: (
        "verify",
        "The file failed verification.",
        "Use the matching 5.6 file in Manual.",
    ),
    202: ("load", "Incompatible package.", "Install the matching 5.6 build."),
    203: ("load", "Wrong model dimensions.", "Reinstall the selected package."),
    204: (
        "save",
        "Disk verification failed.",
        "Check free space and Files permissions, then reopen.",
    ),
    205: (
        "verify",
        "The local hash self-test failed.",
        "Update Shortcuts and run Diagnostics.",
    ),
    300: (
        "arithmetic",
        "The numeric self-test failed.",
        "Stop using this build and check number formatting.",
    ),
    301: ("decode", "Invalid output token.", "Check the model in Diagnostics."),
    302: (
        "decode",
        "Reply stopped at the token limit.",
        "Try a higher limit in Settings.",
    ),
    400: ("decode", "No reply text.", "Try a shorter question or run Diagnostics."),
    401: ("decode", "Repetition stopped.", "Try a different prompt."),
    500: (
        "history",
        "Unrecognized or damaged transcript.",
        "Select a complete 5.6 transcript. Session unchanged.",
    ),
    501: (
        "history",
        "Chat save could not be confirmed.",
        "Chat remains available in this session. Export the transcript before leaving.",
    ),
    601: (
        "settings",
        "Settings save could not be confirmed.",
        "Changes work in this session. Check them again after reopening.",
    ),
    600: ("settings", "Invalid settings.", "Restore defaults or use Safe mode."),
    700: (
        "startup",
        "The last operation was interrupted.",
        "Choose Safe mode or Repair if this repeats.",
    ),
}


def report(name, code, stage=None):
    default, message, hint = errors.get(
        code, ("check", "Checks passed.", "Keep files downloaded for offline use.")
    )
    return dict(
        protocol=1,
        status=(
            "warning"
            if code in (302, 401, 501, 601, 700)
            else "error" if code else "ok"
        ),
        code=f"SLM-{code:03d}",
        stage=stage or default,
        model=name,
        version="5.6",
        message=message,
        hint=hint,
        retryable=code in (100, 200, 201, 204, 302, 400, 401, 500, 501, 600, 601, 700),
        diagnostic_id=f"56-{name}-{code:03d}",
    )


def read(path):
    return emit(
        "documentpicker.open",
        WFGetFilePath=path,
        WFShowFilePicker=False,
        WFGetFolderContents=False,
        WFFile={
            "fileLocation": {"relativeSubpath": ""},
            "filename": "Shortcuts",
            "displayName": "Shortcuts",
        },
        WFFileErrorIfNotFound=False,
    )


def write(path, data):
    emit(
        "documentpicker.save",
        WFInput=attach(data),
        WFAskWhereToSave=False,
        WFFileDestinationPath=path,
        WFSaveFileOverwrite=True,
    )


def text_of(x):
    return emit("detect.text", WFInput=attach(x))


def copy(x):
    emit("setclipboard", WFInput=attach(x), WFLocalOnly=True)


def announce(name, body):
    emit(
        "notification",
        WFNotificationActionTitle=name + " · ShortcutLM 5.6",
        WFNotificationActionBody=body,
        WFNotificationActionSound=False,
    )


class Guard:
    def __init__(self, name):
        self.name = name
        self.journal = "ShortcutLM-" + name + "-56-stage.txt"

    def mark(self, stage="idle"):
        write(self.journal, txt(stage))

    def fault(self, code, stop=True):
        item = report(self.name, code)
        put("log", txt(json.dumps(item, separators=(",", ":"))))
        show(item["code"] + " • " + item["message"] + " " + item["hint"])
        with cond("$debug", 4, 1):
            with menu("Redacted error report", ["Copy JSON", "Skip"]) as choose:
                choose("Copy JSON")
                copy("$log")
                choose("Skip")
        if stop:
            self.mark()
            emit("exit")

    def start(self):
        for key in ["safe", "debug", "repair"]:
            put(key, number(0))
        put(
            "log",
            txt(
                json.dumps(
                    report(self.name, 0, "ready") | {"message": "Runtime started."}
                )
            ),
        )
        marker = read(self.journal)
        with has(marker):
            prev = text_of(marker)
            with cond(count(matches(prev, "^idle$")), 4, 0):
                self.fault(700, False)
                for stage in [
                    "download",
                    "install",
                    "weights",
                    "inference",
                    "history",
                    "check",
                ]:
                    with cond(count(matches(prev, "^" + stage + "$")), 4, 1):
                        show("Last stage • " + stage)
                self.mark()

    def exact(self, x, wanted, code):
        with cond(count(matches(txt(x), "^" + str(wanted) + "$")), 4, 0):
            self.fault(code)

    def vector(self, row, d):
        n = count(row)
        for op in (0, 2):
            with cond(n, op, 2 * d):
                self.fault(203)
        return row

    def validate_token(self):
        for op, n in [(0, 1), (2, 2048)]:
            with cond("$code", op, n):
                self.fault(301)

    def check(self):
        self.mark("check")
        with cond(matches_digest(txt("abc"), hashlib.sha256(b"abc").hexdigest()), 4, 0):
            self.fault(205)
        row = self.vector(value(parse(txt('{"n":[8,9,75,35]}')), "n"), 2)
        # Centered recurrence in the same scale as the deployment kernels.
        result = calc(
            "("
            + index(row, 1)
            + "-50)*"
            + index(row, 4)
            + "/70+"
            + index(row, 2)
            + "-50"
        )
        for op in (0, 2):
            with cond(result, op, -62):
                self.fault(300)
        zeros = self.vector(value(parse(txt('{"n":[0,0]}')), "n"), 1)
        self.exact(index(zeros, 1), 0, 300)
        self.mark()
        put("log", txt(json.dumps(report(self.name, 0))))
        show("PASS • SHA-256, JSON, zero coefficient and recurrent update (−62).")

    def support(self):
        with menu(
            "Diagnostics and recovery",
            ["Self-test", "Copy redacted JSON", "Repair on launch", "Back"],
        ) as option:
            option("Self-test")
            self.check()
            option("Copy redacted JSON")
            copy("$log")
            option("Repair on launch")
            show(
                "Reopen this shortcut. Choose Options → Repair, then choose your model variant. Your saved transcripts stay in Files."
            )
            option("Back")

    def history(self, option):
        delimiter = "\n---ShortcutLM56---\n"
        with cond("$safe", 4, 1):
            show("Transcript files are disabled in Safe mode.")
        with cond("$safe", 4, 0):
            body = txt("ShortcutLM transcript 56\n$history")
            checksum = digest(body)
            copyfile(txt(body + delimiter + checksum))
        option("Read transcript")
        with cond("$safe", 4, 1):
            show("Transcript files are disabled in Safe mode.")
        with cond("$safe", 4, 0):
            file = file_input()
            self.mark("history")
            raw = text_of(file)
            parts = emit(
                "text.split",
                text=attach(raw),
                WFTextSeparator="Custom",
                WFTextCustomSeparator=delimiter,
                **{"Show-text": True},
            )
            self.exact(count(parts), 2, 500)
            body = get(parts, number(1))
            checksum = get(parts, number(2))
            self.exact(count(matches(body, r"^ShortcutLM transcript 56\n")), 1, 500)
            expected = digest(body)
            self.exact(count(matches(checksum, fmt("(?i)^" + expected + "$"))), 1, 500)
            self.mark()
            show(body)

    def verify_saved(self, path, sha):
        verify(read(path), sha)

    def setup(self, variant, meta):
        sha = meta["sha256"]
        cache = "ShortcutLM-" + variant + "-56-" + sha[:12] + ".txt"
        backup = cache + ".backup.txt"
        filename = meta["file"]
        self.mark("weights")
        put("verified", number(0))
        put("restore", number(0))
        with cond("$repair", 4, 0):
            current = read(cache)
            with has(current):
                verify(current, sha)
                with cond("$verified", 4, 0):
                    self.fault(201, False)
            with cond("$verified", 4, 0):
                other = read(backup)
                with has(other):
                    verify(other, sha)
                    with cond("$verified", 4, 1):
                        put("restore", number(1))
                        announce(self.name, "Restoring the verified backup…")
        with cond("$verified", 4, 0):
            self.mark()
            size = f"{meta['bytes']/1e6:.2f} MB"
            with menu(
                f"SLM-200 • Install {filename} ({size})\nCDN time depends on your connection. Manual opens Files.",
                ["Download weights", "Manual", "Cancel"],
            ) as choice:
                choice("Download weights")
                self.mark("download")
                announce(self.name, "Downloading " + size + " via jsDelivr…")
                remote = emit(
                    "downloadurl",
                    WFURL=meta.get("cdn", CDN) + filename,
                    WFHTTPMethod="GET",
                )
                verify(remote, sha)
                choice("Manual")
                local = file_input()
                self.mark("weights")
                verify(local, sha)
                choice("Cancel")
                emit("exit")
            with cond("$verified", 4, 0):
                self.fault(201)
            self.mark("install")
            # Persist a verified recovery copy before touching the primary file.
            write(backup, "$source")
            self.verify_saved(backup, sha)
            with cond("$verified", 4, 0):
                self.fault(204)
            put("restore", number(1))
        with cond("$restore", 4, 1):
            self.mark("install")
            write(cache, "$source")
            self.verify_saved(cache, sha)
            with cond("$verified", 4, 0):
                self.fault(204)
        self.mark("weights")
        put("weights", parse("$source"))
        put("source", txt(" "))
        for key, want, code in [
            ("format", meta.get("format", 56), 202),
            ("width", meta["width"], 203),
            ("params", meta["parameters"], 203),
        ]:
            self.exact(value("$weights", key), want, code)
        put("params", number(meta["parameters"]))
        put("model", txt(variant))
        put("vocab", value("$weights", "outputs"))
        self.exact(count("$vocab"), meta.get("outputs", 2048), 203)
        self.mark()
