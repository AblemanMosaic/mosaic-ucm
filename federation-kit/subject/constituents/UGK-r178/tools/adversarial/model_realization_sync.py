#!/usr/bin/env python3
"""Machine-checkable C0 model ↔ adversarial-grade realization binding verifier.

The current protected-surface verifier follows the r178 onboarding-hardening carry-forward so release certification can run it against
an extracted archive.  The registry is content-addressed and every protected surface
is checked by exact SHA-256.  Any unadjudicated protected drift is therefore a refusal,
not a warning.
"""
from __future__ import annotations
import argparse, hashlib, json
from pathlib import Path

DEFAULT_REL = Path("construction/adversarial_grade/T16/PROTECTED-SURFACE-REGISTRY.json")
C0_MODEL_REL = Path("construction/adversarial_grade/C0/model/GOVERNED-MODEL-CANDIDATE.json")
C0_TRACE_REL = Path("construction/adversarial_grade/C0/MODEL-REALIZATION-TRACEABILITY.json")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canon(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def verify(root: Path, registry: Path):
    failures = []
    try:
        d = json.loads(registry.read_text(encoding="utf-8"))
    except Exception as exc:
        return False, ["registry_unreadable:%s" % type(exc).__name__], {}
    commitment = d.get("registry_commitment")
    body = dict(d); body.pop("registry_commitment", None)
    if hashlib.sha256(canon(body)).hexdigest() != commitment:
        failures.append("registry_commitment_mismatch")
    try:
        model = json.loads((root / C0_MODEL_REL).read_text(encoding="utf-8"))
        trace = json.loads((root / C0_TRACE_REL).read_text(encoding="utf-8"))
    except Exception as exc:
        return False, failures + ["c0_model_or_trace_unreadable:%s" % type(exc).__name__], d
    if d.get("c0_model_commitment") != model.get("model_commitment"):
        failures.append("c0_model_commitment_mismatch")
    expected = {x["invariant_id"] for x in trace["mappings"]}
    actual = {x["invariant_id"] for x in d.get("bindings", [])}
    if actual != expected:
        failures.append("model_binding_set_mismatch")
    reverse = {}
    for b in d.get("bindings", []):
        if not b.get("surfaces"):
            failures.append("empty_surfaces:" + b.get("invariant_id", "?"))
        for s in b.get("surfaces", []):
            reverse.setdefault(s, set()).add(b["invariant_id"])
    hashes = d.get("protected_surface_sha256", {})
    if set(reverse) != set(hashes):
        failures.append("protected_surface_reverse_map_mismatch")
    for rel, expected_hash in hashes.items():
        p = root / rel
        if not p.is_file():
            failures.append("missing_surface:" + rel)
        elif sha(p) != expected_hash:
            failures.append("surface_hash_mismatch:" + rel)
    return (not failures), failures, d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(Path(__file__).resolve().parents[2]))
    ap.add_argument("--registry", default=None)
    args = ap.parse_args()
    root = Path(args.root).resolve()
    registry = Path(args.registry).resolve() if args.registry else root / DEFAULT_REL
    ok, failures, d = verify(root, registry)
    print(json.dumps({
        "pass": ok,
        "failures": failures,
        "registry_commitment": d.get("registry_commitment"),
        "claim": d.get("claim_disposition"),
        "release_enforced": bool(d.get("release_enforced")),
        "registry": str(registry.relative_to(root)) if registry.is_relative_to(root) else str(registry),
    }, indent=2, sort_keys=True))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
