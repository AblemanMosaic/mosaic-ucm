#!/usr/bin/env python3
"""Build or check the deterministic r038 MARA predecessor-turn handoff."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
MARA_OPENING = (ROOT.parent / ".pippi-hubs/mara-reaper-program-20261110/turns/"
                "mara-reaper-program/opening-91398e93c0f0efe1a618260ee174ad7b"
                "bf221c20433008b482cc2f5c50610757.json")
DEFAULT_OUT = ROOT / "dist/UCM-r038-PIPPI-TURN-REPLAY-MARA-HANDOFF.zip"
SCHEMA = "mosaic.ucm.pippi-turn-replay-mara-handoff.v0.1"
ROLE = "UCM_PIPPI_TURN_REPLAY_MARA_HANDOFF"
BOUNDARY = {"standing": "INFORMATION_ONLY", "authority_effect": "NONE",
            "real_a5": False, "g0": "CLOSED"}
MARA = {
    "source_root": "9a47f325ffdc7b49ecbe349e729d69d265e50eec8b3ea6e7fe738c4ddd9652a7",
    "terminal_root": "228aa6933d41868d63cf3c9f431b98ae2d37ec279371285ea9c5c155ad54b332",
    "pippi_doctor_root": "824084780791db61dae14ddec3ea7dd81646f15b25eba800d96946ea3885717b",
    "qualification_root": "e53b1fbab9d96a81523098521e54dd28ce0db166b2698fbf661412ddb6425481",
    "acceptance_case_root": "248ee9e315aa0c9b1a48f127d0ef05b023e7e8610f4ed69cc6fde648fefefde2",
}
FILES = (
    "VERIFY.py", "README.md", "AGENT-ACCESS.md", "docs/PIPPI-TURN-MIGRATION.md",
    "docs/QUALIFICATION-ORCHESTRATION.md", "docs/CAPABILITY-SURFACES.md",
    "skill/ucm-pippi-mediated-agent/SKILL.md",
    "skill/ucm-pippi-mediated-agent/references/process-governance.md",
    "skill/ucm-pippi-mediated-agent/references/records-and-surfaces.md",
    "spec/PIPPI-ADAPTIVE-COLD-BOOT-CONTRACT.json",
    "spec/PIPPI-CAPABILITY-SURFACE-REGISTRY.json", "spec/PIPPI-MEDIATION-LIBRARY.json",
    "spec/product-profiles/PROFILE-REGISTRY.json", "spec/ucm-system-registry.json",
    "src/ucm/pippi_adaptive.py", "src/ucm/pippi_global.py",
    "src/ucm/pippi_turn_record.py",
    "src/ucm/pippi_turn_workflow.py", "src/ucm/capabilities.py",
    "src/ucm/pippi_cli.py", "src/ucm/profiles.py", "src/ucm/system.py",
    "tests/test_pippi_turn_replay.py", "tools/build_pippi_turn_replay_r038_program.py",
    "tools/qualify_pippi_turn_replay_r038.py",
)

sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "src"))
from uclop.canonical import canonical_bytes  # noqa: E402
from ucm.artifacts import deterministic_zip, verify_deterministic_zip  # noqa: E402
from ucm.pippi_adaptive import (_r036_mediation_library, build_migrated_turn_report,
    mediation_library, replay_turn_opening)  # noqa: E402
from ucm.pippi_turn_workflow import build_turn_submission  # noqa: E402


def records():
    opening = json.loads(MARA_OPENING.read_text(encoding="utf-8"))
    predecessor = _r036_mediation_library()
    successor = mediation_library()
    replay = replay_turn_opening(opening=opening,
        predecessor_mediation_library=predecessor,
        expected_predecessor_library_root=predecessor["mediation_library_root"],
        expected_successor_library_root=successor["mediation_library_root"])
    evidence_roots = sorted({replay["turn_opening_replay_root"], MARA["terminal_root"],
                             MARA["pippi_doctor_root"], MARA["qualification_root"]})
    report_request = {"opening": opening, "turn_opening_replay": replay,
        "summary": ("Adopted UCM r037 qualification orchestration across MARA's six "
                    "surfaces; 1415 checks passed and AC17 remains held."),
        "changed_paths": [], "artifact_roots": [MARA["source_root"]],
        "evidence_roots": evidence_roots,
        "unresolved_items": [{"item_id": "AC17", "fact_class": "UNRESOLVED",
            "statement": "Live REAPER qualification remains held; no live contact occurred."}],
        "next_action": "Reconcile this turn, then open a fresh current-library turn.",
        "claim_class": "CONFORMANCE"}
    report = build_migrated_turn_report(**report_request)
    details = {
        "claims": [
            {"claim_id": "adoption", "activity_kind": "CHANGE",
             "statement": "Mapped all six MARA qualification surfaces to the neutral UCM lane.",
             "declared_basis": "AGENT_REPORTED", "evidence_ids": ["mara-suite"]},
            {"claim_id": "checks", "activity_kind": "CHECK",
             "statement": "The MARA session reported 1415 of 1415 checks passing.",
             "declared_basis": "EXTERNALLY_ATTESTED", "evidence_ids": ["mara-suite"]},
            {"claim_id": "doctor", "activity_kind": "CHECK",
             "statement": "The MARA session reported a passing Pippi doctor root.",
             "declared_basis": "EXTERNALLY_ATTESTED", "evidence_ids": ["pippi-doctor"]}],
        "evidence": [
            {"evidence_id": "mara-suite", "subject_root": MARA["terminal_root"],
             "source_root": MARA["source_root"], "producer_id": "MARA_SESSION",
             "receipt_root": MARA["terminal_root"], "declared_basis": "EXTERNALLY_ATTESTED",
             "description": "Session-reported terminal check root."},
            {"evidence_id": "pippi-doctor", "subject_root": MARA["pippi_doctor_root"],
             "source_root": MARA["source_root"], "producer_id": "MARA_SESSION",
             "receipt_root": MARA["pippi_doctor_root"], "declared_basis": "EXTERNALLY_ATTESTED",
             "description": "Session-reported Pippi doctor result."}],
        "coverage": [
            {"channel": "VISIBLE_OUTPUT", "status": "PARTIAL", "evidence_ids": [],
             "limitations": ["Closing summary only."]},
            {"channel": "JOURNAL_WRITE", "status": "PARTIAL", "evidence_ids": [],
             "limitations": ["The migrated bundle will be appended by the MARA session."]}],
        "objectives": [{"objective_id": "qualification-adoption",
            "statement": "Adopt the neutral UCM qualification lane without live REAPER effects.",
            "acceptance_case_roots": opening["acceptance_case_roots"]}],
        "acceptance_dispositions": [{"acceptance_case_root": case,
            "disposition": "REPORTED_MET", "claim_ids": ["adoption", "checks", "doctor"],
            "evidence_ids": ["mara-suite", "pippi-doctor"]}
            for case in opening["acceptance_case_roots"]],
        "native_turn_roots": []}
    submission = {**report_request, "turn_details": details}
    bundle = build_turn_submission(submission)
    return opening, predecessor, successor, replay, report, submission, bundle


def start_here(replay, bundle):
    return f"""# MARA P/PPI predecessor-turn closure

