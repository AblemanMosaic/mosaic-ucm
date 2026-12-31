"""Read-only verifier for the UCM v0.2 T10 integration candidate."""
from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False).encode("utf-8")


def rooted(domain: str, value: Any) -> str:
    return hashlib.sha256(domain.encode("ascii") + b"\0" + canonical(value)).hexdigest()


def read(relative: str) -> dict[str, Any]:
    return json.loads((ROOT / relative).read_bytes())


def check_root(value: dict[str, Any], field: str, domain: str) -> None:
    body = {key: item for key, item in value.items() if key != field}
    if value[field] != rooted(domain, body):
        raise ValueError(f"ROOT_MISMATCH:{field}")


def load_qualifier():
    path = ROOT / "tools" / "qualify_candidate.py"
    spec = importlib.util.spec_from_file_location("ucm02_t10_qualifier", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def main() -> int:
    generated = list(ROOT.rglob("*.pyc")) + list(ROOT.rglob("*.pyo"))
    if generated or any(path.name == "__pycache__" for path in ROOT.rglob("*")):
        raise ValueError("BYTECODE_OR_CACHE_PRESENT")
    qualifier = load_qualifier()
    manifest = read("evidence/CANDIDATE-SOURCE-MANIFEST.json")
    rows = qualifier.source_rows()
    if rows != manifest["members"]:
        raise ValueError("SOURCE_MANIFEST_MISMATCH")
    observed_source_root = rooted("UCM02.T10.CANDIDATE.SOURCE.V1", {"members": rows})
    if observed_source_root != manifest["source_root"]:
        raise ValueError("SOURCE_ROOT_MISMATCH")

    for name in ("WINDOWS-WITNESS.json", "WSL-WITNESS.json"):
        witness = read(f"evidence/{name}")
        check_root(witness, "witness_root", "UCM02.T10.QUALIFICATION.WITNESS.V0.1")
        if witness["source_root"] != observed_source_root or witness["status"] != "PASS":
            raise ValueError(f"WITNESS_SUBJECT_OR_STATUS_MISMATCH:{name}")
    qualification = read("evidence/QUALIFICATION.json")
    check_root(qualification, "qualification_root", "UCM02.T10.QUALIFICATION.V0.1")
    if qualification["source_root"] != observed_source_root or qualification["status"] != "PASS":
        raise ValueError("QUALIFICATION_SUBJECT_OR_STATUS_MISMATCH")

    graph = read("program/PROGRAM-GRAPH-PROJECTION.json")
    check_root(graph, "graph_root", "UCM02.T10.PROGRAM.GRAPH.V0.1")
    if graph["source_root"] != observed_source_root or graph["goal_status"] != "CLOSED_BY_BUILDER_EVIDENCE":
        raise ValueError("PROGRAM_GRAPH_SUBJECT_OR_STATUS_MISMATCH")
    test_ids = set(qualification["test_ids"])
    for case in graph["cases"]:
        if case["status"] != "CLOSED" or not set(case["closure_checks"]).issubset(test_ids):
            raise ValueError(f"PROGRAM_CASE_NOT_CLOSED:{case['id']}")

    review = read("review/TYPED-REVIEW.json")
    check_root(review, "review_root", "UCM02.T10.TYPED.REVIEW.V0.1")
    if review["program_graph_root"] != graph["graph_root"]:
        raise ValueError("TYPED_REVIEW_GRAPH_MISMATCH")
    registry = read("registry/CLAUDEWORK-SYSTEM-HEADS.json")
    check_root(registry, "registry_root", "UCM02.CLAUDEWORK.SYSTEM.HEAD.REGISTRY.V0.1")
    handoff = read("HANDOFF.json")
    check_root(handoff, "handoff_root", "UCM02.T10.HANDOFF.V0.1")
    expected = {
        "source_root": observed_source_root,
        "qualification_root": qualification["qualification_root"],
        "program_graph_root": graph["graph_root"],
        "typed_review_root": review["review_root"],
        "frontier_registry_root": registry["registry_root"],
    }
    for key, value in expected.items():
        if handoff[key] != value:
            raise ValueError(f"HANDOFF_BINDING_MISMATCH:{key}")
    print(json.dumps({"status": "PASS", "candidate": handoff["candidate"],
                      "source_root": observed_source_root,
                      "qualification_root": qualification["qualification_root"],
                      "handoff_root": handoff["handoff_root"],
                      "standing": handoff["standing"],
                      "authority_effect": handoff["authority_effect"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
