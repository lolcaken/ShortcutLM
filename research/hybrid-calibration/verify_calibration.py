"""Check the calibration action graph and optionally its macOS-signed payload."""
import hashlib
import os
from pathlib import Path
import plistlib
import subprocess
import sys
import tempfile

from build_shortcut import BROWSER, MENU, NATIVE, PENDING, URL, build, g
from compiler.validate import compiled, run

ROOT_HASH = "63343abfb89a6a03ebb57e9b3f5fa7be7c4f5c756f3017b3a8c488c3653e9179"


def verify_graph(raw):
    assert raw == build(), "Unsigned build differs from the deterministic compiler output"
    doc = plistlib.loads(raw)
    actions = doc["WFWorkflowActions"]
    menus = [a["WFWorkflowActionParameters"]["WFMenuItems"] for a in actions
             if "WFMenuItems" in a["WFWorkflowActionParameters"]]
    assert menus[0] == list(MENU)
    assert g.bounds(actions)
    print(f"Verified {len(actions)} generated actions and all menu entries", flush=True)
    return doc


def simulated(doc):
    import copy
    import json

    def play(choices, storage, input_=""):
        adjusted = copy.deepcopy(doc)
        for action in adjusted["WFWorkflowActions"]:
            p = action["WFWorkflowActionParameters"]
            kind = action["WFWorkflowActionIdentifier"].split("actions.", 1)[1]
            replacement = None
            if kind == "detect.text" and p["WFInput"]["Value"].get("Type") == "ExtensionInput":
                replacement = ("gettext", "WFTextActionText", input_)
            if kind == "getdevicedetails":
                replacement = ("gettext", "WFTextActionText", "fixture")
            if kind == "setitemname":
                replacement = ("gettext", "WFTextActionText", p["WFInput"])
            if kind == "openurl":
                replacement = ("showresult", "Text", p["WFInput"])
            if replacement:
                name, key, payload = replacement
                action.update(WFWorkflowActionIdentifier="is.workflow.actions." + name,
                              WFWorkflowActionParameters={"UUID": p["UUID"], key: payload})
        compiled.cache_clear()
        target.write_bytes(plistlib.dumps(adjusted))
        return run("calibration", answers=choices, draw=1234567, storage=storage,
                   native={"dates": iter([100, 200] * 9)})[0]

    old = Path.cwd()
    with tempfile.TemporaryDirectory() as folder:
        try:
            os.chdir(folder)
            target = Path("shortcuts/generated/calibration.shortcut")
            target.parent.mkdir(parents=True)
            for title, mode in MENU.items():
                if mode in ("native", "results"):
                    continue
                storage = {}
                messages = play([title], storage)
                assert messages[-1] == URL + "#mode=" + mode + "&nonce=1234567-1234567", messages
                assert storage[PENDING] == "1234567-1234567"
                assert json.loads(storage[BROWSER])["tests"]["ipc"]["status"] == "inconclusive"
                if mode == "all":
                    rows = json.loads(storage[NATIVE])["rows"]
                    assert len(rows) == 9 and all(row["elapsed_ms"] == 100 and
                                                   row["status"] == "pass" for row in rows)
                payload = '{"schema":1,"run_id":"1234567-1234567","tests":{"ipc":{"status":"pass"}}}'
                play([], storage, "SLMC1|9999999-1234567|" + payload)
                assert storage[BROWSER] != payload
                play([], storage, "SLMC1|1234567-1234567|" + payload)
                assert storage[BROWSER] == payload and storage[PENDING] == "none"
                exported = play(["View and export results", "View JSON"], storage)
                assert json.loads(exported[-1])["browser"]["tests"]["ipc"]["status"] == "pass"
            storage = {}
            play(["Native computation benchmark"], storage)
            assert len(json.loads(storage[NATIVE])["rows"]) == 9
            empty = play(["View and export results", "View JSON"], {})
            assert json.loads(empty[-1]) == {"schema": 1, "native": None, "browser": None}
        finally:
            os.chdir(old)
    print("Verified menu, pending, callback, nonce rejection, and result paths in interpreter fixtures")


def verify_signed(doc, file):
    data = file.read_bytes()
    assert data[:4] == b"AEA1", "Expected an Apple Archive signed shortcut"
    size = int.from_bytes(data[8:12], "little")
    chain = plistlib.loads(data[12:12 + size])["SigningCertificateChain"]
    assert len(chain) == 3 and hashlib.sha256(chain[-1]).hexdigest() == ROOT_HASH
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)

        def cli(*args):
            subprocess.run(args, cwd=folder, check=True)

        for i, cert in enumerate(chain):
            (folder / f"{i}.der").write_bytes(cert)
            cli("openssl", "x509", "-inform", "DER", "-in", f"{i}.der", "-out", f"{i}.pem")
        cli("openssl", "verify", "-CAfile", "2.pem", "-untrusted", "1.pem", "0.pem")
        cli("openssl", "x509", "-in", "0.pem", "-pubkey", "-noout", "-out", "key.pem")
        cli("aea", "decrypt", "-i", str(file.resolve()), "-o", "plain", "-sign-pub", "key.pem")
        raw = (folder / "plain").read_bytes()
        if not raw.startswith((b"bplist", b"<?xml")):
            cli("aa", "extract", "-i", "plain", "-d", "unpacked")
            plists = [p.read_bytes() for p in (folder / "unpacked").rglob("*") if p.is_file()]
            raw = next(p for p in plists if p.startswith((b"bplist", b"<?xml")))
    signed = plistlib.loads(raw)
    actions, expected = signed["WFWorkflowActions"], doc["WFWorkflowActions"]
    for action, source in zip(actions, expected):
        p = action["WFWorkflowActionParameters"]
        if (action["WFWorkflowActionIdentifier"] == "is.workflow.actions.conditional"
                and p.get("WFControlFlowMode") == 2
                and "WFInput" not in source["WFWorkflowActionParameters"]):
            p.pop("WFInput", None)
    assert actions == expected, "Signed action payload differs from generated source"
    print("Signed archive chain and action payload verified")


if __name__ == "__main__":
    unsigned = verify_graph(Path(sys.argv[1]).read_bytes())
    simulated(unsigned)
    if len(sys.argv) > 2:
        verify_signed(unsigned, Path(sys.argv[2]))
