#!/usr/bin/env python3
"""Export the exact P/PPI governance journal for the r039 TSS campaign."""
from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path
import zipfile


ROOT = Path(__file__).resolve().parents[1]
HUB = ROOT.parent / ".pippi-hubs" / "ucm-tss-r039"
OUT = ROOT / "dist" / "UCM-r039-TSS-PIPPI-JOURNAL.zip"
FIXED = (1980, 1, 1, 0, 0, 0)
BOUNDARY = {"standing": "INFORMATION_ONLY", "authority_effect": "NONE",
            "real_a5": False, "g0": "CLOSED"}
MEMBERS = {
    "governance/ONBOARDING.json": HUB / "ONBOARDING.json",
    "governance/INTEGRATIONS.json": HUB / "INTEGRATIONS.json",
    "governance/STATUS.json": HUB / "STATUS.json",
    "governance/hub-events.jsonl": HUB / "hub-events.jsonl",
    "governance/project.json": HUB / "projects" / "ucm-tss-r039.json",
    "governance/opening.json": HUB / "turns" / "ucm-tss-r039" / "opening-c1e34137f1323e8991d10fac7f01fa3f0f0c9ba8a1472b10c22c0b6e1e7b5686.json",
    "governance/turn-record.json": HUB / "turns" / "ucm-tss-r039" / "turn-record-460b8a60eea14a93a8e4cbc6f72c7f310142cdd1a9488868ab4cd8e6527ef9fd.json",
    "governance/reconciliation.json": HUB / "turns" / "ucm-tss-r039" / "reconciliation-3ef4e448c8dd8b1cfd194931ea10ffa9be1add862cb78e9a5e9657669f3661f9.json",
}


def canonical(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


VERIFY = r'''#!/usr/bin/env python3
import hashlib, json, pathlib

root = pathlib.Path(__file__).resolve().parent
manifest = json.loads((root / "MANIFEST.json").read_text(encoding="utf-8"))
body = {k:v for k,v in manifest.items() if k != "journal_archive_root"}
canonical = lambda v: json.dumps(v, ensure_ascii=False, sort_keys=True,
    separators=(",", ":"), allow_nan=False).encode("utf-8")
if hashlib.sha256(canonical(body)).hexdigest() != manifest["journal_archive_root"]:
    raise SystemExit("REFUSED: JOURNAL_ARCHIVE_ROOT_MISMATCH")
expected = {row["path"]:row for row in manifest["members"]}
observed = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}
observed.discard("MANIFEST.json")
if observed != set(expected):
    raise SystemExit("REFUSED: JOURNAL_MEMBER_SET_MISMATCH")
for path,row in expected.items():
    raw=(root/path).read_bytes()
    if len(raw)!=row["bytes"] or hashlib.sha256(raw).hexdigest()!=row["sha256"]:
        raise SystemExit("REFUSED: JOURNAL_MEMBER_MISMATCH:"+path)
previous=None
events=[]
for line in (root/"governance/hub-events.jsonl").read_text(encoding="utf-8").splitlines():
    event=json.loads(line); event_body={k:v for k,v in event.items() if k!="event_root"}
    if event["previous_event_root"]!=previous or event["sequence"]!=len(events)+1:
        raise SystemExit("REFUSED: JOURNAL_CHAIN_MISMATCH")
    if hashlib.sha256(canonical(event_body)).hexdigest()!=event["event_root"]:
        raise SystemExit("REFUSED: JOURNAL_EVENT_ROOT_MISMATCH")
    previous=event["event_root"]; events.append(event)
if previous!=manifest["journal_head"] or len(events)!=manifest["event_count"]:
    raise SystemExit("REFUSED: JOURNAL_HEAD_MISMATCH")
print(json.dumps({"status":"PASS","journal_archive_root":manifest["journal_archive_root"],
    "journal_head":previous,"events":len(events),"standing":"INFORMATION_ONLY",
    "authority_effect":"NONE","real_a5":False,"g0":"CLOSED"},sort_keys=True))
'''.encode("utf-8")


START = b'''# UCM r039 TSS P/PPI journal archive

This portable archive preserves the exact project opening, additive r039
context replay inside the turn record, reported claims and evidence references,
reconciliation, and five-event P/PPI hub chain. It is a governance journal,
not the TSS integration subject and not authority. Run `python -B VERIFY.py`
after extraction.
'''


def build() -> tuple[bytes, dict[str, object]]:
    values = {name: path.read_bytes() for name, path in MEMBERS.items()}
    values["VERIFY.py"] = VERIFY
    values["START-HERE.md"] = START
    events = [json.loads(line) for line in values["governance/hub-events.jsonl"].decode("utf-8").splitlines()]
    rows = [{"path": name, "sha256": sha(raw), "bytes": len(raw)}
            for name, raw in sorted(values.items())]
    body = {"schema": "mosaic.ucm.tss-r039-pippi-journal-archive.v0.1",
        "project_id": "ucm-tss-r039",
        "turn_opening_root": "c1e34137f1323e8991d10fac7f01fa3f0f0c9ba8a1472b10c22c0b6e1e7b5686",
        "turn_bundle_root": "460b8a60eea14a93a8e4cbc6f72c7f310142cdd1a9488868ab4cd8e6527ef9fd",
        "reconciliation_root": "3ef4e448c8dd8b1cfd194931ea10ffa9be1add862cb78e9a5e9657669f3661f9",
        "journal_head": events[-1]["event_root"], "event_count": len(events),
        "members": rows, "member_count": len(rows), **BOUNDARY}
    manifest = {**body, "journal_archive_root": sha(canonical(body))}
    values["MANIFEST.json"] = canonical(manifest) + b"\n"
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_DEFLATED,
                         compresslevel=9) as output:
        for name, raw in sorted(values.items()):
            info=zipfile.ZipInfo(name,FIXED); info.create_system=3
            info.external_attr=0o100644<<16; info.compress_type=zipfile.ZIP_DEFLATED
            output.writestr(info,raw)
    return stream.getvalue(), manifest


def main() -> int:
    first, manifest = build(); second, second_manifest = build()
    if first != second or manifest != second_manifest:
        raise ValueError("nondeterministic journal archive")
    OUT.parent.mkdir(parents=True, exist_ok=True); OUT.write_bytes(first)
    print(json.dumps({"status":"PASS","path":str(OUT),"archive_sha256":sha(first),
        "journal_archive_root":manifest["journal_archive_root"],
        "journal_head":manifest["journal_head"],"members":manifest["member_count"],
        **BOUNDARY},sort_keys=True)); return 0


if __name__ == "__main__": raise SystemExit(main())
