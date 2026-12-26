"""Validate the Apple chain and compare the signed action list on macOS."""

import hashlib, gzip
import pathlib
import plistlib
import subprocess
import tempfile

Path = pathlib.Path
root = "63343abfb89a6a03ebb57e9b3f5fa7be7c4f5c756f3017b3a8c488c3653e9179"
generated = Path("shortcuts/generated")
if Path("v4/build.py").exists():
    import sys

    release = Path("shortcuts/release")
    large = release / "ExperimentalV4.shortcut"
    signed = b"".join(
        part.read_bytes()
        for part in sorted((release / "parts").glob("ExperimentalV4.*"))
    )
    assert (
        hashlib.sha256(signed).hexdigest()
        == "0d52721322fb761704d36e68785dcd180c4b160b83d5dd7df71a6ae585edaa03"
    )
    if large.exists():
        assert large.read_bytes() == signed
    else:
        large.write_bytes(signed)

    subprocess.run([sys.executable, "-m", "v4.build"], check=True)

    if Path("models/NanoV5/model.json").exists():
        parts = sorted((release / "parts").glob("NanoV5.*"))
        signed = b"".join(part.read_bytes() for part in parts)
        assert (
            hashlib.sha256(signed).hexdigest()
            == "e94a67faf8abefc9c0bf5bf299cb9575b5b676caea7be6772883f61f9a96b630"
        )
        preview = release / "NanoV5.shortcut"
        if preview.exists():
            assert preview.read_bytes() == signed
        else:
            preview.write_bytes(signed)
        subprocess.run([sys.executable, "-m", "v4.build", "NanoV5"], check=True)

if Path("shortcuts/release/51").is_dir():
    subprocess.run([sys.executable, "-m", "v51.release"], check=True)
    subprocess.run([sys.executable, "-m", "v51.family"], check=True)

if Path("shortcuts/release/56").is_dir():
    subprocess.run([sys.executable, "-m", "v56.release"], check=True)

if Path("shortcuts/release/56app3").is_dir():
    subprocess.run([sys.executable, "-m", "v56.app_release"], check=True)

if Path("shortcuts/release/564").is_dir():
    subprocess.run([sys.executable, "-m", "p4.release"], check=True)

for archive in generated.glob("*.shortcut.gz"):
    expanded = archive.with_suffix("")
    unpacked = gzip.decompress(archive.read_bytes())
    if expanded.exists():
        assert expanded.read_bytes() == unpacked
    else:
        expanded.write_bytes(unpacked)
for src in generated.glob("*.shortcut"):
    item = Path("shortcuts/release") / src.name
    data = item.read_bytes()
    assert data[:4] == b"AEA1"
    size = int.from_bytes(data[8:12], "little")
    chain = plistlib.loads(data[12 : 12 + size])["SigningCertificateChain"]
    assert len(chain) == 3 and hashlib.sha256(chain[-1]).hexdigest() == root
    with tempfile.TemporaryDirectory() as folder:

        def run(*args):
            subprocess.run(args, cwd=folder, check=True)

        for i, cert in enumerate(chain):
            Path(folder, f"{i}.der").write_bytes(cert)
            run(
                "openssl",
                "x509",
                "-inform",
                "DER",
                "-in",
                f"{i}.der",
                "-out",
                f"{i}.pem",
            )
        run("openssl", "verify", "-CAfile", "2.pem", "-untrusted", "1.pem", "0.pem")
        run("openssl", "x509", "-in", "0.pem", "-pubkey", "-noout", "-out", "key.pem")
        if not Path("/usr/bin/aea").exists():
            if src.name == "FamilyConversation56.shortcut":
                raise RuntimeError("Preview 4 requires verified signed payload and icon")
            print(item, "chain checked only")
            continue
        run(
            "aea",
            "decrypt",
            "-i",
            str(item.resolve()),
            "-o",
            "plain",
            "-sign-pub",
            "key.pem",
        )
        raw = Path(folder, "plain").read_bytes()
        print(item, raw[:16], len(raw), flush=True)
        if not raw.startswith((b"bplist", b"<?xml")):
            run("aa", "extract", "-i", "plain", "-d", "unpacked")
            files = [p for p in Path(folder, "unpacked").rglob("*") if p.is_file()]
            print([p.name for p in files], flush=True)
            raw = next(
                p.read_bytes()
                for p in files
                if p.read_bytes().startswith((b"bplist", b"<?xml"))
            )
        if src.name=="FamilyConversation56.shortcut":
            icon=plistlib.loads(raw)["WFWorkflowIcon"]
            expected_icon=plistlib.loads(src.read_bytes())["WFWorkflowIcon"]
            print("Signed Preview 4 icon", icon, flush=True)
            for k, value in expected_icon.items():
                assert icon.get(k)==value,(k,icon,value)
        actions = plistlib.loads(raw)["WFWorkflowActions"]
        expected = plistlib.loads(src.read_bytes())["WFWorkflowActions"]
        # The Apple serializer adds an input on End If delimiters.
        for a, b in zip(actions, expected):
            p = a["WFWorkflowActionParameters"]
            if (
                a["WFWorkflowActionIdentifier"] == "is.workflow.actions.conditional"
                and p.get("WFControlFlowMode") == 2
                and "WFInput" not in b["WFWorkflowActionParameters"]
            ):
                p.pop("WFInput", None)
        if actions != expected:
            print("Action counts", len(actions), len(expected))
            diffs = [i for i, (a,b) in enumerate(zip(actions, expected)) if a != b]
            print("Changed indices", diffs[:20])
            for i in diffs[:4]:
                print("Signed", i, str(actions[i])[:650])
                print("Source", i, str(expected[i])[:650])
        assert actions == expected
        print(item, len(actions), "actions match after normalizing End If")
