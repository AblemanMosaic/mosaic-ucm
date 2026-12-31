#!/usr/bin/env python3
"""Turn-3 ESA/ESR semantic namespace collision court.

Canonical rule:
  ESA = Epistemic Situational Awareness (a governed epistemic property / axis).
  ESR = Evidence Specification Registry (a capability/evidence catalog).

Historical Evidence Specification Architecture identifiers/imports remain resolver-only
aliases and MUST canonicalize to ESR.  They are not a second canonical namespace.
"""
from __future__ import annotations
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def run() -> dict:
    failures: list[str] = []
    from ugk.cgp import esr
    from ugk.cgp import esa as historical_esa_registry_alias
    from ugk.core.srsa import AXIS_DESCRIPTIONS

    ids = esr.registry_cap_ids()
    if not ids or any(not x.startswith("CGP-ESR-") for x in ids):
        failures.append("canonical_registry_emits_non_esr_identifier")
    if len(ids) != len(set(ids)):
        failures.append("canonical_esr_identifiers_not_unique")

    hist = esr.historical_esa_alias_map()
    if len(hist) != len(ids) or set(hist.values()) != set(ids):
        failures.append("historical_cgp_esa_alias_map_not_bijective")
    if any(not k.startswith("CGP-ESA-") for k in hist):
        failures.append("historical_alias_shape_invalid")

    # Every canonical ID must resolve identically through both historical forms.
    legacy = esr.legacy_map()
    for bare, canonical in legacy.items():
        old_prefixed = canonical.replace("CGP-ESR-", "CGP-ESA-", 1)
        if esr.canonicalize_cap_id(old_prefixed) != canonical:
            failures.append("historical_prefixed_alias_resolution_failed:" + old_prefixed)
            break
        if esr.canonicalize_cap_id(bare) != canonical:
            failures.append("historical_bare_alias_resolution_failed:" + bare)
            break
        if historical_esa_registry_alias.canonicalize_cap_id(old_prefixed) != canonical:
            failures.append("historical_module_alias_resolution_failed:" + old_prefixed)
            break

    # The old import surface must expose the canonical registry, not maintain a second universe.
    if historical_esa_registry_alias.REGISTRY is not esr.REGISTRY:
        failures.append("historical_module_maintains_second_registry_object")

    esa_desc = AXIS_DESCRIPTIONS.get("ESA", "")
    if "Epistemic SA" not in esa_desc and "Epistemic Situational Awareness" not in esa_desc:
        failures.append("srsa_esa_axis_not_epistemic")

    core_esa = (ROOT / "ugk/core/esa.py").read_text(encoding="utf-8")
    if "Epistemic Situational Awareness" not in core_esa:
        failures.append("core_esa_not_explicitly_epistemic")
    if "Evidence Specification Architecture" in core_esa:
        failures.append("core_esa_contains_registry_collision_term")

    # Runtime canonical surfaces must not use historical CGP-ESA IDs except resolver code.
    forbidden = []
    allowed_parts = {Path("ugk/cgp/esa/__init__.py"), Path("ugk/cgp/esa/registry.py"), Path("ugk/cgp/esr/__init__.py")}
    for p in sorted((ROOT / "ugk").rglob("*.py")):
        rel = p.relative_to(ROOT)
        if rel in allowed_parts:
            continue
        text = p.read_text(encoding="utf-8")
        if "CGP-ESA-" in text or "Evidence Specification Architecture" in text:
            forbidden.append(rel.as_posix())
    if forbidden:
        failures.append("historical_esa_registry_term_on_active_runtime_surface:" + ",".join(forbidden))

    return {
        "schema": "ugk.semantic-namespace.esa-esr-court.v1",
        "pass": not failures,
        "failures": failures,
        "canonical": {
            "ESA": {"meaning": "Epistemic Situational Awareness", "kind": "governed_control_property"},
            "ESR": {"meaning": "Evidence Specification Registry", "kind": "capability_evidence_registry"},
        },
        "historical": {
            "Evidence Specification Architecture": "resolver_only",
            "CGP-ESA-*": "resolves_to_CGP-ESR-*",
            "ugk.cgp.esa": "compatibility_import_to_ugk.cgp.esr",
        },
        "registry_population": len(ids),
        "alias_population": len(hist),
        "claim": "ESA property is not established merely by ESR entries or ESR evidence execution",
    }


def main() -> int:
    out = run(); print(json.dumps(out, indent=2, sort_keys=True)); return 0 if out["pass"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
