#!/usr/bin/env python3
"""Build or check the deterministic r038 release-candidate handoff."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "dist/UCM-v0.1-r038-RELEASE-CANDIDATE-HANDOFF.zip"
SCHEMA = "mosaic.ucm.r038-release-candidate-handoff.v0.1"
ROLE = "UCM_R038_RELEASE_CANDIDATE_HANDOFF"
BOUNDARY = {"standing": "INFORMATION_ONLY", "authority_effect": "NONE",
            "real_a5": False, "g0": "CLOSED"}
FILES = (
    "VERIFY.py", "README.md", "AGENT-ACCESS.md", "docs/R038-RELEASE-CANDIDATE.md",
    "docs/PIPPI-WINDOWS-STAGING-RESILIENCE.md",
    "skill/pippi-windows-staging-resilience/SKILL.md",
    "skill/pippi-windows-staging-resilience/references/failure-signatures.md",
    "skill/pippi-windows-staging-resilience/scripts/probe_windows_staging.py",
    "skill/ucm-pippi-mediated-agent/SKILL.md",
    "skill/ucm-pippi-mediated-agent/references/portability-determinism.md",
    "spec/PIPPI-WINDOWS-STAGING-RESILIENCE-ADAPTER.json",
    "spec/PIPPI-PACK-REGISTRY.json", "src/ucm/pippi_packs.py",
    "tools/build_pippi_windows_staging_adapter.py",
    "tools/run_public_release_qualification.py",
    "tools/run_r038_wsl_portability_leg.sh",
    "tools/build_release_candidate_r038_program.py",
    "tools/qualify_release_candidate_r038.py",
    "release/PREDECESSOR-r036-RELEASE-IDENTITY.json",
    "release/PREDECESSOR-r036-QUALIFICATION.json",
    "tests/test_pippi_windows_staging_resilience.py",
    "docs/EVIDENCE-SCOPE-AND-REQUALIFICATION.md",
    "docs/QUALIFICATION-ORCHESTRATION.md", "docs/GLOSSARY.md",
    "skill/ucm-pippi-mediated-agent/references/process-governance.md",
    "src/ucm/requalification_scope.py", "src/ucm/capabilities.py",
    "src/ucm/cli.py", "src/ucm/pippi_adaptive.py",
    "src/ucm/pippi_constitution.py", "src/ucm/profiles.py", "src/ucm/system.py",
    "tests/test_requalification_scope.py", "tests/test_pippi_adaptive.py",
    "tests/test_pippi_turn_replay.py", "tests/test_public_surface.py",
    "tools/build_requalification_scope_r038_demo.py",
    "examples/requalification-scope/DEMONSTRATION.json",
    "examples/requalification-scope/MMC-BEFORE-PROFILE.json",
    "examples/requalification-scope/MMC-AFTER-PROFILE.json",
    "examples/requalification-scope/MMC-CLAIM-MAP.json",
    "examples/requalification-scope/MMC-IMPACT.json",
    "examples/requalification-scope/UCM-BEFORE-PROFILE.json",
    "examples/requalification-scope/UCM-AFTER-PROFILE.json",
    "examples/requalification-scope/UCM-CLAIM-MAP.json",
    "examples/requalification-scope/UCM-IMPACT.json",
    "spec/PIPPI-ADAPTIVE-COLD-BOOT-CONTRACT.json",
    "spec/PIPPI-CAPABILITY-SURFACE-REGISTRY.json",
    "spec/PIPPI-CONSTITUTIONAL-STANDARDS-ATLAS.json",
    "spec/PIPPI-MEDIATION-LIBRARY.json", "spec/PIPPI-PIPELINE-MODEL.json",
    "spec/product-profiles/PROFILE-REGISTRY.json", "spec/ucm-system-registry.json",
    "release/SOURCE-MANIFEST.json", "release/RELEASE-IDENTITY.json",
    "evidence/r038-requalification/PORTABILITY-SOURCE-MANIFEST.json",
    "evidence/r038-requalification/WINDOWS-NATIVE-WITNESS.json",
    "evidence/r038-requalification/WSL-NATIVE-WITNESS.json",
    "evidence/r038-requalification/PORTABILITY-GATE.json",
)

sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "src"))
from ucm.artifacts import deterministic_zip, verify_deterministic_zip  # noqa: E402


def start_here(program: dict, qualification: dict) -> bytes:
    return f"""# UCM v0.1 r038 release-candidate handoff

This exact handoff integrates P/PPI Windows staging resilience and evidence-scope
requalification into the r038 candidate without creating a default authority,
execution surface, application-local cache, or partial release qualification.

1. Hash this archive externally.
2. Verify it with `VERIFY.py` using schema `{SCHEMA}` and role `{ROLE}`.
3. Read `docs/R038-RELEASE-CANDIDATE.md`, the evidence-scope guide, and load the
   two packaged skills.
4. Recompute the adapter, two-consumer demonstration, and program with their
   `--check` modes.
5. Treat the positive qualification as builder evidence only.

Program root: `{program['program_root']}`
Positive qualification root: `{qualification['qualification_root']}`
Source manifest root: `{qualification['source_manifest_root']}`
Portability gate root: `{qualification['portability_gate_root']}`

No adversarial cases were executed. No publication, installation, effect,
capability grant, authority, or enforced-host coverage is established.
Standing is INFORMATION_ONLY; authority effect NONE; real A5 false; G0 closed.
""".encode("utf-8")


def build() -> bytes:
    payloads = {name: (ROOT / name).read_bytes() for name in FILES}
    for path in sorted((ROOT / "program/release-candidate-r038").glob("*.json")):
        payloads[f"program/{path.name}"] = path.read_bytes()
    qualification_path = ROOT / "dist/UCM-r038-RELEASE-CANDIDATE-POSITIVE.json"
    payloads["qualification/POSITIVE-QUALIFICATION.json"] = qualification_path.read_bytes()
    program = json.loads((ROOT / "program/release-candidate-r038/PROGRAM.json")
                         .read_text(encoding="utf-8"))
    qualification = json.loads(qualification_path.read_text(encoding="utf-8"))
    payloads["START-HERE.md"] = start_here(program, qualification)
    return deterministic_zip(payloads, schema=SCHEMA, artifact_role=ROLE)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    first, second = build(), build()
    if first != second:
        raise SystemExit("R038_RC_HANDOFF_NONDETERMINISTIC")
    manifest = verify_deterministic_zip(first, expected_schema=SCHEMA, expected_role=ROLE)
    if args.write:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_bytes(first)
    elif not args.out.is_file() or args.out.read_bytes() != first:
        raise SystemExit("R038_RC_HANDOFF_BYTES_DRIFT")
    print(json.dumps({"status": "PASS", "mode": "WRITE" if args.write else "CHECK",
                      "archive": str(args.out),
                      "archive_sha256": hashlib.sha256(first).hexdigest(),
                      "manifest_root": manifest["manifest_root"],
                      "member_count": len(manifest["files"]),
                      "adversarial_cases_executed": 0, **BOUNDARY}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
