#!/usr/bin/env python3
"""Build or check the neutral r038 requalification demonstrations."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "examples/requalification-scope"
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "src"))

from uclop.canonical import canonical_bytes, root  # noqa: E402
from ucm.requalification_scope import (  # noqa: E402
    build_claim_dependency_map,
    build_evidence_scope_profile,
    evaluate_requalification_impact,
)


BOUNDARY = {"standing": "INFORMATION_ONLY", "authority_effect": "NONE",
            "real_a5": False, "g0": "CLOSED"}


def h(label: str) -> str:
    return root({"requalification_demo_label": label})


def component_rows(consumer: str):
    rows = [
        ("external", "EXTERNAL_DEPENDENCIES", []),
        ("protocol", "PROTOCOLS_SCHEMAS", ["external"]),
        ("runtime", "RUNTIME_EFFECTS", ["protocol"]),
        ("adapter", "ADAPTERS", ["protocol", "runtime"]),
        ("tests", "TESTS", ["adapter", "runtime"]),
        ("validator", "VALIDATORS", ["protocol"]),
        ("packaging", "PACKAGING_CI_DOCS", ["runtime"]),
    ]
    return [{
        "component_id": component_id,
        "role": role,
        "state_root": h(f"{consumer}:baseline:{component_id}:state"),
        "semantic_root": h(f"{consumer}:{component_id}:semantic"),
        "governance_root": h(f"{consumer}:{component_id}:governance"),
        "environment_root": h(f"{consumer}:{component_id}:environment"),
        "depends_on_component_ids": dependencies,
        "closure_coverage": "COMPLETE",
    } for component_id, role, dependencies in rows]


def build_profile(consumer: str, generation: str, changed: str | None = None):
    rows = component_rows(consumer)
    if changed is not None:
        row = next(value for value in rows if value["component_id"] == changed)
        row["state_root"] = h(f"{consumer}:{generation}:{changed}:state")
    return build_evidence_scope_profile(
        profile_id=f"MOSAIC.{consumer}.EVIDENCE_SCOPE",
        profile_version="v0.1",
        subject_root=h(f"{consumer}:{generation}:subject"),
        jurisdiction_root=h(f"{consumer}:jurisdiction"),
        policy_root=h(f"{consumer}:policy"),
        components=rows,
    )


def build_claims(profile, consumer: str):
    def row(claim_id, claim_class, ids, operation="PURE", raw=False):
        return {
            "claim_id": claim_id,
            "lane_id": f"{consumer.lower()}:{claim_id}:lane",
            "case_id": f"{consumer.lower()}:{claim_id}:case",
            "claim_class": claim_class,
            "component_ids": sorted(set(ids + ["validator"])),
            "environment_roots": [h(f"{consumer}:{claim_id}:environment")],
            "validator_component_id": "validator",
            "raw_evidence_roots": [h(f"{consumer}:{claim_id}:raw-evidence")] if raw else [],
            "operation_class": operation,
            "raw_evidence_revalidation_allowed": raw,
            "freshness_required": operation != "PURE",
            "closure_coverage": "COMPLETE",
        }
    return build_claim_dependency_map(
        profile=profile,
        map_id=f"MOSAIC.{consumer}.CLAIM_DEPENDENCIES",
        map_version="v0.1",
        claims=[
            row("runtime", "RUNTIME_BEHAVIOR", ["runtime"]),
            row("effect", "EFFECT_SAFETY", ["adapter", "runtime"], "MUTATION", True),
            row("protocol", "PROTOCOL_CONFORMANCE", ["protocol"]),
            row("tests", "TEST_CONFORMANCE", ["tests"]),
            row("packaging", "PACKAGING_CUSTODY", ["packaging"]),
            row("validator", "VALIDATOR_CONFORMANCE", ["validator"], raw=True),
        ],
    )


def disposition_map(impact):
    return {row["claim_id"]: row["disposition"]
            for row in impact["claim_dispositions"]}


def build():
    mmc_before = build_profile("MMC", "baseline")
    mmc_after = build_profile("MMC", "packaging-successor", "packaging")
    mmc_claims = build_claims(mmc_before, "MMC")
    mmc_impact = evaluate_requalification_impact(
        before_profile=mmc_before, after_profile=mmc_after,
        claim_map=mmc_claims,
        current_freshness=[{"claim_id": "effect", "status": "FRESH",
                            "evidence_root": h("MMC:effect:freshness")}],
        release_candidate=False,
        candidate_frozen=False, review_saturation_root=None)

    ucm_before = build_profile("UCM", "baseline")
    ucm_after = build_profile("UCM", "validator-successor", "validator")
    ucm_claims = build_claims(ucm_before, "UCM")
    ucm_impact = evaluate_requalification_impact(
        before_profile=ucm_before, after_profile=ucm_after,
        claim_map=ucm_claims,
        current_freshness=[{"claim_id": "effect", "status": "FRESH",
                            "evidence_root": h("UCM:effect:freshness")}],
        release_candidate=True,
        candidate_frozen=True, review_saturation_root=h("UCM:review-saturation"))

    mmc_dispositions = disposition_map(mmc_impact)
    ucm_dispositions = disposition_map(ucm_impact)
    assertions = {
        "mmc_packaging_reruns": mmc_dispositions["packaging"] == "RERUN_PURE_CHECK",
        "mmc_runtime_retained": mmc_dispositions["runtime"] == "RETAIN",
        "mmc_effect_evidence_retained": mmc_dispositions["effect"] == "RETAIN",
        "ucm_raw_effect_evidence_revalidated":
            ucm_dispositions["effect"] == "REVALIDATE_RAW_EVIDENCE",
        "ucm_pure_runtime_reruns": ucm_dispositions["runtime"] == "RERUN_PURE_CHECK",
        "ucm_full_release_denominator_preserved":
            ucm_impact["full_denominator_requalification_required_for_release"] is True,
        "no_effect_authority": not mmc_impact["effect_execution_authorized"]
            and not ucm_impact["effect_execution_authorized"],
        "no_release_qualification": not mmc_impact["release_qualified"]
            and not ucm_impact["release_qualified"],
    }
    if not all(assertions.values()):
        raise SystemExit("REQUALIFICATION_DEMONSTRATION_ASSERTION_FAILED")
    demonstration_body = {
        "schema": "mosaic.ucm.requalification-two-consumer-demonstration.v0.1",
        "version": "v0.1", "engineering_revision": "r038",
        "consumer_ids": ["MMC", "UCM"],
        "mmc_impact_root": mmc_impact["impact_root"],
        "ucm_impact_root": ucm_impact["impact_root"],
        "assertions": assertions,
        "adversarial_cases_executed": 0,
        "application_code_executed": False,
        "effect_execution_authorized": False,
        "release_qualified": False,
        **BOUNDARY,
    }
    demonstration = {**demonstration_body,
                     "demonstration_root": root(demonstration_body)}
    return {
        "MMC-BEFORE-PROFILE.json": mmc_before,
        "MMC-AFTER-PROFILE.json": mmc_after,
        "MMC-CLAIM-MAP.json": mmc_claims,
        "MMC-IMPACT.json": mmc_impact,
        "UCM-BEFORE-PROFILE.json": ucm_before,
        "UCM-AFTER-PROFILE.json": ucm_after,
        "UCM-CLAIM-MAP.json": ucm_claims,
        "UCM-IMPACT.json": ucm_impact,
        "DEMONSTRATION.json": demonstration,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    payload = build()
    mismatches = []
    if args.write:
        OUT.mkdir(parents=True, exist_ok=True)
        unexpected = {path.name for path in OUT.glob("*.json")} - set(payload)
        if unexpected:
            raise SystemExit("REQUALIFICATION_DEMO_UNDECLARED_OUTPUT")
        for name, value in sorted(payload.items()):
            (OUT / name).write_bytes(canonical_bytes(value) + b"\n")
    else:
        actual = {path.name for path in OUT.glob("*.json")} if OUT.is_dir() else set()
        if actual != set(payload):
            mismatches.append("RECORD_SET")
        for name, value in sorted(payload.items()):
            if not (OUT / name).is_file() or (OUT / name).read_bytes() != canonical_bytes(value) + b"\n":
                mismatches.append(name)
    result = {"status": "PASS" if not mismatches else "REFUSED",
              "mode": "WRITE" if args.write else "CHECK",
              "record_count": len(payload), "mismatches": sorted(set(mismatches)),
              "demonstration_root": payload["DEMONSTRATION.json"]["demonstration_root"],
              "adversarial_cases_executed": 0, **BOUNDARY}
    print(json.dumps(result, sort_keys=True))
    return 0 if not mismatches else 3


if __name__ == "__main__":
    raise SystemExit(main())
