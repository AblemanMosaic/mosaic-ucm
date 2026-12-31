#!/usr/bin/env python3
"""Read-only parity check for current generated interface contracts."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(1, str(ROOT / "tools"))

from uclop.canonical import canonical_bytes
from ucm.governance import abi_stability_table
from ucm.amcas_parity import (build_amcas_registry, build_ucm_coverage_registry,
                              run_amcas_ucm_parity)
from ucm.profiles import profile_registry, validate_profile_selection
from ucm.system import BOUNDARY
from ucm.practice_registry import build_practice_registry
import build_maturity_evolution_assets
import build_pippi_adaptive_contracts
import build_pippi_pack_contracts


def expected_records() -> dict[Path, bytes]:
    records: dict[Path, bytes] = {
        ROOT / "spec" / "ABI-STABILITY.json": canonical_bytes(abi_stability_table()) + b"\n",
        ROOT / "spec" / "PIPPI-CONSTITUTIONAL-PRACTICE-REGISTRY.json":
            canonical_bytes(build_practice_registry()) + b"\n",
    }
    profiles = profile_registry()
    records[ROOT / "spec" / "product-profiles" / "PROFILE-REGISTRY.json"] = canonical_bytes(profiles) + b"\n"
    for profile in profiles["profiles"]:
        selection = validate_profile_selection({
            "schema": "mosaic.ucm.product-profile-selection.v0.1",
            "profile_id": profile["profile_id"],
            "capability_registry_root": profiles["capability_registry_root"],
        })
        records[ROOT / "spec" / "product-profiles" / f"{profile['profile_id']}-PROFILE.json"] = canonical_bytes(selection) + b"\n"
    for path, value in build_pippi_adaptive_contracts.records().items():
        records[path] = ((value.rstrip("\n").encode("utf-8") if isinstance(value, str)
                          else canonical_bytes(value)) + b"\n")
    records.update(build_pippi_pack_contracts.records())
    records.update(build_maturity_evolution_assets.active_interface_records())
    amcas = build_amcas_registry()
    coverage = build_ucm_coverage_registry(amcas)
    parity = run_amcas_ucm_parity(amcas, coverage)
    records[ROOT / "spec" / "amcas-baseline" / "AMCAS-ELEMENT-REGISTRY.json"] = canonical_bytes(amcas)
    records[ROOT / "spec" / "amcas-baseline" / "UCM-COVERAGE-REGISTRY.json"] = canonical_bytes(coverage)
    contract = {
        "schema": "mosaic.ucm.amcas-parity-contract.v0.1",
        "amcas_registry_root": amcas["registry_root"],
        "coverage_root": coverage["coverage_root"],
        "fixed_denominator": parity["fixed_denominator"],
        "allowed_coverage_statuses": ["APPLICATION_ADAPTER_REQUIRED", "IMPLEMENTED", "PARTIAL", "UNIMPLEMENTED"],
        "unimplemented_refuses": True, "declared_gaps_remain_visible": True, **BOUNDARY}
    records[ROOT / "spec" / "amcas-baseline" / "AMCAS-UCM-PARITY-CONTRACT.json"] = canonical_bytes(contract)
    for row in amcas["elements"]:
        records[ROOT / "spec" / "amcas-baseline" / "elements" / f"{row['element_id']}.json"] = canonical_bytes(row)
    records[ROOT / "integration" / "amcas-parity" / "AMCAS-UCM-PARITY-RESULT.json"] = canonical_bytes(parity)
    return records


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true",
                        help="Write the active generated records before checking them.")
    args = parser.parse_args()
    mismatches = []
    for path, expected in sorted(expected_records().items(), key=lambda item: item[0].as_posix()):
        if args.write:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(expected)
        if not path.is_file() or path.read_bytes() != expected:
            mismatches.append(path.relative_to(ROOT).as_posix())
    result = {
        "schema": "mosaic.ucm.active-generated-contract-parity.v0.1",
        "status": "PASS" if not mismatches else "REFUSED",
        "checked_records": len(expected_records()),
        "mismatches": mismatches,
        "mode": "WRITE_THEN_CHECK" if args.write else "CHECK_READ_ONLY",
        "frozen_history_excluded": True,
        "frozen_exclusion_roots": ["historical", "review", "program"],
        "standing": "INFORMATION_ONLY",
        "authority_effect": "NONE",
        "real_a5": False,
        "g0": "CLOSED",
    }
    print(json.dumps(result, sort_keys=True))
    return 0 if not mismatches else 3


if __name__ == "__main__":
    raise SystemExit(main())
