#!/usr/bin/env python3
"""Build the compact, exact r047 independent-review packet."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import zipfile


ROOT = Path(__file__).resolve().parents[1]
CAMPAIGN = ROOT / "campaign/review-convergence-r047"
HANDOFF = ROOT / "dist/UCM-r047-REVIEW-CONVERGENCE-OPERATOR-REVIEW-READY/handoff"
PREDECESSOR = ROOT / "review/r046-independent-return"
BOUNDARY = {"standing": "INFORMATION_ONLY", "authority_effect": "NONE",
            "real_a5": False, "g0": "CLOSED"}
FIXED = (1980, 1, 1, 0, 0, 0)


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load_bytes_json(raw):
    value = json.loads(raw.decode("utf-8"))
    if type(value) is not dict:
        raise SystemExit("REVIEW_PACKET_JSON_OBJECT_REQUIRED")
    return value


def self_root(value, field):
    body = {key: item for key, item in value.items() if key != field}
    if value.get(field) != sha(canonical(body)):
        raise SystemExit("REVIEW_PACKET_SELF_ROOT_INVALID:" + field)
    return value[field]


def safe(name):
    path = PurePosixPath(name)
    if (not name or name != path.as_posix() or path.is_absolute()
            or any(part in {"", ".", ".."} for part in path.parts)):
        raise SystemExit("REVIEW_PACKET_UNSAFE_PATH:" + name)
    return name


def deterministic_zip(rows):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_STORED) as archive:
        for name, raw in sorted(rows.items()):
            info = zipfile.ZipInfo(safe(name), FIXED)
            info.create_system = 3
            info.compress_type = zipfile.ZIP_STORED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, raw)
    return stream.getvalue()


def read_inner_json(archive_raw, name):
    with zipfile.ZipFile(io.BytesIO(archive_raw), "r") as archive:
        return load_bytes_json(archive.read(name))


def verify_operator_material(kit_raw, evidence_raw):
    kit_manifest = read_inner_json(kit_raw, "KIT-MANIFEST.json")
    self_root(kit_manifest, "manifest_root")
    evidence_manifest = read_inner_json(evidence_raw, "EVIDENCE-MANIFEST.json")
    self_root(evidence_manifest, "manifest_root")
    result = read_inner_json(evidence_raw, "TIER1-RESULT.json")
    self_root(result, "court_root")
    if (result.get("status") != "PASS" or result.get("failed") != 0
            or result.get("operator_kit_root") != kit_manifest["manifest_root"]
            or result.get("subject_root") != kit_manifest["subject_root"]):
        raise SystemExit("R047_OPERATOR_EVIDENCE_BINDING_INVALID")
    return kit_manifest, result


def work_order(identity):
    return f"""# UCM r047 review-convergence independent review

## Exact subject and standing

Review the exact focused subject bound by `IDENTITY.json`. The user-run operator
court is evidence, not the independent conclusion. Standing is
`INFORMATION_ONLY`, authority effect `NONE`, real A5 `false`, and G0 `CLOSED`.
Do not install, publish, deploy, use network access, or modify another canonical
workspace.

## Identity preflight

Before review, compare the externally supplied packet SHA-256 with the received
file. Extract into an empty disposable directory and run `VERIFY.py` from that
directory. Stop on any mismatch. Expected subject root:
`{identity['subject_root']}`. Expected operator kit root:
`{identity['operator_kit_root']}`. Expected user court root:
`{identity['operator_court_root']}`.

## Required review

Evaluate the claimed repairs to R46-01 through R46-05 and conduct all Typed
Review lanes: happy path, semantic correctness, architecture conformance,
evidence custody, fail-closed hardening, recovery/uncertainty, portability and
determinism, performance/resources, human projection, integration/interop, and
packaging/release boundary.

At minimum, independently attack:

1. complete anchor-set swap and reseal;
2. denominator shrink and reseal;
3. evidence-root substitution;
4. local-anchor self-attestation;
5. mutation-sequence injection;
6. producer/result substitution;
7. fabricated or unresolved closure records;
8. timing/path variation entering a semantic root.

Do not infer that the user court covers this denominator merely because it ran
eight cases. Map each executed case to the declared obligation and report gaps.
Verify that closure evidence resolves to actual producer records, mutation
counts derive from the append-only journal, attack observations are not labels,
quiet passes form a post-mutation predecessor chain, and the dashboard cannot
anchor itself from campaign-local records.

The current campaign intentionally says `INTERNAL_ATTACK` and
`freeze_eligible: false`. Determine whether the operator evidence justifies a
successor status; do not rewrite the carried campaign records.

## Replay and return

The nested operator kit carries the exact focused source, tests, campaign
records, and court. Inspect the court before running anything. Preserve the
user evidence as carried rather than presenting it as reviewer-run.

