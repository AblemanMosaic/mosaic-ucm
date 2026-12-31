#!/usr/bin/env python3
"""Build the compact, exact r049 independent-review packet."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import zipfile


ROOT = Path(__file__).resolve().parents[1]
CAMPAIGN = ROOT / "campaign/review-convergence-r049"
DEFAULT_HANDOFF = ROOT / "dist/UCM-r049-REVIEW-CONVERGENCE-OPERATOR-REVIEW-READY/handoff"
PREDECESSOR = ROOT / "review/r048-independent-return"
BOUNDARY = {"standing": "INFORMATION_ONLY", "authority_effect": "NONE",
            "real_a5": False, "g0": "CLOSED"}
FIXED = (1980, 1, 1, 0, 0, 0)


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def sha(raw): return hashlib.sha256(raw).hexdigest()
def load(path): return json.loads(Path(path).read_text(encoding="utf-8"))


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
            info = zipfile.ZipInfo(safe(name), FIXED); info.create_system = 3
            info.compress_type = zipfile.ZIP_STORED; info.external_attr = 0o100644 << 16
            archive.writestr(info, raw)
    return stream.getvalue()


def verifier_source():
    return r'''#!/usr/bin/env python3
import hashlib, json, pathlib, zipfile
def canonical(v):
    return json.dumps(v, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")
def sha(b): return hashlib.sha256(b).hexdigest()
root = pathlib.Path(__file__).resolve().parent
manifest = json.loads((root / "CLOSED-MANIFEST.json").read_text(encoding="utf-8"))
body = {k:v for k,v in manifest.items() if k != "manifest_root"}
if manifest.get("manifest_root") != sha(canonical(body)): raise SystemExit("MANIFEST_ROOT_INVALID")
expected = {row["path"]:row for row in manifest["members"]}
observed = {p.relative_to(root).as_posix() for p in root.rglob("*")
            if p.is_file() and p.name != "CLOSED-MANIFEST.json"}
if observed != set(expected): raise SystemExit("MEMBER_SET_MISMATCH")
for name,row in expected.items():
    raw = root.joinpath(*pathlib.PurePosixPath(name).parts).read_bytes()
    if len(raw) != row["bytes"] or sha(raw) != row["sha256"]: raise SystemExit("MEMBER_MISMATCH:"+name)
identity = json.loads((root / "IDENTITY.json").read_text(encoding="utf-8"))
ib = {k:v for k,v in identity.items() if k != "identity_root"}
if identity.get("identity_root") != sha(canonical(ib)): raise SystemExit("IDENTITY_ROOT_INVALID")
kit = (root / identity["operator_kit"]).read_bytes()
if sha(kit) != identity["operator_kit_sha256"]: raise SystemExit("KIT_HASH_MISMATCH")
with zipfile.ZipFile(root / identity["operator_kit"]) as z:
    km = json.loads(z.read("KIT-MANIFEST.json")); kb={k:v for k,v in km.items() if k!="manifest_root"}
if (km.get("manifest_root") != sha(canonical(kb))
        or km.get("manifest_root") != identity["operator_kit_root"]
        or km.get("subject_root") != identity["subject_root"]
        or km.get("freeze_root") != identity["freeze_root"]): raise SystemExit("KIT_BINDING_INVALID")
print(json.dumps({"status":"PASS","member_count":len(expected),
    "manifest_root":manifest["manifest_root"],"identity_root":identity["identity_root"],
    "subject_root":identity["subject_root"],"freeze_root":identity["freeze_root"],
    "operator_evidence":"NOT_PERFORMED","standing":"INFORMATION_ONLY",
    "authority_effect":"NONE"},sort_keys=True))
'''.encode("utf-8")


def work_order(identity):
    return f"""# UCM r049 institutional-convergence independent review

## Exact subject

Review the exact r049 subject bound by `IDENTITY.json`. Preflight the packet
against the separately supplied full SHA-256 values, extract into an empty
directory, and run `python -B VERIFY.py`. Stop on any mismatch.

Expected subject root: `{identity['subject_root']}`  
Expected freeze root: `{identity['freeze_root']}`  
Expected packaging-admission root: `{identity['packaging_admission_root']}`

## Required review

This is the institutional correction to the serial-review loop. Verify, rather
than infer, all of the following:

