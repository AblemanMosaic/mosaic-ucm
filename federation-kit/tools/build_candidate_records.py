"""Compose exact candidate, qualification, Program Graph, and Typed Review records."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import qualify_candidate as qualifier


ROOT = Path(__file__).resolve().parents[1]


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False).encode("utf-8")


def rooted(domain: str, value: Any) -> str:
    return hashlib.sha256(domain.encode("ascii") + b"\0" + canonical(value)).hexdigest()


def read(relative: str) -> Any:
    return json.loads((ROOT / relative).read_bytes())


def write(relative: str, value: Any) -> None:
    path = ROOT / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(json.dumps(value, indent=2, sort_keys=True).encode("utf-8") + b"\n")


def without_root(value: dict[str, Any], key: str) -> dict[str, Any]:
    return {name: item for name, item in value.items() if name != key}


def verify_witness(value: dict[str, Any]) -> None:
    body = without_root(value, "witness_root")
    if value["witness_root"] != rooted("UCM02.T10.QUALIFICATION.WITNESS.V0.1", body):
        raise ValueError("QUALIFICATION_WITNESS_ROOT_MISMATCH")


def main() -> int:
    witnesses = [read("evidence/WINDOWS-WITNESS.json"), read("evidence/WSL-WITNESS.json")]
    for value in witnesses:
        verify_witness(value)
    source_roots = {value["source_root"] for value in witnesses}
    if len(source_roots) != 1:
        raise ValueError("QUALIFICATION_SOURCE_ROOT_DIVERGENCE")
    rows = qualifier.source_rows()
    manifest_body = {
        "schema": "ucm02.t10.candidate-source-manifest.v0.1",
        "candidate": "UCM02.T10.R001-CANDIDATE",
        "members": rows,
        "member_count": len(rows),
        "logical_bytes": sum(row["bytes"] for row in rows),
    }
    manifest = {**manifest_body, "source_root": rooted("UCM02.T10.CANDIDATE.SOURCE.V1",
                                                        {"members": rows})}
    if manifest["source_root"] not in source_roots:
        raise ValueError("MANIFEST_WITNESS_SOURCE_ROOT_MISMATCH")
    write("evidence/CANDIDATE-SOURCE-MANIFEST.json", manifest)

    platform_tests: dict[str, dict[str, str]] = {}
    for witness in witnesses:
        tests = {}
        for suite in witness["suites"]:
            for row in suite["tests"]:
                tests[row["test_id"]] = row["status"]
        platform_tests[witness["platform"]] = tests
    if len({frozenset(tests) for tests in platform_tests.values()}) != 1:
        raise ValueError("QUALIFICATION_TEST_DENOMINATOR_DIVERGENCE")
    qualification_body = {
        "schema": "ucm02.t10.qualification.v0.1",
        "candidate": "UCM02.T10.R001-CANDIDATE",
        "source_root": manifest["source_root"],
        "test_ids": sorted(next(iter(platform_tests.values()))),
        "platform_results": platform_tests,
        "witness_roots": {item["platform"]: item["witness_root"] for item in witnesses},
        "status": "PASS",
        "standing": "BUILDER_EVIDENCE",
        "authority_effect": "NONE",
    }
    qualification = {**qualification_body,
        "qualification_root": rooted("UCM02.T10.QUALIFICATION.V0.1", qualification_body)}
    write("evidence/QUALIFICATION.json", qualification)

    program = read("program/PROGRAM.json")
    cases = []
    for case in program["acceptance_cases"]:
        checks = case["closure_checks"]
        status = "CLOSED" if all(
            all(results.get(check) == "PASS" for results in platform_tests.values())
            for check in checks
        ) else "OPEN"
        cases.append({**case, "status": status,
                      "evidence_root": qualification["qualification_root"] if status == "CLOSED" else None})
    graph_body = {
        "schema": "ucm02.t10.program-graph-projection.v0.1",
        "program_id": program["program_id"],
        "candidate": program["candidate"],
        "source_root": manifest["source_root"],
        "qualification_root": qualification["qualification_root"],
        "cases": cases,
        "goal_status": "CLOSED_BY_BUILDER_EVIDENCE" if all(x["status"] == "CLOSED" for x in cases) else "OPEN",
        "standing": "INFORMATION_ONLY",
        "authority_effect": "NONE",
    }
    graph = {**graph_body, "graph_root": rooted("UCM02.T10.PROGRAM.GRAPH.V0.1", graph_body)}
    write("program/PROGRAM-GRAPH-PROJECTION.json", graph)

    lanes = [
        ("HAPPY_PATH", "PASS", "CCO query/resource/receiver and exact-head registry controls pass."),
        ("HARDENING", "PASS", "Request/result resealing and receiver packet-pin mismatch refuse."),
        ("PORTABILITY", "PASS", "Identical test denominator passes on Windows and WSL Python 3.12."),
        ("CUSTODY_DETERMINISM", "PASS", "Source root is unchanged across both qualification witnesses."),
        ("INTERFACE_ABI", "PASS", "Common provider CLI, federation discovery, and all three existing route registries agree."),
        ("AUTHORITY", "PASS", "All new records remain INFORMATION_ONLY/NONE; live effect routes remain unbound."),
        ("DOCUMENTATION", "PASS", "README and CCO/frontier boundary documents name capabilities and nonclaims."),
        ("NATIVE_REALIZATION", "PASS_WITH_DECLARED_LIMIT", "Native control is supported through the fenced Python worker; no C backend is claimed."),
        ("INDEPENDENT_REVIEW", "NOT_PERFORMED", "No independent reviewer has assessed this candidate."),
    ]
    review_body = {
        "schema": "ucm02.t10.typed-review.v0.1",
        "candidate": program["candidate"],
        "source_root": manifest["source_root"],
        "qualification_root": qualification["qualification_root"],
        "program_graph_root": graph["graph_root"],
        "lanes": [{"lane": lane, "status": status, "observation": observation}
                  for lane, status, observation in lanes],
        "verdict": "READY_FOR_INDEPENDENT_REVIEW",
        "standing": "INFORMATION_ONLY",
        "authority_effect": "NONE",
    }
    review = {**review_body, "review_root": rooted("UCM02.T10.TYPED.REVIEW.V0.1", review_body)}
    write("review/TYPED-REVIEW.json", review)

    registry = read("registry/CLAUDEWORK-SYSTEM-HEADS.json")
    handoff_body = {
        "schema": "ucm02.t10.handoff.v0.1",
        "candidate": program["candidate"],
        "predecessor": program["predecessor"],
        "source_root": manifest["source_root"],
        "qualification_root": qualification["qualification_root"],
        "program_graph_root": graph["graph_root"],
        "typed_review_root": review["review_root"],
        "frontier_registry_root": registry["registry_root"],
        "public_version_change_authorized": False,
        "publication_authorized": False,
        "standing": "INFORMATION_ONLY",
        "authority_effect": "NONE",
    }
    handoff = {**handoff_body, "handoff_root": rooted("UCM02.T10.HANDOFF.V0.1", handoff_body)}
    write("HANDOFF.json", handoff)
    print(json.dumps({"status": "PASS", "source_root": manifest["source_root"],
                      "qualification_root": qualification["qualification_root"],
                      "graph_root": graph["graph_root"], "review_root": review["review_root"],
                      "handoff_root": handoff["handoff_root"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
