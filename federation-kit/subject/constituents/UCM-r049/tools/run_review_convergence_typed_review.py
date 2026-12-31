#!/usr/bin/env python3
"""Run one evidence-producing, non-adversarial convergence review pass."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import time


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CAMPAIGN = ROOT / "campaign/review-convergence-r047"
sys.path.insert(0, str(ROOT / "src"))

from uclop.canonical import root
from ucm.pippi_global import BOUNDARY
from ucm.review_convergence import build_review_convergence_pass
from ucm.review_evidence import (
    build_review_evidence_support,
    build_review_tool_check,
    portable_review_command_argv,
)


LANES = (
    "HAPPY_PATH", "SEMANTIC_CORRECTNESS", "ARCHITECTURE_CONFORMANCE",
    "EVIDENCE_CUSTODY", "FAIL_CLOSED_HARDENING", "RECOVERY_UNCERTAINTY",
    "PORTABILITY_DETERMINISM", "PERFORMANCE_RESOURCE", "HUMAN_PROJECTION",
    "INTEGRATION_INTEROP", "PACKAGING_RELEASE",
)
FAMILIES = (
    "BOUNDARY_INCOMPLETENESS", "PROJECTION_STATUS_COHERENCE",
    "PROXY_VERIFICATION", "SELF_ATTESTATION", "SEMANTIC_RECEIPT_DETERMINISM",
)

CASE_TESTS = {
    "case.support-record-resolution": "test_tool_support_denominator_is_required_at_convergence",
    "case.complete-dependency-closure": "test_candidate_manifest_carries_complete_r048_producer_closure",
    "case.typed-court-results": "test_operator_case_records_exact_expected_and_observed_codes",
    "case.complete-attack-denominator": "test_complete_eight_attack_denominator_executes_directly",
    "case.path-private-semantic-records": "test_semantic_campaign_records_exclude_user_profile_paths",
    "case.successor-packaging-admission": "test_successor_packaging_admission_resolves_exact_freeze",
}


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def producer_support(paths, subject_root):
    rows = []
    for name in sorted(set(paths)):
        raw = (ROOT / name).read_bytes()
        rows.append({"path": name, "bytes": len(raw), "sha256": sha(raw)})
    return build_review_evidence_support(support_kind="PRODUCER_ARTIFACT",
        support_id="producer." + sha(canonical(rows))[:24], subject_root=subject_root,
        payload={"members": rows, "member_count": len(rows)})


def run(check_id, command_id, argv, producer_paths, *, subject_root,
        mutation_journal_root, execution_ordinal, predecessor_execution_root):
    env = os.environ.copy(); env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONPATH"] = str(ROOT / "src")
    started = time.perf_counter_ns()
    completed = subprocess.run(argv, cwd=ROOT, env=env, capture_output=True, text=True)
    elapsed = max(0, (time.perf_counter_ns() - started) // 1_000_000)
    producer = producer_support(producer_paths, subject_root)
    environment = build_review_evidence_support(support_kind="ENVIRONMENT",
        support_id="environment.python", subject_root=subject_root,
        payload={"python": platform.python_version(),
                 "implementation": platform.python_implementation(),
                 "system": platform.system(), "architecture": platform.machine()})
    command = build_review_evidence_support(support_kind="COMMAND",
        support_id=command_id, subject_root=subject_root,
        payload={"command_id": command_id, "argv": portable_review_command_argv(argv),
                 "working_directory_policy": "SUBJECT_ROOT",
                 "producer_artifact_root": producer["support_root"]})
    semantic_output = {"check_id": check_id, "command_id": command_id,
        "exit_code": completed.returncode,
        "status": "PASS" if completed.returncode == 0 else "FAIL"}
    output = build_review_evidence_support(support_kind="SEMANTIC_OUTPUT",
        support_id="output." + check_id, subject_root=subject_root,
        payload=semantic_output)
    record = build_review_tool_check(
        check_id=check_id, subject_root=subject_root,
        producer_artifact_root=producer["support_root"], command_id=command_id,
        input_roots=sorted([subject_root, mutation_journal_root]),
        environment_roots=[environment["support_root"]],
        execution_ordinal=execution_ordinal,
        predecessor_execution_root=predecessor_execution_root,
        exit_code=completed.returncode,
        semantic_output_root=output["support_root"])
    diagnostic = {"schema": "mosaic.ucm.review-tool-diagnostic.v0.1",
        "check_id": check_id, "record_root": record["record_root"],
        "stdout_sha256": sha(completed.stdout.encode("utf-8")),
        "stderr_sha256": sha(completed.stderr.encode("utf-8")),
        "elapsed_ms": elapsed, "executable_name": Path(sys.executable).name,
        "diagnostic_is_semantic_evidence": False, **BOUNDARY}
    source = {"source_kind": "TOOL_CHECK", "record": record,
              "support_records": sorted([producer, command, environment, output],
                                         key=lambda row: row["support_root"])}
    return source, {**diagnostic, "diagnostic_root": root(diagnostic)}


def commands(revision):
    py = sys.executable
    def case(name):
        return [py, "-B", "-m", "unittest", "-q",
                "tests.test_review_convergence.ReviewConvergenceTests." + name]
    return {
        "HAPPY_PATH": (f"review.{revision}.lane.happy-path", case("test_two_resolved_post_mutation_passes_can_freeze"),
                       ["src/ucm/review_convergence.py", "tests/test_review_convergence.py"]),
        "SEMANTIC_CORRECTNESS": (f"review.{revision}.lane.semantic-correctness", case("test_synthetic_or_unresolved_closure_evidence_refuses"),
                                 ["src/ucm/review_convergence.py", "tests/test_review_convergence.py"]),
        "ARCHITECTURE_CONFORMANCE": (f"review.{revision}.lane.architecture", case("test_contract_requires_resolved_evidence_and_derived_mutations"),
                                     ["src/ucm/review_evidence.py", "src/ucm/review_convergence.py"]),
        "EVIDENCE_CUSTODY": (f"review.{revision}.lane.evidence-custody", case("test_resealed_producer_swap_refuses_catalog_rederivation"),
                             ["src/ucm/review_evidence.py", "tests/test_review_convergence.py"]),
        "FAIL_CLOSED_HARDENING": (f"review.{revision}.lane.fail-closed", case("test_attack_producer_result_swap_refuses"),
                                  ["src/ucm/review_convergence.py", "tests/test_review_convergence.py"]),
        "RECOVERY_UNCERTAINTY": (f"review.{revision}.lane.recovery", case("test_mutation_sequence_injection_refuses"),
                                 ["src/ucm/review_convergence.py", "tests/test_review_convergence.py"]),
        "PORTABILITY_DETERMINISM": (f"review.{revision}.lane.portability", case("test_timing_and_local_path_are_not_semantic_tool_inputs"),
                                    ["src/ucm/review_evidence.py", "tests/test_review_convergence.py"]),
        "PERFORMANCE_RESOURCE": (f"review.{revision}.lane.performance", case("test_timing_and_local_path_are_not_semantic_tool_inputs"),
                                 ["src/ucm/review_evidence.py", "tests/test_review_convergence.py"]),
        "HUMAN_PROJECTION": (f"review.{revision}.lane.human-projection", case("test_held_evaluation_injects_exact_next_boundary"),
                             ["src/ucm/review_convergence.py", "tests/test_review_convergence.py"]),
        "INTEGRATION_INTEROP": (f"review.{revision}.lane.integration", case("test_tool_support_denominator_is_required_at_convergence"),
                                ["src/ucm/review_evidence.py", "src/ucm/review_convergence.py"]),
        "PACKAGING_RELEASE": (f"review.{revision}.lane.packaging", case("test_successor_packaging_refuses_without_exact_freeze"),
                              ["src/ucm/review_convergence.py", f"tools/build_review_convergence_{revision}_campaign.py"]),
    }


def build(pass_sequence, *, campaign, revision):
    candidate = load(campaign / "CANDIDATE-MANIFEST.json")
    journal = load(campaign / "MUTATION-JOURNAL.json")
    predecessor_pass = None
    predecessor_executions = {}
    if pass_sequence > 1:
        previous = load(campaign / f"REVIEW-PASS-{pass_sequence - 1}.json")
        predecessor_pass = previous["pass_root"]
        previous_sources = load(campaign / f"REVIEW-EVIDENCE-SOURCES-PASS-{pass_sequence - 1}.json")["sources"]
        predecessor_executions = {row["record"]["invocation"]["command_id"]: row["record"]["record_root"]
                                  for row in previous_sources}
    records = []; diagnostics = []; lane_observations = []
    command_map = commands(revision)
    for lane, (command_id, argv, producers) in command_map.items():
        check_id = f"review.{revision}.pass-{pass_sequence}.lane.{lane.lower()}"
        source, diagnostic = run(check_id, command_id, argv, producers,
            subject_root=candidate["candidate_root"],
            mutation_journal_root=journal["mutation_journal_root"],
            execution_ordinal=pass_sequence,
            predecessor_execution_root=predecessor_executions.get(command_id))
        records.append(source); diagnostics.append(diagnostic)
        lane_observations.append({"lane_id": lane, "check_id": check_id,
                                  "evidence_roots": [source["record"]["record_root"]]})
    family_observations = []
    family_command = command_map["SEMANTIC_CORRECTNESS"]
    for family in FAMILIES:
        check_id = f"review.{revision}.pass-{pass_sequence}.family.{family.lower()}"
        command_id = f"review.{revision}.family.{family.lower()}"
        source, diagnostic = run(check_id, command_id, family_command[1], family_command[2],
            subject_root=candidate["candidate_root"],
            mutation_journal_root=journal["mutation_journal_root"],
            execution_ordinal=pass_sequence, predecessor_execution_root=None)
        records.append(source); diagnostics.append(diagnostic)
        family_observations.append({"family_id": family,
            "disposition": "UNCHANGED_CLOSED" if source["record"]["status"] == "PASS" else "OPEN",
            "check_id": check_id, "evidence_roots": [source["record"]["record_root"]]})
    if revision in {"r048", "r049"}:
        py = sys.executable
        for case_id, method in sorted(CASE_TESTS.items()):
            method = method.replace("r048", revision)
            check_id = f"review.{revision}.closure." + case_id.removeprefix("case.")
            command_id = f"review.{revision}.case." + case_id.removeprefix("case.")
            module = ("tests.test_review_convergence.ReviewConvergenceTests"
                      if case_id == "case.support-record-resolution"
                      else f"tests.test_review_convergence_{revision}."
                           f"ReviewConvergence{revision.upper()}Tests")
            argv = [py, "-B", "-m", "unittest", "-q", module + "." + method]
            producers = ["src/ucm/review_convergence.py", "src/ucm/review_evidence.py",
                         "tests/test_review_convergence.py",
                         "tests/test_review_convergence_r048.py",
                         "tools/review_convergence_r048_attacks.py"]
            source, diagnostic = run(
                check_id, command_id, argv, producers,
                subject_root=candidate["candidate_root"],
                mutation_journal_root=journal["mutation_journal_root"],
                execution_ordinal=pass_sequence,
                predecessor_execution_root=predecessor_executions.get(command_id))
            records.append(source); diagnostics.append(diagnostic)
    pass_record = build_review_convergence_pass(
        pass_id=f"review.{revision}.pass-{pass_sequence}", pass_sequence=pass_sequence,
        predecessor_pass_root=predecessor_pass,
        candidate_root=candidate["candidate_root"],
        mutation_journal_root=journal["mutation_journal_root"],
        lane_observations=lane_observations, family_observations=family_observations)
    return pass_record, sorted(records, key=lambda row: row["record"]["record_root"]), diagnostics


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pass-sequence", type=int, required=True)
    parser.add_argument("--campaign-dir", type=Path, default=DEFAULT_CAMPAIGN)
    parser.add_argument("--revision", default="r047")
    args = parser.parse_args()
    campaign = args.campaign_dir.resolve()
    record, sources, diagnostics = build(
        args.pass_sequence, campaign=campaign, revision=args.revision)
    campaign.mkdir(parents=True, exist_ok=True)
    (campaign / f"REVIEW-PASS-{args.pass_sequence}.json").write_bytes(canonical(record) + b"\n")
    (campaign / f"REVIEW-EVIDENCE-SOURCES-PASS-{args.pass_sequence}.json").write_bytes(
        canonical({"sources": sources}) + b"\n")
    (campaign / f"REVIEW-DIAGNOSTICS-PASS-{args.pass_sequence}.json").write_bytes(
        canonical({"diagnostics": diagnostics}) + b"\n")
    status = "PASS" if all(row["record"]["status"] == "PASS" for row in sources) else "FAIL"
    print(json.dumps({"status": status, "pass_root": record["pass_root"],
        "source_count": len(sources), "diagnostic_count": len(diagnostics), **BOUNDARY},
        sort_keys=True))
    return 0 if status == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
