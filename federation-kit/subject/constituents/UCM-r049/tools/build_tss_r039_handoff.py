#!/usr/bin/env python3
"""Build the deterministic, focused r039 TSS integration handoff."""
from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path
import zipfile


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dist" / "UCM-r039-TSS-INTEGRATION-HANDOFF-REPAIRED-r001.zip"
FIXED = (1980, 1, 1, 0, 0, 0)
BOUNDARY = {
    "standing": "INFORMATION_ONLY",
    "authority_effect": "NONE",
    "real_a5": False,
    "g0": "CLOSED",
}
FILES = (
    "README.md",
    "docs/GLOSSARY.md",
    "docs/SYSTEM-CATALOG.md",
    "docs/TEMPORAL-STATE-SYSTEMS.md",
    "examples/temporal-state-systems/DEMONSTRATION-SUITE.json",
    "evidence/r039-tss/POSITIVE-QUALIFICATION.json",
    "program/tss-r039/PIPPI-TURN-OPENING-REQUEST.json",
    "program/tss-r039/PROGRAM.json",
    "program/tss-r039/SOURCE-DENOMINATOR.json",
    "program/tss-r039/WORK-INVENTORY.json",
    "skill/ucm-pippi-mediated-agent/SKILL.md",
    "skill/ucm-pippi-mediated-agent/references/temporal-state-systems.md",
    "spec/amcas-baseline/AMCAS-UCM-PARITY-CONTRACT.json",
    "spec/PIPPI-CAPABILITY-SURFACE-REGISTRY.json",
    "spec/PIPPI-CONSTITUTIONAL-STANDARDS-ATLAS.json",
    "spec/PIPPI-MEDIATION-LIBRARY.json",
    "spec/PIPPI-PIPELINE-MODEL.json",
    "spec/TEMPORAL-STATE-CONTRACT.json",
    "spec/TEMPORAL-STATE-IR.json",
    "dist/UCM-r039-TSS-OPERATOR-REVIEW-READY-REPAIRED-r001/RUN.cmd",
    "dist/UCM-r039-TSS-OPERATOR-REVIEW-READY-REPAIRED-r001/RUN.ps1",
    "dist/UCM-r039-TSS-OPERATOR-REVIEW-READY-REPAIRED-r001/START-HERE.md",
    "dist/UCM-r039-TSS-OPERATOR-REVIEW-READY-REPAIRED-r001/UCM-r039-TSS-OPERATOR-KIT-REPAIRED-r001.zip",
)


def canonical(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


VERIFY = r'''#!/usr/bin/env python3
import hashlib, json, pathlib, sys

root = pathlib.Path(__file__).resolve().parent
manifest = json.loads((root / "MANIFEST.json").read_text(encoding="utf-8"))
body = {k: v for k, v in manifest.items() if k != "handoff_root"}
canonical = json.dumps(body, ensure_ascii=False, sort_keys=True,
                       separators=(",", ":"), allow_nan=False).encode("utf-8")
if hashlib.sha256(canonical).hexdigest() != manifest["handoff_root"]:
    raise SystemExit("REFUSED: HANDOFF_ROOT_MISMATCH")
expected = {row["path"]: row for row in manifest["members"]}
observed = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}
observed.discard("MANIFEST.json")
if observed != set(expected):
    raise SystemExit("REFUSED: HANDOFF_MEMBER_SET_MISMATCH")
for path, row in expected.items():
    raw = (root / path).read_bytes()
    if len(raw) != row["bytes"] or hashlib.sha256(raw).hexdigest() != row["sha256"]:
        raise SystemExit("REFUSED: HANDOFF_MEMBER_MISMATCH:" + path)
print(json.dumps({"status":"PASS","handoff_root":manifest["handoff_root"],
    "members":len(expected),"standing":"INFORMATION_ONLY","authority_effect":"NONE",
    "real_a5":False,"g0":"CLOSED"}, sort_keys=True))
'''.encode("utf-8")

START = b'''# UCM v0.1 r039 TSS focused integration handoff

This repaired-r001 archive binds the r039 Temporal State Systems contract, UCL/Tessera
lowering, 45-cell three-realization demonstration, P/PPI governance records,
AMCAS/Atlas projections, focused positive qualification, and the exact
builder-authored operator kit. It is a focused successor handoff, not a claim
that predecessor review and lineage archives absent from the inherited r038
workspace have been reconstructed.

Run `python -B VERIFY.py` after extraction. To perform the operator Tier 1
court on Windows, open `operator/RUN.cmd`. The builder ran only the zero-attack
custody preflight and did not execute the adversarial cases. The prior HOLD
evidence is retained inside the repaired operator kit.
'''


def payloads() -> dict[str, bytes]:
    result = {"VERIFY.py": VERIFY, "START-HERE.md": START}
    for relative in FILES:
        target = ROOT / relative
        if not target.is_file():
            raise FileNotFoundError(relative)
        name = relative
        prefix = "dist/UCM-r039-TSS-OPERATOR-REVIEW-READY-REPAIRED-r001/"
        if relative.startswith(prefix):
            name = "operator/" + relative[len(prefix):]
        result[name] = target.read_bytes()
    return result


def build() -> tuple[bytes, dict[str, object]]:
    values = payloads()
    rows = [{"path": name, "sha256": sha(raw), "bytes": len(raw)}
            for name, raw in sorted(values.items())]
    body = {
        "schema": "mosaic.ucm.tss-r039-focused-integration-handoff-repaired-r001.v0.1",
        "public_version": "v0.1",
        "engineering_revision": "r039",
        "subject": "TEMPORAL_STATE_SYSTEMS",
        "realizations": [
            "AUTHORITATIVE_EVENT_STREAM",
            "CURRENT_STATE_TRANSACTIONAL_CHANGE_FEED",
            "BASE_SNAPSHOT_SUFFIX_ARCHIVE",
        ],
        "matrix_cell_count": 45,
        "operator_tier1_executed_by_builder": False,
        "full_predecessor_replay_complete": False,
        "members": rows,
        "member_count": len(rows),
        **BOUNDARY,
    }
    manifest = {**body, "handoff_root": sha(canonical(body))}
    values["MANIFEST.json"] = canonical(manifest) + b"\n"
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_DEFLATED,
                         compresslevel=9) as output:
        for name, raw in sorted(values.items()):
            info = zipfile.ZipInfo(name, FIXED)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            output.writestr(info, raw)
    return stream.getvalue(), manifest


def verify(raw: bytes, expected: dict[str, object]) -> None:
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)) or any(name.startswith("/") or ".." in Path(name).parts for name in names):
            raise ValueError("unsafe or duplicate archive member")
        observed = json.loads(archive.read("MANIFEST.json"))
        if observed != expected:
            raise ValueError("manifest mismatch")
        for row in observed["members"]:
            value = archive.read(row["path"])
            if len(value) != row["bytes"] or sha(value) != row["sha256"]:
                raise ValueError("member mismatch: " + row["path"])


def main() -> int:
    first, manifest = build()
    second, second_manifest = build()
    if first != second or manifest != second_manifest:
        raise ValueError("nondeterministic handoff")
    verify(first, manifest)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(first)
    print(json.dumps({"status": "PASS", "path": str(OUT),
        "archive_sha256": sha(first), "handoff_root": manifest["handoff_root"],
        "members": manifest["member_count"], **BOUNDARY}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
