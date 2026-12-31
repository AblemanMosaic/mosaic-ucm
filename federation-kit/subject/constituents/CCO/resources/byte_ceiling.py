"""Evaluate the byte-ceiling.v1 reference profile over one declared case."""
from collections import defaultdict


KINDS = ("DECLARATION", "UPPER_BOUND", "PROVIDER_COMMITMENT", "OBSERVATION")


def _fields(obj, keys, where):
    if type(obj) is not dict or set(obj) != set(keys):
        raise ValueError(f"{where} requires exactly {', '.join(keys)}")


def _text(value, where):
    if type(value) is not str or not value.strip():
        raise ValueError(f"{where} requires nonempty text")


def _natural(value, where):
    if type(value) is not int or value < 0:
        raise ValueError(f"{where} requires a nonnegative integer")


def _names(value, where, required=False):
    if type(value) is not list or (required and not value):
        raise ValueError(f"{where} requires a list of condition names")
    for item in value:
        _text(item, where)
    if len(set(value)) != len(value):
        raise ValueError(f"{where} contains duplicate condition names")


def _facts(step, resource, where):
    """Bind each fact to the exact resource, occurrence and measurement dimension."""
    target = {"subject": resource["id"], "revision": resource["revision"], "stage": resource["stage"],
              "unit": resource["unit"], "attempt": step["attempt"]}
    if type(step["facts"]) is not list:
        raise ValueError(f"{where}/facts requires an array")

    selected = defaultdict(list)
    assessment = []
    for n, fact in enumerate(step["facts"]):
        path = f"{where}/facts/{n}"
        fields = ["kind", "value", "source", "scope"]
        if isinstance(fact, dict) and fact.get("kind") == "UPPER_BOUND":
            fields.append("assumptions")
        _fields(fact, fields, path)
        kind = fact["kind"]
        if kind not in KINDS:
            raise ValueError(f"{path}/kind is unknown")
        _natural(fact["value"], f"{path}/value")
        _text(fact["source"], f"{path}/source")
        _fields(fact["scope"], target, f"{path}/scope")
        for name, value in fact["scope"].items():
            _text(value, f"{path}/scope/{name}")
        if kind == "UPPER_BOUND":
            _names(fact["assumptions"], f"{path}/assumptions", required=True)

        differences = [k for k in target if target[k] != fact["scope"][k]]
        needed = sorted(set(fact.get("assumptions", [])) - set(step["accepted_assumptions"]))
        if differences:
            status = "OUTSIDE_SCOPE"
        elif needed:
            status = "ASSUMPTIONS_UNESTABLISHED"
        else:
            status = "APPLICABLE"
            selected[kind].append(fact["value"])
        assessment.append({"input": path, "source": fact["source"], "kind": kind, "value": fact["value"],
                           "status": status, "scope_differences": differences, "missing_assumptions": needed})
    return selected, assessment


def _compare(selected, ceiling):
    observed = sorted(set(selected["OBSERVATION"]))
    upper = min(selected["UPPER_BOUND"], default=None)
    if len(observed) > 1 or (observed and upper is not None and observed[0] > upper):
        return ("BYTE_EVIDENCE_CONFLICT", "HELD",
                "An attributable correction resolving the incompatible observed values or applicable bound.")
    if observed:
        if observed[0] > ceiling:
            return "BYTE_LIMIT_EXCEEDED", "REFUSED", None
        return "WITHIN_BYTE_LIMIT", "SATISFIED", None
    if upper is not None and upper <= ceiling:
        return "WITHIN_PROVEN_BOUND", "SATISFIED", None
    return ("BYTE_USE_UNESTABLISHED", "HELD",
            "A byte observation bound to this subject, revision, stage and attempt, "
            "or an applicable upper bound at or below the ceiling under established assumptions.")


