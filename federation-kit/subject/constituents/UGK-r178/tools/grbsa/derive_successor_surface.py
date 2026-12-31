#!/usr/bin/env python3
"""Derive the r176->r177 continuity surface from governed A30+A31 basis artifacts.

This is release/freeze tooling, not an authority source.  It prevents the terminal
Proof-Model-B B4 declaration from silently under-enumerating paths already bound by
the governed Amendment-30 activation and Amendment-31 correspondence artifacts.
"""
from __future__ import annotations
import argparse, hashlib, json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LINK = "r176->r177"
BASIS = [
    "construction/legitimacy/ACTIVATION/ADMISSION/ACTIVATION-CONTINUITY-DECLARATION.json",
    "construction/legitimacy/ACTIVATION/PROTECTED-SURFACE-REGISTRY.json",
    "construction/pedagogy_publish_closure/PARENT-PEDAGOGY-REBIND-REGISTRY.json",
    "construction/composition_sync/PROTECTED-SURFACE-REGISTRY.json",
    "construction/pedagogy_publish_closure/PROTECTED-SURFACE-REGISTRY.json",
]
SCHEMA = "ugk.grbsa.successor-surface-derivation.v1"
ALGORITHM = "GOVERNED_A30_A31_UGK_UNION_V2_MODEL_COMPLETE_COMMITMENT_SUBSTRATE"

def _canon(v):
    return json.dumps(v, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()

def _walk_paths(obj, out: set[str]):
    if isinstance(obj, dict):
        p = obj.get("path")
        if isinstance(p, str) and p.startswith("ugk/"):
            out.add(p)
        for v in obj.values():
            _walk_paths(v, out)
    elif isinstance(obj, list):
        for v in obj:
            _walk_paths(v, out)

def derive(root: Path = ROOT):
    paths: set[str] = set()
    for i, rel in enumerate(BASIS):
        d = json.loads((root / rel).read_text())
        if i == 0:  # A30 continuity declaration carries explicit B4 arrays.
            for k in ("substrate_surface", "verification_surface", "codex_surface"):
                for p in d.get(k, []):
                    if isinstance(p, str) and p.startswith("ugk/"):
                        paths.add(p)
        _walk_paths(d, paths)
    substrate = sorted(p for p in paths if not p.startswith("ugk/conformance/") and not p.startswith("ugk/codex/"))
    verification = sorted(p for p in paths if p.startswith("ugk/conformance/"))
    codex = sorted(p for p in paths if p.startswith("ugk/codex/"))
    body = {
        "schema": SCHEMA,
        "algorithm": ALGORITHM,
        "basis": BASIS,
        "classification": {
            "verification": "ugk/conformance/*",
            "codex": "ugk/codex/*",
            "substrate": "all other ugk/*",
        },
        "substrate_surface": substrate,
        "verification_surface": verification,
        "codex_surface": codex,
    }
    body["surface_root"] = hashlib.sha256(b"UGK.SUCCESSOR_SURFACE.DERIVATION.v1\0" + _canon(body)).hexdigest()
    body["counts"] = {"substrate": len(substrate), "verification": len(verification), "codex": len(codex), "total": len(paths)}
    return body

def compare(root: Path = ROOT):
    expected = derive(root)
    reg = json.loads((root / "tools/grbsa/continuity_surfaces.json").read_text())
    spec = reg.get("links", {}).get(LINK, {})
    failures = []
    for k in ("substrate_surface", "verification_surface", "codex_surface"):
        if spec.get(k) != expected[k]:
            failures.append(k + "_MISMATCH")
    if spec.get("surface_basis") != BASIS:
        failures.append("SURFACE_BASIS_MISMATCH")
    meta = spec.get("surface_derivation", {})
    if meta.get("schema") != SCHEMA or meta.get("algorithm") != ALGORITHM or meta.get("surface_root") != expected["surface_root"] or meta.get("counts") != expected["counts"]:
        failures.append("SURFACE_DERIVATION_METADATA_MISMATCH")
    return not failures, failures, expected

def write(root: Path = ROOT):
    expected = derive(root)
    p = root / "tools/grbsa/continuity_surfaces.json"
    reg = json.loads(p.read_text())
    spec = reg["links"][LINK]
    for k in ("substrate_surface", "verification_surface", "codex_surface"):
        spec[k] = expected[k]
    spec["surface_basis"] = BASIS
    spec["observed_diff_confinement"] = "REQUIRED_EXTERNAL_EXACT_BYTES"
    spec["observed_diff_tool"] = "tools/grbsa/observed_successor_diff.py"
    spec["surface_declaration_status"] = "REGENERATED_FROM_MODEL_COMPLETE_GOVERNED_A30_A31_UNION_R177_F1_GEN4"
    spec["surface_derivation"] = {
        "schema": SCHEMA,
        "algorithm": ALGORITHM,
        "tool": "tools/grbsa/derive_successor_surface.py",
        "surface_root": expected["surface_root"],
        "counts": expected["counts"],
        "external_finding": "R177-F1-GEN4-B4-CLOSED",
        "observed_diff_confinement": "REQUIRED_EXTERNAL_EXACT_BYTES",
        "observed_diff_tool": "tools/grbsa/observed_successor_diff.py",
    }
    spec["proof_status"] = "PENDING_EXTERNAL_RERUN_AFTER_R177_F2_ORDERED_AMENDMENT_CHAIN_REPAIR"
    spec["rationale"] = (
        "Governor identity remains frozen at r177 / v0.2.0. B4 is closed on the model-complete 89-path governed A30+A31 intent surface. Independent exact-byte Proof Model B then exposed R177-F2 at B1-amend: the physical archive link spans records 30 and 31, so generation 4 carries an ordered two-sublink amendment_chain and requires both one-record admissions to compose to the live r177 frame. Governed intent remains distinct from observed bytes: exact r176->r177 observed-diff confinement and full Proof Model B must both be established externally on the exact generation-4 candidate before mint. The terminal archive digest remains external/non-self-embedded."
    )
    p.write_text(json.dumps(reg, indent=2, sort_keys=True) + "\n")
    return expected

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if a.write:
        d = write(ROOT); ok=True; failures=[]
    else:
        ok, failures, d = compare(ROOT)
    out = {"pass": ok, "failures": failures, **{k:d[k] for k in ("schema","algorithm","basis","counts","surface_root")}}
    print(json.dumps(out, indent=2, sort_keys=True) if a.json or True else out)
    return 0 if ok else 1
if __name__ == "__main__":
    raise SystemExit(main())