Return `REPORT.md`, `FINDINGS.json`, `RECOMPUTE.json`, and a deterministic
`REVIEWER-EVIDENCE.zip`. State every executed and omitted lane, platform and
interpreter, whether attacks were run, and which evidence was merely carried.
A verdict grants no authority.
""".encode("utf-8")


def verifier_source():
    return r'''#!/usr/bin/env python3
import hashlib, json, pathlib, sys, zipfile

def canonical(v):
    return json.dumps(v, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")
def sha(b): return hashlib.sha256(b).hexdigest()
root = pathlib.Path(__file__).resolve().parent
manifest = json.loads((root / "CLOSED-MANIFEST.json").read_text(encoding="utf-8"))
body = {k:v for k,v in manifest.items() if k != "manifest_root"}
if manifest.get("manifest_root") != sha(canonical(body)):
    raise SystemExit("MANIFEST_ROOT_INVALID")
expected = {row["path"]: row for row in manifest["members"]}
observed = {p.relative_to(root).as_posix() for p in root.rglob("*")
            if p.is_file() and p.name not in {"CLOSED-MANIFEST.json", "VERIFY.py", "VERIFY.cmd"}}
if observed != set(expected): raise SystemExit("MEMBER_SET_MISMATCH")
for name,row in expected.items():
    raw = root.joinpath(*pathlib.PurePosixPath(name).parts).read_bytes()
    if len(raw) != row["bytes"] or sha(raw) != row["sha256"]:
        raise SystemExit("MEMBER_MISMATCH:" + name)
identity = json.loads((root / "IDENTITY.json").read_text(encoding="utf-8"))
ib = {k:v for k,v in identity.items() if k != "identity_root"}
if identity.get("identity_root") != sha(canonical(ib)):
    raise SystemExit("IDENTITY_ROOT_INVALID")
kit = (root / identity["operator_kit"]).read_bytes()
evidence = (root / identity["operator_evidence"]).read_bytes()
if sha(kit) != identity["operator_kit_sha256"]: raise SystemExit("KIT_HASH_MISMATCH")
if sha(evidence) != identity["operator_evidence_sha256"]: raise SystemExit("EVIDENCE_HASH_MISMATCH")
with zipfile.ZipFile(root / identity["operator_evidence"]) as z:
    result = json.loads(z.read("TIER1-RESULT.json"))
rb = {k:v for k,v in result.items() if k != "court_root"}
if (result.get("court_root") != sha(canonical(rb))
        or result.get("court_root") != identity["operator_court_root"]
        or result.get("operator_kit_root") != identity["operator_kit_root"]
        or result.get("subject_root") != identity["subject_root"]):
    raise SystemExit("EVIDENCE_BINDING_INVALID")
print(json.dumps({"status":"PASS", "member_count":len(expected),
    "manifest_root":manifest["manifest_root"], "identity_root":identity["identity_root"],
    "subject_root":identity["subject_root"], "operator_court_root":identity["operator_court_root"],
    "standing":"INFORMATION_ONLY", "authority_effect":"NONE"}, sort_keys=True))
'''.encode("utf-8")


def build(output):
    kit_path = HANDOFF / "UCM-r047-REVIEW-CONVERGENCE-OPERATOR-KIT.zip"
    evidence_path = next(HANDOFF.glob("UCM-r047-REVIEW-CONVERGENCE-TIER1-EVIDENCE-*.zip"), None)
    if not kit_path.is_file() or evidence_path is None:
        raise SystemExit("R047_OPERATOR_MATERIAL_MISSING")
    kit_raw = kit_path.read_bytes()
    evidence_raw = evidence_path.read_bytes()
    kit_manifest, result = verify_operator_material(kit_raw, evidence_raw)
    status = load_bytes_json((CAMPAIGN / "CAMPAIGN-FINAL-STATUS.json").read_bytes())
    if (status.get("subject_root") != result["subject_root"]
            or status.get("phase") != "INTERNAL_ATTACK"
            or status.get("freeze_eligible") is not False):
        raise SystemExit("R047_CAMPAIGN_STATUS_UNEXPECTED")

    rows = {
        "SUBJECT/" + kit_path.name: kit_raw,
        "OPERATOR-EVIDENCE/" + evidence_path.name: evidence_raw,
    }
    for path in sorted(CAMPAIGN.glob("*.json"), key=lambda p: p.as_posix()):
        rows["CAMPAIGN/" + path.name] = path.read_bytes()
    for path in sorted(PREDECESSOR.glob("*"), key=lambda p: p.as_posix()):
        if path.is_file():
            rows["PREDECESSOR-R46-RETURN/" + path.name] = path.read_bytes()

    identity_body = {
        "schema": "mosaic.ucm.r047-independent-review-identity.v0.1",
        "engineering_revision": "r047",
        "subject_root": result["subject_root"],
        "operator_kit": "SUBJECT/" + kit_path.name,
        "operator_kit_sha256": sha(kit_raw),
        "operator_kit_root": kit_manifest["manifest_root"],
        "operator_evidence": "OPERATOR-EVIDENCE/" + evidence_path.name,
        "operator_evidence_sha256": sha(evidence_raw),
        "operator_court_root": result["court_root"],
        "campaign_status_root": status["campaign_status_root"],
        "campaign_phase": status["phase"],
        "freeze_eligible": status["freeze_eligible"],
        **BOUNDARY,
    }
    identity = {**identity_body, "identity_root": sha(canonical(identity_body))}
    rows["IDENTITY.json"] = canonical(identity) + b"\n"
    rows["REVIEW-WORK-ORDER.md"] = work_order(identity)
    rows["START-HERE.md"] = (
        "# Start here\n\n"
        "1. Compare the packet SHA-256 with the externally supplied preflight.\n"
        "2. Extract into an empty disposable directory.\n"
        "3. Run `python -B VERIFY.py`.\n"
        "4. Read `REVIEW-WORK-ORDER.md` before review.\n"
        "5. Treat the operator PASS as user-run, builder-authored evidence.\n"
    ).encode("utf-8")

    member_rows = [{"path": name, "bytes": len(raw), "sha256": sha(raw)}
                   for name, raw in sorted(rows.items())]
    manifest_body = {
        "schema": "mosaic.ucm.r047-independent-review-closed-manifest.v0.1",
        "identity_root": identity["identity_root"],
        "members": member_rows,
        "member_count": len(member_rows),
        **BOUNDARY,
    }
    manifest = {**manifest_body, "manifest_root": sha(canonical(manifest_body))}
    rows["CLOSED-MANIFEST.json"] = canonical(manifest) + b"\n"
    rows["VERIFY.py"] = verifier_source()
    rows["VERIFY.cmd"] = b'@echo off\r\npython -B "%~dp0VERIFY.py"\r\npause\r\n'
    packet_raw = deterministic_zip(rows)
    packet_name = f"UCM-r047-INDEPENDENT-REVIEW-{result['subject_root'][:16]}.zip"

    output = Path(output).resolve()
    if output.exists() and any(output.iterdir()):
        raise SystemExit("R047_REVIEW_OUTPUT_NOT_EMPTY")
    handoff = output / "handoff"
    handoff.mkdir(parents=True, exist_ok=False)
    (handoff / packet_name).write_bytes(packet_raw)
    receipt_body = {
        "schema": "mosaic.ucm.r047-independent-review-packet-receipt.v0.1",
        "packet": packet_name,
        "packet_bytes": len(packet_raw),
        "packet_sha256": sha(packet_raw),
        "packet_manifest_root": manifest["manifest_root"],
        "identity_root": identity["identity_root"],
        "subject_root": result["subject_root"],
        "operator_kit_root": kit_manifest["manifest_root"],
        "operator_court_root": result["court_root"],
        **BOUNDARY,
    }
    receipt = {**receipt_body, "receipt_root": sha(canonical(receipt_body))}
    (handoff / "PACKET-RECEIPT.json").write_bytes(canonical(receipt) + b"\n")
    preflight = f"""SUBJECT IDENTITY PREFLIGHT

