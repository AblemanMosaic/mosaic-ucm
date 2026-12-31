"""Edition-pinned discovery, evaluation, and replay of CCO resource reference cases."""
import json
from pathlib import Path

from resources import byte_ceiling, custody
from verify import baseline, canonical, check_sources, digest, read_json, require


ABI = "cco.resource.v1"
MODULES = {"byte-ceiling.v1": byte_ceiling, "versioned-output.v1": custody}


def json_digest(value):
    return digest(canonical(value).encode("utf-8"))


def profile_record(root, profile, spec, closure, model_keys):
    model_bindings = set(spec["projections"])
    for role in ("goml", "gsol"):
        model_bindings.update(spec[role][key] for key in ("bridge", "source_claim"))
    require(model_bindings <= model_keys, "resource profile names an unknown ontology object")
    implementation = "resources/" + MODULES[profile].__name__.split(".")[-1] + ".py"
    files = (spec["input_schema"], spec["output_schema"], implementation, "cco_resources.py", "verify.py")
    parts = {path: digest((root / path).read_bytes()) for path in files}
    record = dict(spec, profile=profile, abi=ABI, closure_sha256=closure, constituents=parts)
    return dict(record, profile_sha256=json_digest(record))


def _context(root, profile):
    require(isinstance(profile, str) and profile in MODULES, "unknown resource profile")
    closure, model_keys = baseline(root)
    spec = read_json(root / "resources/profiles.json")[profile]
    record = profile_record(root, profile, spec, closure, model_keys)
    release = read_json(root / "resources/release.json")
    require(closure == release["closure_sha256"] and
            record["profile_sha256"] == release["profiles"][profile], "resource profile digest mismatch")
    return record


def profiles(root):
    return {"abi": ABI, "profiles": [_context(root, name) for name in sorted(MODULES)]}


def evaluate(root, case):
    require(isinstance(case, dict) and case.get("abi") == ABI, "expected a cco.resource.v1 case")
    profile = case.get("profile")
    record = _context(root, profile)
    value = MODULES[profile].evaluate(case)
    return {"abi": ABI, "profile": profile, "profile_sha256": record["profile_sha256"],
            "closure_sha256": record["closure_sha256"], "case_sha256": json_digest(case),
            "standing": "INFORMATION_ONLY", "authority_effect": "NONE",
            "mode": "REFERENCE_EVALUATION", **value}


def cases(root):
    rows = read_json(root / "resources/release.json")["cases"]
    return {"abi": ABI, "cases": [dict(id=key, **row) for key, row in sorted(rows.items())]}


def replay(root, name):
    rows = read_json(root / "resources/release.json")["cases"]
    require(name in rows, f"unknown resource case {name!r}")
    case = read_json(root / "resources/cases" / (name + ".json"))
    row = rows[name]
    require(json_digest(case) == row["case_sha256"] and case["profile"] == row["profile"],
            f"case differs from frozen input: {name}")
    result = evaluate(root, case)
    require(json_digest(result) == row["result_sha256"], f"resource result differs from frozen replay: {name}")
    return result


def check_compiler_anchors(root, directory):
    raw = (root / "resources/compiler-anchors.json").read_bytes()
    release = read_json(root / "resources/release.json")
    require(digest(raw) == release["compiler_anchors_sha256"], "compiler anchor catalog digest mismatch")
    anchors = json.loads(raw)
    matched = check_sources(Path(directory), anchors["catalog"], anchors["observations"], ("T4", "T6"))
    return {"abi": ABI, "check": "original_compiler_anchors", "status": "PASS",
            "archives": len(anchors["catalog"]), "members": sum(len(s["members"]) for s in anchors["catalog"].values()),
            "coordinates_matched": matched, "originals": anchors["coverage"], "reexecuted_compiler_cases": 0,
            "authority_effect": "NONE"}
