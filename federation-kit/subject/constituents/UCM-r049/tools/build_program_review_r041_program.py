#!/usr/bin/env python3
"""Build or check the P/PPI r041 Program Graph and Typed Review program."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "program" / "program-review-r041"
BOUNDARY = {"standing": "INFORMATION_ONLY", "authority_effect": "NONE", "real_a5": False, "g0": "CLOSED"}
FILES = (
    "README.md", "docs/PIPPI-PROGRAM-GRAPH.md", "docs/PIPPI-TYPED-REVIEW-PROGRAM.md",
    "src/uclop/canonical.py", "src/ucm/program_graph.py", "src/ucm/typed_review.py",
    "src/ucm/pippi_tool_context.py", "src/ucm/system.py", "src/ucm/capabilities.py",
    "src/ucm/profiles.py", "src/ucm/pippi_cli.py", "src/ucm/pippi_adaptive.py",
    "src/ucm/pippi_constitution.py", "src/ucm/pippi_work_units.py",
    "tests/test_program_graph.py", "tests/test_typed_review.py",
    "tools/build_program_review_r041_demo.py", "tools/build_program_review_r041_program.py",
    "tools/qualify_program_review_r041.py", "tools/run_program_review_r041_tier1.py",
    "tools/build_program_review_r041_operator_kit.py",
    "spec/PIPPI-PROGRAM-GRAPH-CONTRACT.json", "spec/PIPPI-TYPED-REVIEW-PROGRAM-CONTRACT.json",
    "examples/program-review-r041/PROGRAM-GRAPH.json",
    "examples/program-review-r041/PROGRAM-GRAPH-PROJECTION.json",
    "examples/program-review-r041/R039-TYPED-REVIEW-PLAN.json",
    "examples/program-review-r041/R039-TYPED-REVIEW-EVALUATION.json",
    "examples/program-review-r041/R040-TYPED-REVIEW-PLAN.json",
    "examples/program-review-r041/R040-TYPED-REVIEW-EVALUATION.json",
    "examples/program-review-r041/DEMONSTRATION.json",
    "review/r039-r040-typed-demo/R039-FINDINGS.json", "review/r039-r040-typed-demo/R039-REPORT.md",
    "review/r039-r040-typed-demo/R040-FINDINGS.json", "review/r039-r040-typed-demo/R040-REPORT.md",
    "skill/ucm-pippi-mediated-agent/SKILL.md",
    "skill/ucm-pippi-mediated-agent/references/records-and-surfaces.md",
    "skill/ucm-pippi-mediated-agent/references/program-graph-and-typed-review.md",
    "spec/ucm-system-registry.json", "spec/product-profiles/PROFILE-REGISTRY.json",
    "spec/PIPPI-MEDIATION-LIBRARY.json", "spec/PIPPI-CONSTITUTIONAL-STANDARDS-ATLAS.json",
)
CASES = (
    ("tests/test_program_graph.py::test_program_graph_projects_ready_work_and_never_authorizes",
     "Program Graph projection", "Eligible work is derived without authority or evidence laundering."),
    ("tests/test_program_graph.py::test_program_graph_refuses_unproven_acceptance_closure",
     "Acceptance closure proof", "A closed acceptance case requires its own predicate, check, and evidence."),
    ("tests/test_program_graph.py::test_program_graph_refuses_prerequisite_cycle",
     "Acyclic readiness", "Prerequisite and refinement cycles refuse before projection."),
    ("tests/test_program_graph.py::test_program_graph_refuses_resealed_denominator_without_expected_root",
     "Pinned graph denominator", "A resealed smaller graph cannot replace the independently expected graph root."),
    ("tests/test_program_graph.py::test_program_graph_public_abi_and_contract",
     "Program Graph ABI", "The generated capability registry invokes the exact graph builder."),
    ("tests/test_program_graph.py::test_tool_response_context_refuses_resealed_narrowing_against_expected_root",
     "Pinned tool-response context", "A resealed narrower context cannot replace an independently expected response-context root."),
    ("tests/test_program_graph.py::test_operator_preflight_cli_does_not_require_evidence_output_directory",
     "Launcher preflight contract", "The zero-output custody preflight accepts the launcher's exact argument shape without an evidence directory."),
    ("tests/test_program_graph.py::test_operator_source_denominator_has_complete_local_import_closure",
     "Operator import closure", "The exact packaged source denominator imports every court product module from a disposable reconstruction."),
    ("tests/test_program_graph.py::test_operator_control_rehearsal_cli_does_not_require_evidence_output_directory",
     "Control-path rehearsal", "The non-adversarial control-only court path is independently runnable against the exact extracted kit."),
    ("tests/test_typed_review.py::test_typed_review_saturates_only_after_declared_quiet_window",
     "Bounded saturation", "Saturation requires the complete denominator, quiet window, and no open findings."),
    ("tests/test_typed_review.py::test_typed_review_refuses_proxy_predicate",
     "Criterion-specific evidence", "A proxy predicate cannot support a distinct obligation."),
    ("tests/test_typed_review.py::test_open_finding_prevents_saturation",
     "Open finding preservation", "Any open finding keeps the declared review in CONTINUE."),
    ("tests/test_typed_review.py::test_missing_obligation_is_unknown_and_cannot_saturate",
     "Unknown coverage preservation", "An uncovered obligation remains UNKNOWN and cannot saturate."),
    ("tests/test_typed_review.py::test_typed_review_refuses_resealed_plan_denominator_without_expected_root",
     "Pinned review denominator", "A resealed smaller review plan cannot replace the independently expected plan root."),
    ("tools/build_program_review_r041_demo.py --check",
     "Exact r039-r040 retrospective", "The exact carried reviews regenerate both review evaluations and the Program Graph."),
    ("court:TOOL-RESPONSE-CONTEXT-PRESERVED",
     "Tool-response context injection", "Agent-facing projections bind rules, reasons, variables, source roots, and nonclaims."),
    ("court:CONTROL-CLI-ABI-PARITY",
     "CLI and ABI parity", "All seven surfaces and five CLI commands are discoverable from generated registries."),
    ("court:CONTROL-AUTHORITY-CEILING",
     "Authority ceiling", "Every record remains INFORMATION_ONLY with authority effect NONE, real A5 false, and G0 closed."),
)


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def seal(body, field):
    return {**body, field: hashlib.sha256(canonical(body)).hexdigest()}


def source_file_names():
    names = set(FILES)
    for package in (ROOT / "src/uclop", ROOT / "src/ucm"):
        names.update(path.relative_to(ROOT).as_posix() for path in package.rglob("*.py")
                     if path.is_file() and not path.is_symlink())
    return tuple(sorted(names))


def build():
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(ROOT / "src"))
    from ucm.pippi_work_units import build_acceptance_case, build_work_selection
    predecessor = json.loads((ROOT / "program/tss-r040/PROGRAM.json").read_text(encoding="utf-8"))
    members = []
    for name in source_file_names():
        path = ROOT / name
        if not path.is_file() or path.is_symlink():
            raise SystemExit("PROGRAM_REVIEW_R041_INPUT_MISSING_OR_ALIAS:" + name)
        raw = path.read_bytes()
        members.append({"path": name, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()})
    denominator = seal({"schema": "mosaic.ucm.program-review-r041-source-denominator.v0.1",
        "predecessor_program_root": predecessor["program_root"], "members": members,
        "member_count": len(members), "generated_program_outputs_excluded": True,
        "scope": "EXACT_R041_PROGRAM_GRAPH_AND_TYPED_REVIEW", **BOUNDARY}, "source_denominator_root")
    payload = {"SOURCE-DENOMINATOR.json": denominator}; entries = []
    for index, (check_id, title, statement) in enumerate(CASES, 1):
        identifier = f"PGR041-{index:02d}"
        requirement = seal({"schema": "mosaic.ucm.program-review-r041-requirement.v0.1",
            "requirement_id": identifier, "title": title, "requirement": statement,
            "predecessor_program_root": predecessor["program_root"],
            "source_denominator_root": denominator["source_denominator_root"],
            "direct_closure_check_id": check_id, "status": "CONSTRUCTION_SELECTION_ONLY",
            "acceptance_case_closed": False, "effect_authorized": False, **BOUNDARY}, "requirement_root")
        case = build_acceptance_case(acceptance_case_id=identifier,
            subject_root=predecessor["program_root"], requirement_root=requirement["requirement_root"],
            verification_surface=check_id, expected_result_code="PASS", current_status="UNMET")
        selection = build_work_selection(acceptance_case=case, work_class="DIRECT_ACCEPTANCE_CLOSURE",
            direct_closure_check_id=check_id, infrastructure_block=None)
        payload[f"{identifier}-REQUIREMENT.json"] = requirement
        payload[f"{identifier}-ACCEPTANCE-CASE.json"] = case
        payload[f"{identifier}-WORK-SELECTION.json"] = selection
        entries.append({"acceptance_case_id": identifier, "acceptance_case_root": case["acceptance_case_root"],
                        "work_selection_root": selection["work_selection_root"], "direct_closure_check_id": check_id})
    inventory = seal({"schema": "mosaic.ucm.program-review-r041-work-inventory.v0.1",
        "program_id": "UCM_PROGRAM_REVIEW_R041", "version": "v0.1", "engineering_revision": "r041",
        "predecessor_revision": "r040", "predecessor_program_root": predecessor["program_root"],
        "source_denominator_root": denominator["source_denominator_root"], "selections": entries,
        "acceptance_case_count": len(entries), "status": "CONSTRUCTION_SELECTION_ONLY",
        "acceptance_case_closed": False, "effect_authorized": False, **BOUNDARY}, "inventory_root")
    payload["WORK-SELECTION-INVENTORY.json"] = inventory
    payload["PROGRAM.json"] = seal({"schema": "mosaic.ucm.program-review-r041-program.v0.1",
        "program_id": "UCM_PROGRAM_REVIEW_R041", "version": "v0.1", "engineering_revision": "r041",
        "predecessor_revision": "r040", "predecessor_program_root": predecessor["program_root"],
        "source_denominator_root": denominator["source_denominator_root"], "inventory_root": inventory["inventory_root"],
        "case_count": len(entries), "direct_closure_check_ids": [row[0] for row in CASES],
        "operator_tier1_status": "NOT_RUN_BY_BUILDER", "independent_review_status": "NOT_PERFORMED",
        "publication_authorized": False, "status": "CONSTRUCTION_SELECTION_ONLY",
        "acceptance_case_closed": False, "effect_authorized": False, **BOUNDARY}, "program_root")
    return payload


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true"); mode.add_argument("--check", action="store_true")
    args = parser.parse_args(); payload = build()
    if args.write:
        OUT.mkdir(parents=True, exist_ok=True)
        for name, value in sorted(payload.items()): (OUT / name).write_bytes(canonical(value) + b"\n")
    else:
        if {path.name for path in OUT.glob("*.json")} != set(payload): raise SystemExit("PROGRAM_REVIEW_R041_RECORD_SET_DRIFT")
        for name, value in sorted(payload.items()):
            if (OUT / name).read_bytes() != canonical(value) + b"\n": raise SystemExit("PROGRAM_REVIEW_R041_RECORD_BYTES_DRIFT:" + name)
    print(json.dumps({"status": "PASS", "mode": "WRITE" if args.write else "CHECK",
        "program_root": payload["PROGRAM.json"]["program_root"], "case_count": len(CASES),
        "adversarial_cases_executed": 0, **BOUNDARY}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