This r038 handoff validates MARA's exact r036 opening against the frozen
predecessor mediation library, then supplies the additive r037 context without
rewriting history. Replay root: `{replay['turn_opening_replay_root']}`.

1. Verify this archive externally with `VERIFY.py` using schema `{SCHEMA}` and
   role `{ROLE}`.
2. Load `$ucm-pippi-mediated-agent` and `$ucm-workflow-crystallization`.
3. If workflow drift is suspected, say exactly: `Pippi: machinery check.`
4. Inspect `MARA-MIGRATED-TURN-SUBMISSION.json`. Its facts are agent-reported
   or externally attested; they are not independent review.
5. Submit it through `pippi turn-report`. Expected bundle root:
   `{bundle['turn_bundle_root']}`.
6. Reconcile the original turn without redispatch, then open a new turn under
   the current mediation-library root.

Do not contact REAPER, clear AC17, replay the journal, or infer authority.
Standing is INFORMATION_ONLY; authority effect NONE; real A5 false; G0 closed.
""".encode("utf-8")


def build():
    opening, predecessor, successor, replay, report, submission, bundle = records()
    payloads = {name: (ROOT / name).read_bytes() for name in FILES}
    for path in sorted((ROOT / "program/pippi-turn-replay-r038").glob("*.json")):
        payloads[f"program/{path.name}"] = path.read_bytes()
    payloads["qualification/POSITIVE-QUALIFICATION.json"] = (
        ROOT / "dist/UCM-r038-PIPPI-TURN-REPLAY-POSITIVE.json").read_bytes()
    generated = {"MARA-HISTORICAL-OPENING.json": opening,
        "PREDECESSOR-MEDIATION-LIBRARY.json": predecessor,
        "CURRENT-MEDIATION-LIBRARY.json": successor,
        "MARA-TURN-OPENING-REPLAY.json": replay,
        "MARA-MIGRATED-TURN-REPORT.json": report,
        "MARA-MIGRATED-TURN-SUBMISSION.json": submission,
        "MARA-EXPECTED-TURN-BUNDLE.json": bundle}
    payloads.update({name: canonical_bytes(value) + b"\n" for name, value in generated.items()})
    payloads["START-HERE.md"] = start_here(replay, bundle)
    return deterministic_zip(payloads, schema=SCHEMA, artifact_role=ROLE)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    first, second = build(), build()
    if first != second:
        raise SystemExit("R038_MARA_HANDOFF_NONDETERMINISTIC")
    manifest = verify_deterministic_zip(first, expected_schema=SCHEMA, expected_role=ROLE)
    if args.write:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_bytes(first)
    elif not args.out.is_file() or args.out.read_bytes() != first:
        raise SystemExit("R038_MARA_HANDOFF_BYTES_DRIFT")
    _, _, _, replay, _, _, bundle = records()
    print(json.dumps({"status": "PASS", "mode": "WRITE" if args.write else "CHECK",
        "archive": str(args.out), "archive_sha256": hashlib.sha256(first).hexdigest(),
        "manifest_root": manifest["manifest_root"], "member_count": len(manifest["files"]),
        "turn_opening_replay_root": replay["turn_opening_replay_root"],
        "expected_turn_bundle_root": bundle["turn_bundle_root"],
        "adversarial_cases_executed": 0, **BOUNDARY}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