def _grounds(assessment, code, where):
    """Identify the literal input coordinates bearing on this byte finding."""
    applicable = [row for row in assessment if row["status"] == "APPLICABLE"]
    if code in ("WITHIN_BYTE_LIMIT", "BYTE_LIMIT_EXCEEDED"):
        rows = [row for row in applicable if row["kind"] == "OBSERVATION"]
    elif code == "WITHIN_PROVEN_BOUND":
        bounds = [row for row in applicable if row["kind"] == "UPPER_BOUND"]
        tightest = min(row["value"] for row in bounds)
        rows = [row for row in bounds if row["value"] == tightest]
    elif code == "BYTE_EVIDENCE_CONFLICT":
        rows = [row for row in applicable if row["kind"] in ("OBSERVATION", "UPPER_BOUND")]
    else:
        rows = assessment
    return [row["input"] for row in rows] or [f"{where}/facts"]


def _outcome(step, resource, i):
    where = f"/steps/{i}"
    _fields(step, ["operation", "attempt", "actor", "authority", "accepted_assumptions", "facts"], where)
    if step["operation"] != "check_bytes":
        raise ValueError(f"{where}/operation must be check_bytes")
    for key in ("attempt", "actor"):
        _text(step[key], f"{where}/{key}")
    authority = step["authority"]
    if authority not in ("GRANTED", "DENIED", "UNKNOWN"):
        raise ValueError(f"{where}/authority is unknown")
    _names(step["accepted_assumptions"], f"{where}/accepted_assumptions")
    selected, assessment = _facts(step, resource, where)
    resource_code, resource_disposition, resource_premise = _compare(selected, resource["ceiling"])
    grounds = ["/resource"] + _grounds(assessment, resource_code, where)
    if any(row["kind"] == "UPPER_BOUND" for row in assessment):
        grounds.append(f"{where}/accepted_assumptions")
    grant_premise = ("A scoped authorization decision for this actor, attempt and operation."
                     if authority == "UNKNOWN" else None)
    if authority == "DENIED":
        code, disposition, premise = "AUTHORITY_DENIED", "REFUSED", None
    elif authority == "UNKNOWN" and resource_disposition != "REFUSED":
        code, disposition, premise = "AUTHORITY_UNESTABLISHED", "HELD", grant_premise
    else:
        code, disposition, premise = resource_code, resource_disposition, resource_premise
    return {
        "step": i, "operation": step["operation"], "actor": step["actor"], "attempt": step["attempt"],
        "authority": authority, "authority_missing_premise": grant_premise, "code": code, "disposition": disposition, "missing_premise": premise,
        "byte_decision": {"code": resource_code, "disposition": resource_disposition,
                          "missing_premise": resource_premise, "ceiling": resource["ceiling"], "evidence": grounds},
        "evidence": [f"{where}/actor", f"{where}/attempt", f"{where}/authority"] + grounds,
        "fact_assessments": assessment,
    }


def evaluate(case):
    """Return scoped resource and authority findings. No allocation or effect is performed."""
    _fields(case, ["abi", "profile", "resource", "steps"], "case")
    if case["abi"] != "cco.resource.v1" or case["profile"] != "byte-ceiling.v1":
        raise ValueError("unsupported byte-ceiling ABI or profile")
    resource = case["resource"]
    _fields(resource, ["id", "revision", "stage", "unit", "ceiling"], "/resource")
    for name in ("id", "revision", "stage"):
        _text(resource[name], f"/resource/{name}")
    if resource["unit"] != "byte":
        raise ValueError("/resource/unit must be byte")
    _natural(resource["ceiling"], "/resource/ceiling")
    steps = case["steps"]
    if type(steps) is not list or not steps:
        raise ValueError("/steps requires a nonempty array")
    outcomes = [_outcome(step, resource, i) for i, step in enumerate(steps)]
    return {"outcomes": outcomes,
            "final_state": {"resource": resource.copy(), "checks_evaluated": len(outcomes)}}