Expected packet SHA-256: {sha(packet_raw)}
Expected packet bytes: {len(packet_raw)}
Expected packet manifest root: {manifest['manifest_root']}
Expected identity root: {identity['identity_root']}
Expected subject root: {result['subject_root']}
Expected operator kit root: {kit_manifest['manifest_root']}
Expected operator court root: {result['court_root']}

Hash the packet as received and compare every full value before review.
If any value mismatches, stop with PREFLIGHT_REFUSED: subject identity mismatch.
Standing INFORMATION_ONLY; authority effect NONE; real A5 false; G0 closed.
"""
    (handoff / "SUBJECT-IDENTITY-PREFLIGHT.txt").write_text(
        preflight, encoding="utf-8", newline="\n")

    artifacts = []
    for path in sorted(handoff.iterdir(), key=lambda p: p.name):
        raw = path.read_bytes()
        artifacts.append({"source_path": path.resolve().as_posix(),
            "destination_path": path.name, "sha256": sha(raw),
            "required_by": "r047 independent review intake"})
    boundary_body = {
        "schema": "codex.exact-artifact-boundary.v1",
        "boundary_id": "ucm-r047-independent-review",
        "artifacts": artifacts,
        "runner_required_paths": sorted(row["destination_path"] for row in artifacts),
        "allow_extra_artifacts": False,
        "policy": {"maximum_transfers": 1, "maximum_invocations": 1,
            "maximum_retries": 0, "preserve_prior_custody": True,
            "terminal_capture": ["stdout", "stderr", "exit_code",
                                 "terminal_receipt", "review_return"]},
    }
    boundary = {**boundary_body, "boundary_root": sha(canonical(boundary_body))}
    (output / "EXACT-ARTIFACT-BOUNDARY.json").write_bytes(canonical(boundary) + b"\n")
    return {"status": "PASS", "directory": str(handoff), "packet": packet_name,
        "packet_bytes": len(packet_raw), "packet_sha256": sha(packet_raw),
        "packet_manifest_root": manifest["manifest_root"],
        "identity_root": identity["identity_root"],
        "subject_root": result["subject_root"],
        "operator_court_root": result["court_root"],
        "boundary_root": boundary["boundary_root"], **BOUNDARY}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path,
        default=ROOT / "dist/UCM-r047-INDEPENDENT-REVIEW-READY")
    args = parser.parse_args()
    print(json.dumps(build(args.output), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
