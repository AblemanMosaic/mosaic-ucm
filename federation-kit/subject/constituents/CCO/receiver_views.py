"""Pure views over the result of ingesting one original compiler packet."""
from cco_editions import content_digest


ABI = "cco.receiver.v1"
EXPORT_PROFILE = "receipt-investigation.v1"


def _envelope(receipt, op):
    """The digest identifies the ingest response from which this view was derived."""
    if receipt.get("abi") != ABI or receipt.get("op") != "ingest":
        raise ValueError("receiver views require a compiler ingest result")
    result = {key: receipt[key] for key in ("abi", "status", "packet", "standing", "authority_effect")}
    for key in ("edition", "edition_digest", "closure_sha256", "missing_premise", "diagnostic"):
        if key in receipt:
            result[key] = receipt[key]
    return dict(result, op=op, receipt_sha256=content_digest(receipt), result=None)


def _selection(observations, ids):
    return {key: observations[key] for key in sorted(ids)}


def _supports(judgment):
    return [item["id"] for item in judgment["observations"]]


def _summary(judgment):
    return {key: judgment[key] for key in ("id", "scope", "claim", "disposition", "missing_premise")}


def _selector(row):
    if "pointer" in row:
        return row["pointer"]
    return f"line:{row['line']}:{row['start']}"


def explain(receipt, judgment_id):
    """Bind one workbench finding to its exact archive observations and native cases."""
    view = _envelope(receipt, "explain")
    if view["status"] != "INGESTED":
        return view
    if judgment_id not in receipt["judgments"]:
        raise ValueError(f"unknown judgment in selected packet: {judgment_id!r}")
    judgment = receipt["judgments"][judgment_id]
    evidence = _selection(receipt["observations"], _supports(judgment))
    cases = receipt["native_cases"]
    anchored = [key for key, row in cases.items() if judgment_id in row["judgment_ids"]]
    view["result"] = {
        "judgment": judgment, "observations": evidence,
        "native_cases": _selection(cases, anchored),
        "identity_roots": receipt["identity_roots"], "reproduction": receipt["reproduction"],
    }
    return view


def trace(receipt, target, coordinate=None):
    """Look up an observation ID, or an exact member and coordinate, and find its uses."""
    view = _envelope(receipt, "trace")
    if view["status"] != "INGESTED":
        return view
    observations = receipt["observations"]
    cases = receipt["native_cases"]
    case_ids = []
    if coordinate is None:
        ids = [target] if target in observations else []
        if not ids and target in cases:
            case_ids = [target]
    else:
        ids = [key for key, obs in observations.items() if
               obs["member"] == target and _selector(obs) == coordinate]
        if not ids:
            case_ids = [key for key, row in cases.items() if
                        row["member"] == target and row["pointer"] == coordinate]
    if case_ids:
        selected = {oid for key in case_ids for oid in cases[key]["observation_ids"]}
        evidence = _selection(observations, selected)
        jids = {jid for key in case_ids for jid in cases[key]["judgment_ids"]}
        selection = "NATIVE_CASE"
    elif ids:
        evidence = _selection(observations, ids)
        jids = {jid for jid, row in receipt["judgments"].items() if evidence.keys() & set(_supports(row))}
        case_ids = [key for key, row in cases.items() if evidence.keys() & set(row["observation_ids"])]
        selection = "OBSERVATION"
    else:
        raise ValueError(f"unknown observation or case in selected packet: {target!r} {coordinate!r}")
    found = {jid: _summary(receipt["judgments"][jid]) for jid in sorted(jids)}
    view["result"] = {
        "selection": selection, "observations": evidence, "judgment_ids": list(found),
        "judgments": found, "native_cases": _selection(cases, case_ids),
    }
    return view


def export(receipt, profile=EXPORT_PROFILE):
    """Return a complete, normalized filing for a receipt investigation."""
    view = _envelope(receipt, "export")
    if view["status"] != "INGESTED":
        return view
    if profile != EXPORT_PROFILE:
        raise ValueError(f"unknown receiver export profile: {profile!r}")
    findings = {}
    for jid, row in sorted(receipt["judgments"].items()):
        # Normalize shared evidence once, preserving every other field in the frozen judgment.
        finding = {k: value for k, value in row.items() if k != "observations"}
        findings[jid] = dict(finding, observation_ids=_supports(row))
    view["result"] = {
        "profile": profile, "findings": findings, "observations": receipt["observations"],
        "native_cases": receipt["native_cases"], "identity_roots": receipt["identity_roots"],
        "reproduction": receipt["reproduction"],
        "evidence_roles": {
            "observations": "Typed values extracted from the identified producer archive.",
            "findings": "Workbench interpretations at the specified judgment edition.",
            "identity_roots": "Native role-specific commitments at their original coordinates.",
            "missing_premise": "Evidence required to settle a held finding.",
        },
    }
    return view
