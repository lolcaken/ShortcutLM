"""Micro Auto. Only a fixed release URL is contacted, before any user prompt."""

from v51.rows import *
from v4.build import has

TAG = "v5.1.0-micro-auto.1"
URL = (
    "https://github.com/lolcaken/ShortcutLM/releases/download/"
    + TAG
    + "/Micro51.weights.txt"
)
CACHE = "ShortcutLM-Micro51-feb49e9e.txt"


def open_cache():
    return emit(
        "documentpicker.open",
        WFGetFilePath=CACHE,
        WFShowFilePicker=False,
        WFGetFolderContents=False,
        WFFile={"fileLocation": {"relativeSubpath": ""}, "filename": "Shortcuts", "displayName": "Shortcuts"},
        WFFileErrorIfNotFound=False,
    )


def verify(file, expected):
    # Normalize the *digest* only. Hash exactly the text we also parse.
    put("source", emit("detect.text", WFInput=attach(file)))
    actual = digest("$source")
    cleaned = emit("text.trimwhitespace", WFInput=attach(actual))
    put(
        "actual",
        emit(
            "text.changecase",
            text=attach(cleaned),
            WFCaseType="lowercase",
            **{"Show-text": True}
        ),
    )
    put("verified", number(0))
    with group(
        "conditional",
        WFInput=dict(Type="Variable", Variable=attach("$actual")),
        WFCondition=4,
        WFConditionalActionString=expected,
    ):
        put("verified", number(1))


def bootstrap(meta):
    expected = meta["sha256"]
    put("verified", number(0))
    local = open_cache()
    with has(local):
        verify(local, expected)
        with cond("$verified", 4, 0):
            with menu(
                "The cached Micro file failed verification. Replace it with a new 42.7 MB download?",
                ["Download again", "Cancel"],
            ) as choose:
                choose("Download again")
                put("verified", number(0))
                choose("Cancel")
                emit("exit")
    with cond("$verified", 4, 0):
        remote = emit("downloadurl", WFURL=URL, WFHTTPMethod="GET")
        verify(remote, expected)
        with cond("$verified", 4, 0):
            show(
                "The download did not match the Micro package. Nothing was saved.\nExpected "
                + expected
                + "\nReceived $actual"
            )
            emit("exit")
        emit(
            "documentpicker.save",
            WFInput=attach("$source"),
            WFAskWhereToSave=False,
            WFFileDestinationPath=CACHE,
            WFSaveFileOverwrite=True,
        )
        put("saved", number(0))
        saved = open_cache()
        with has(saved):
            verify(saved, expected)
            put("saved", "$verified")
        with cond("$saved", 4, 0):
            show(
                "Micro could not confirm the saved copy. Check Shortcuts folder access and free space."
            )
            emit("exit")
    put("width", number(meta["width"]))
    put("model", txt("Micro Auto"))


if __name__ == "__main__":
    from v51.build import generate

    generate("Micro", auto=True)