1. every quiet-pass tool claim resolves to carried producer-inventory,
   command, environment, and semantic-output support records;
2. the full eight-obligation attack denominator executes direct product
   mutations and records exact expected and observed codes;
3. the r049 candidate contains the complete source/test/tool dependency closure
   needed by the operator kit and clean-room campaign replay;
4. Program Graph is closed, Typed Review covers all eleven lanes, and both
   quiet passes follow the final mutation on the same candidate root;
5. the freeze and packaging admission bind the same candidate and grant no
   publication, deployment, installation, or effect authority;
6. the operator court records rooted typed case results rather than only test
   names or process exit codes;
7. the outer verifier is itself included in the closed packet manifest; and
8. semantic records contain no local user-profile paths or timing fields.

Run independent attacks if authorized by your review standing. The nested
double-click operator kit is unexecuted builder material; do not describe it as
user-run evidence. Return `REPORT.md`, `FINDINGS.json`, `RECOMPUTE.json`, and a
deterministic `REVIEWER-EVIDENCE.zip`, naming every omitted lane. A verdict and
the packaging admission are information-only and grant no authority.
""".encode("utf-8")


def build(output, operator_handoff=DEFAULT_HANDOFF):
    operator_handoff = Path(operator_handoff).resolve()
    kit_path = operator_handoff / "UCM-r049-REVIEW-CONVERGENCE-OPERATOR-KIT.zip"
    if not kit_path.is_file():
        raise SystemExit("R049_OPERATOR_KIT_MISSING")
    kit_raw = kit_path.read_bytes()
    campaign_status = load(CAMPAIGN / "CAMPAIGN-FINAL-STATUS.json")
    candidate = load(CAMPAIGN / "CANDIDATE-MANIFEST.json")
    freeze = load(CAMPAIGN / "REVIEW-CONVERGENCE-FREEZE.json")
    admission = load(CAMPAIGN / "REVIEW-PACKAGING-ADMISSION.json")
    if (not campaign_status["freeze_eligible"]
            or campaign_status["packaging_admission_root"] != admission["admission_root"]
            or admission["freeze_root"] != freeze["freeze_root"]):
        raise SystemExit("R049_REVIEW_PACKAGING_NOT_ADMITTED")
    with zipfile.ZipFile(io.BytesIO(kit_raw)) as archive:
        kit_manifest = json.loads(archive.read("KIT-MANIFEST.json"))
    rows = {"SUBJECT/" + kit_path.name: kit_raw}
    for path in sorted(CAMPAIGN.glob("*.json"), key=lambda p: p.as_posix()):
        rows["CAMPAIGN/" + path.name] = path.read_bytes()
    for path in sorted(PREDECESSOR.glob("*"), key=lambda p: p.as_posix()):
        if path.is_file(): rows["PREDECESSOR-R48-RETURN/" + path.name] = path.read_bytes()
    identity_body = {
        "schema": "mosaic.ucm.r049-independent-review-identity.v0.1",
        "engineering_revision": "r049", "subject_root": candidate["candidate_root"],
        "freeze_root": freeze["freeze_root"],
        "packaging_admission_root": admission["admission_root"],
        "operator_kit": "SUBJECT/" + kit_path.name,
        "operator_kit_sha256": sha(kit_raw),
        "operator_kit_root": kit_manifest["manifest_root"],
        "operator_evidence_status": "NOT_PERFORMED",
        "campaign_status_root": campaign_status["campaign_status_root"], **BOUNDARY}
    identity = {**identity_body, "identity_root": sha(canonical(identity_body))}
    rows["IDENTITY.json"] = canonical(identity) + b"\n"
    rows["REVIEW-WORK-ORDER.md"] = work_order(identity)
    rows["START-HERE.md"] = (
        "# Start here\n\n1. Compare every external preflight value.\n"
        "2. Extract into an empty directory.\n3. Run `python -B VERIFY.py`.\n"
        "4. Read `REVIEW-WORK-ORDER.md`.\n5. Operator evidence is not yet performed.\n"
    ).encode("utf-8")
    rows["VERIFY.py"] = verifier_source()
    rows["VERIFY.cmd"] = b'@echo off\r\npython -B "%~dp0VERIFY.py"\r\npause\r\n'
    members = [{"path": name, "bytes": len(raw), "sha256": sha(raw)}
               for name, raw in sorted(rows.items())]
    manifest_body = {
        "schema": "mosaic.ucm.r049-independent-review-closed-manifest.v0.1",
        "identity_root": identity["identity_root"], "members": members,
        "member_count": len(members), **BOUNDARY}
    manifest = {**manifest_body, "manifest_root": sha(canonical(manifest_body))}
    rows["CLOSED-MANIFEST.json"] = canonical(manifest) + b"\n"
    packet = deterministic_zip(rows)
    packet_name = f"UCM-r049-INDEPENDENT-REVIEW-{candidate['candidate_root'][:16]}.zip"
    output = Path(output).resolve()
    if output.exists() and any(output.iterdir()): raise SystemExit("R049_REVIEW_OUTPUT_NOT_EMPTY")
    handoff = output / "handoff"; handoff.mkdir(parents=True, exist_ok=False)
    (handoff / packet_name).write_bytes(packet)
    receipt_body = {"schema": "mosaic.ucm.r049-review-packet-receipt.v0.1",
        "packet": packet_name, "packet_bytes": len(packet), "packet_sha256": sha(packet),
        "packet_manifest_root": manifest["manifest_root"],
        "identity_root": identity["identity_root"],
        "subject_root": candidate["candidate_root"], "freeze_root": freeze["freeze_root"],
        "packaging_admission_root": admission["admission_root"], **BOUNDARY}
    receipt = {**receipt_body, "receipt_root": sha(canonical(receipt_body))}
    (handoff / "PACKET-RECEIPT.json").write_bytes(canonical(receipt) + b"\n")
    preflight = f"""SUBJECT IDENTITY PREFLIGHT

