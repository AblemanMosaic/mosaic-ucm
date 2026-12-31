"""Resolve journal provider contracts against the pinned constituent source members."""
import hashlib
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
REGISTRY = HERE / "spec" / "t5-journal-routes.json"
REGISTRY_SHA256 = "87a6efa293adce0ffd7fb9067d8a1d545f051c013afed8ef7349848fda4e712c"


def file_identity(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def read_registry():
    raw = REGISTRY.read_bytes()
    if file_identity(raw)["sha256"] != REGISTRY_SHA256:
        raise ValueError("journal provider registry digest mismatch")
    return json.loads(raw)


def catalog(distribution):
    """Describe each route and check the actual donor files against release pins.

    distribution is the directory containing constituents/. Original archive and
    commit identities identify upstream editions. This check verifies the
    referenced expanded member bytes; full archive verification belongs to the
    candidate's intake and replay verifiers.
    """
    base = Path(distribution).resolve()
    registry = read_registry()
    identities = {}
    contracts = {}
    for name, contract in registry["contracts"].items():
        for member in contract["files"]:
            path = member["path"]
            if path not in identities:
                source = base / path
                try:
                    raw = source.read_bytes()
                except OSError as error:
                    raise ValueError(f"missing journal provider source: {path}") from error
                identities[path] = file_identity(raw)
            if identities[path] != {"bytes": member["bytes"], "sha256": member["sha256"]}:
                raise ValueError(f"journal provider source digest mismatch: {path}")
        contracts[name] = dict(contract, source=registry["components"][contract["owner"]])

    routes = {}
    for operation, record in registry["routes"].items():
        entry = record["federation_entry"]
        filename = entry.split(".", 1)[0] + ".py"
        native = [contracts[name] for name in record["native_contract_ids"]]
        route = {
            "adapter": record["adapter"],
            "operation": operation,
            "federation_adapter": {
                "entry": entry, "path": filename,
                **file_identity((HERE / filename).read_bytes()),
            },
            "binding_status": record["binding_status"],
            "native_contracts": native,
            "effective_budget": registry["budget_profiles"][record["budget_profile"]],
            "authority_effect": "NONE",
        }
        if operation.startswith("cco."):
            route["native_profile"] = {
                "cco.query": "cco.query.v1",
                "cco.resource": "cco.resource.v1",
                "cco.receiver": "cco.receiver.v1",
            }[operation]
        if "required_authority" in record:
            route["required_authority"] = record["required_authority"]
        routes[operation] = route
    return routes
