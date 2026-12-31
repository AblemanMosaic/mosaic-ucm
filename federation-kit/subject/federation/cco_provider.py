"""First-class UCM v0.2 provider adapter for the exact CCO Turn F constituent."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any


HERE = Path(__file__).resolve().parent
DEFAULT_DISTRIBUTION = HERE.parent
CONTRACT_PATH = HERE / "spec" / "cco-provider-contract-v0.2.json"
REGISTRY_PATH = HERE / "spec" / "provider-registry-v0.2.json"
REQUEST_SCHEMA = "ucm02.cco-provider.request.v0.2"
RESULT_SCHEMA = "ucm02.cco-provider.result.v0.2"
BOUND = {"authority_effect": "NONE", "standing": "INFORMATION_ONLY"}


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False).encode("utf-8")


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def rooted(domain: str, value: dict[str, Any]) -> str:
    return digest(domain.encode("ascii") + b"\0" + canonical(value))


def require(condition: bool, code: str) -> None:
    if not condition:
        raise ValueError(code)


def _json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_bytes())
    require(isinstance(value, dict), "CCO_PROVIDER_JSON_OBJECT_REQUIRED")
    return value


def contract() -> dict[str, Any]:
    value = _json(CONTRACT_PATH)
    return {**value, "contract_root": rooted("UCM02.CCO.PROVIDER.CONTRACT.V0.2", value)}


def registry() -> dict[str, Any]:
    value = _json(REGISTRY_PATH)
    return {**value, "registry_root": rooted("UCM02.PROVIDER.REGISTRY.V0.2", value)}


def cco_root(distribution: Path) -> Path:
    root = distribution.resolve() / "constituents" / "CCO"
    require(root.is_dir(), "CCO_PROVIDER_CONSTITUENT_MISSING")
    return root


def _load_modules(distribution: Path):
    root = cco_root(distribution)
    location = str(root)
    if location not in sys.path:
        sys.path.insert(0, location)
    import cco_editions  # type: ignore
    import cco_queries  # type: ignore
    import cco_receiver  # type: ignore
    import cco_resources  # type: ignore
    return cco_editions, cco_queries, cco_receiver, cco_resources


def closure(distribution: Path, *, inventory: bool = False) -> dict[str, Any]:
    root = cco_root(distribution)
    rows = []
    files = [path for path in root.rglob("*") if path.is_file()]
    for path in sorted(files, key=lambda path: path.relative_to(root).as_posix()):
        relative = path.relative_to(root).as_posix()
        require(".." not in Path(relative).parts and not relative.startswith("/"),
                "CCO_PROVIDER_UNSAFE_PATH")
        raw = path.read_bytes()
        rows.append({"path": relative, "bytes": len(raw), "sha256": digest(raw)})
    body = {
        "schema": "ucm02.cco-provider-closure.v0.2",
        "provider_id": "CCO",
        "contract_root": contract()["contract_root"],
        "member_count": len(rows),
        "members_root": rooted("UCM02.CCO.PROVIDER.MEMBERS.V0.2", {"members": rows}),
        **BOUND,
    }
    result = {**body, "closure_root": rooted("UCM02.CCO.PROVIDER.CLOSURE.V0.2", body)}
    if inventory:
        result["members"] = rows
    return result


def reconstruct(distribution: Path) -> dict[str, Any]:
    editions, queries, receiver, resources = _load_modules(distribution)
    root = cco_root(distribution)
    query_discovery = queries.query(root, {"abi": queries.ABI, "op": "discover", "edition": "r002"})
    resource_profiles = resources.profiles(root)
    resource_cases = resources.cases(root)
    receiver_profiles = receiver.run(root, {"abi": receiver.ABI, "op": "profiles"})
    body = {
        "schema": "ucm02.cco-provider-reconstruction.v0.2",
        "provider_id": "CCO",
        "contract_root": contract()["contract_root"],
        "closure_root": closure(distribution)["closure_root"],
        "edition_catalog": editions.list_editions(root),
        "query_discovery_root": rooted("UCM02.CCO.QUERY.DISCOVERY.V0.2", query_discovery),
        "resource_profiles_root": rooted("UCM02.CCO.RESOURCE.PROFILES.V0.2", resource_profiles),
        "resource_cases_root": rooted("UCM02.CCO.RESOURCE.CASES.V0.2", resource_cases),
        "receiver_profiles_root": rooted("UCM02.CCO.RECEIVER.PROFILES.V0.2", receiver_profiles),
        **BOUND,
    }
    return {**body, "reconstruction_root": rooted("UCM02.CCO.PROVIDER.RECONSTRUCTION.V0.2", body)}


def _validate_request(value: Any) -> dict[str, Any]:
    require(isinstance(value, dict), "CCO_PROVIDER_REQUEST_OBJECT_REQUIRED")
    require(value.get("schema") == REQUEST_SCHEMA, "CCO_PROVIDER_REQUEST_SCHEMA")
    require(value.get("surface") in {"query", "resource", "receiver"},
            "CCO_PROVIDER_SURFACE_UNKNOWN")
    require(isinstance(value.get("request"), dict), "CCO_PROVIDER_INNER_REQUEST_REQUIRED")
    require(set(value) <= {"schema", "surface", "request", "expected_packet_sha256"},
            "CCO_PROVIDER_REQUEST_FIELD_UNKNOWN")
    return value


def _verify_receiver_packet(request: dict[str, Any], expected: Any) -> None:
    if request.get("op") == "profiles":
        require(expected is None, "CCO_PROVIDER_UNUSED_PACKET_PIN")
        return
    require(isinstance(expected, str) and len(expected) == 64 and
            all(c in "0123456789abcdef" for c in expected),
            "CCO_PROVIDER_PACKET_PIN_REQUIRED")
    packet = Path(request.get("packet", ""))
    require(packet.is_file(), "CCO_PROVIDER_PACKET_MISSING")
    require(digest(packet.read_bytes()) == expected, "CCO_PROVIDER_PACKET_PIN_MISMATCH")


def run(distribution: Path, request_value: Any) -> dict[str, Any]:
    request_value = _validate_request(request_value)
    _, queries, receiver, resources = _load_modules(distribution)
    root = cco_root(distribution)
    surface = request_value["surface"]
    request = request_value["request"]
    if surface == "query":
        result = queries.query(root, request)
    elif surface == "receiver":
        _verify_receiver_packet(request, request_value.get("expected_packet_sha256"))
        result = receiver.run(root, request)
    else:
        op = request.get("op")
        if op == "profiles":
            require(set(request) == {"abi", "op"} and request["abi"] == resources.ABI,
                    "CCO_PROVIDER_RESOURCE_REQUEST_INVALID")
            result = resources.profiles(root)
        elif op == "cases":
            require(set(request) == {"abi", "op"} and request["abi"] == resources.ABI,
                    "CCO_PROVIDER_RESOURCE_REQUEST_INVALID")
            result = resources.cases(root)
        elif op == "evaluate":
            require(set(request) == {"abi", "op", "case"} and request["abi"] == resources.ABI,
                    "CCO_PROVIDER_RESOURCE_REQUEST_INVALID")
            result = resources.evaluate(root, request["case"])
        elif op == "replay":
            require(set(request) == {"abi", "op", "case_id"} and request["abi"] == resources.ABI,
                    "CCO_PROVIDER_RESOURCE_REQUEST_INVALID")
            result = resources.replay(root, request["case_id"])
        else:
            raise ValueError("CCO_PROVIDER_RESOURCE_OPERATION_UNKNOWN")
    body = {
        "schema": RESULT_SCHEMA,
        "provider_id": "CCO",
        "realization": "PYTHON_REFERENCE",
        "contract_root": contract()["contract_root"],
        "closure_root": closure(distribution)["closure_root"],
        "request_root": rooted("UCM02.CCO.PROVIDER.REQUEST.V0.2", request_value),
        "result": result,
        **BOUND,
    }
    return {**body, "result_root": rooted("UCM02.CCO.PROVIDER.RESULT.V0.2", body)}


def verify(distribution: Path, request_value: Any, observed: Any) -> dict[str, Any]:
    expected = run(distribution, request_value)
    require(observed == expected, "CCO_PROVIDER_RESULT_MISMATCH")
    return {
        "schema": "ucm02.cco-provider-verification.v0.2",
        "provider_id": "CCO",
        "status": "PASS",
        "request_root": expected["request_root"],
        "result_root": expected["result_root"],
        "closure_root": expected["closure_root"],
        **BOUND,
    }


def compare(left: Any, right: Any) -> dict[str, Any]:
    require(isinstance(left, dict) and isinstance(right, dict),
            "CCO_PROVIDER_COMPARISON_OBJECT_REQUIRED")
    for item in (left, right):
        require(item.get("schema") == RESULT_SCHEMA and item.get("provider_id") == "CCO",
                "CCO_PROVIDER_COMPARISON_SCHEMA")
    require(left["request_root"] == right["request_root"],
            "CCO_PROVIDER_COMPARISON_REQUEST_MISMATCH")
    require(left["result"] == right["result"], "CCO_PROVIDER_COMPARISON_RESULT_MISMATCH")
    return {
        "schema": "ucm02.cco-provider-comparison.v0.2",
        "provider_id": "CCO",
        "status": "SAME_SEMANTIC_RESULT",
        "realizations": sorted({left["realization"], right["realization"]}),
        "request_root": left["request_root"],
        "result_roots": sorted({left["result_root"], right["result_root"]}),
        "cross_realization": left["realization"] != right["realization"],
        **BOUND,
    }


def discover(distribution: Path) -> dict[str, Any]:
    item = contract()
    return {
        "schema": "ucm02.provider-discovery.v0.2",
        "provider_id": "CCO",
        "contract": item,
        "registry_root": registry()["registry_root"],
        "closure": closure(distribution),
        **BOUND,
    }