Expected packet SHA-256: {sha(packet)}
Expected packet bytes: {len(packet)}
Expected packet manifest root: {manifest['manifest_root']}
Expected identity root: {identity['identity_root']}
Expected subject root: {candidate['candidate_root']}
Expected freeze root: {freeze['freeze_root']}
Expected packaging-admission root: {admission['admission_root']}
Expected operator kit root: {kit_manifest['manifest_root']}

Compare every full value before review. Stop on any mismatch.
Standing INFORMATION_ONLY; authority effect NONE; real A5 false; G0 closed.
"""
    (handoff / "SUBJECT-IDENTITY-PREFLIGHT.txt").write_text(preflight, encoding="utf-8", newline="\n")
    artifacts = []
    for path in sorted(handoff.iterdir(), key=lambda p: p.name):
        raw = path.read_bytes()
        artifacts.append({"source_path": path.resolve().as_posix(),
                          "destination_path": path.name, "sha256": sha(raw),
                          "required_by": "r049 independent review intake"})
    boundary_body = {"schema": "codex.exact-artifact-boundary.v1",
        "boundary_id": "ucm-r049-independent-review", "artifacts": artifacts,
        "runner_required_paths": sorted(row["destination_path"] for row in artifacts),
        "allow_extra_artifacts": False,
        "policy": {"maximum_transfers": 1, "maximum_invocations": 1,
                   "maximum_retries": 0, "preserve_prior_custody": True,
                   "terminal_capture": ["stdout", "stderr", "exit_code", "review_return"]}}
    boundary = {**boundary_body, "boundary_root": sha(canonical(boundary_body))}
    (output / "EXACT-ARTIFACT-BOUNDARY.json").write_bytes(canonical(boundary) + b"\n")
    return {"status": "PASS", "directory": str(handoff), "packet": packet_name,
            "packet_bytes": len(packet), "packet_sha256": sha(packet),
            "packet_manifest_root": manifest["manifest_root"],
            "identity_root": identity["identity_root"],
            "subject_root": candidate["candidate_root"],
            "freeze_root": freeze["freeze_root"],
            "boundary_root": boundary["boundary_root"], **BOUNDARY}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path,
        default=ROOT / "dist/UCM-r049-INDEPENDENT-REVIEW-READY")
    parser.add_argument("--operator-handoff", type=Path, default=DEFAULT_HANDOFF,
        help="Exact operator handoff whose sealed kit becomes the review subject.")
    args = parser.parse_args()
    print(json.dumps(build(args.output, args.operator_handoff), sort_keys=True))
    return 0


if __name__ == "__main__": raise SystemExit(main())

