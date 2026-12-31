from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "program" / "tss-r039"
BOUNDARY = {"standing": "INFORMATION_ONLY", "authority_effect": "NONE",
            "real_a5": False, "g0": "CLOSED"}
CASES = {
    "CONTRACT": ("ebfbb7eea3ac9f5e9096b54cddf70c38d9409172c26b08d556141a19079340ea", "tests.test_temporal_state.TemporalStateTests.test_contract_separates_cm1_cm2_owners_and_lowering"),
    "CONDITIONAL_WRITE": ("099576472832cae5890e62d4491ef8e7f9ca78bdce8d2f74bb7c9830f6b9fbb9", "tests.test_temporal_state.TemporalStateTests.test_absence_predicate_detects_phantom"),
    "TEMPORAL_DIMENSIONS": ("b260ba54a46b6d42e8be9c5d25103c5c58cbfc1cb55da3c5936e20135e04c8f0", "tests.test_temporal_state.TemporalStateTests.test_archive_base_suffix_correction_and_horizon"),
    "CAUSAL_CUTS": ("2b7e1344a011e34c25dc177dc2c3e35c11e54fa42fb9ccdf513a420a881461eb", "tests.test_temporal_state.TemporalStateTests.test_causal_cut_rejects_denominator_shrink"),
    "REPLAY_EVOLUTION": ("83836813aa6c53f1042bac6da4280e13e330dbb094628a906a023c1198389623", "tests.test_temporal_state.TemporalStateTests.test_history_tamper_and_missing_reader_refuse"),
    "RETENTION_HORIZON": ("8deb2a6e3d5402a553ab4fdf1874eace6168e9dff738e5f7a633a1d628195376", "tests.test_temporal_state.TemporalStateTests.test_archive_base_suffix_correction_and_horizon"),
    "PIPPI_COURTHOUSE_DEMO": ("f9037ed162e7858f2f08464406d2a0e8a8a038e5da676b39a3b435877d81e855", "tests.test_temporal_state.TemporalStateTests.test_withdrawal_race_keeps_late_result_but_does_not_admit_it"),
    "TRANSACTIONAL_DEMO": ("935bebd05ae0bac8c85f9c59ab0961139d47dcea89e0e0d142eea42661007dcb", "tests.test_temporal_state.TemporalStateTests.test_transactional_concurrency_and_interrupted_delivery"),
    "ARCHIVE_DEMO": ("2a2ef94a6c64aae1894f23d719cec10e3ac2848e838165aba20171d4039efc4a", "tests.test_temporal_state.TemporalStateTests.test_three_realizations_pass_fixed_matrix"),
    "SURFACE_AND_OPERATOR_CLOSURE": ("4f48e6473853bf4ff2648720ec306d489eb3305938f1a775bce867dc78592235", "tests.test_temporal_state.TemporalStateTests.test_public_abi_profile_atlas_and_pippi_context_converge"),
}
SOURCES = (
    "src/ucm/temporal_state.py", "src/ucm/system.py", "src/ucm/capabilities.py",
    "src/ucm/cli.py", "src/ucm/profiles.py", "src/ucm/amcas_parity.py",
    "src/ucm/pippi_adaptive.py", "src/ucm/pippi_constitution.py",
    "tests/test_temporal_state.py", "tools/build_tss_r039_assets.py",
    "tools/build_tss_r039_program.py", "docs/TEMPORAL-STATE-SYSTEMS.md",
    "spec/TEMPORAL-STATE-CONTRACT.json", "spec/TEMPORAL-STATE-IR.json",
    "examples/temporal-state-systems/DEMONSTRATION-SUITE.json",
)


def canonical(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode()


def seal(body: dict, field: str) -> dict:
    return {**body, field: hashlib.sha256(canonical(body)).hexdigest()}


def records() -> dict[Path, bytes]:
    rows = []
    for relative in SOURCES:
        raw = (ROOT / relative).read_bytes()
        rows.append({"path": relative, "sha256": hashlib.sha256(raw).hexdigest(),
                     "bytes": len(raw)})
    denominator = seal({"schema": "mosaic.ucm.tss-r039-source-denominator.v0.1",
        "members": rows, "member_count": len(rows), **BOUNDARY}, "source_denominator_root")
    work = [seal({"schema": "mosaic.ucm.tss-r039-work-selection.v0.1",
        "acceptance_case_id": case_id, "acceptance_case_root": value[0],
        "direct_closure_check_id": value[1], "work_class": "DIRECT",
        "shared_infrastructure_block_root": None, **BOUNDARY}, "work_selection_root")
        for case_id, value in sorted(CASES.items())]
    inventory = seal({"schema": "mosaic.ucm.tss-r039-work-inventory.v0.1",
        "work_selections": work, "work_selection_count": len(work),
        "source_denominator_root": denominator["source_denominator_root"], **BOUNDARY},
        "work_inventory_root")
    program = seal({"schema": "mosaic.ucm.tss-r039-program.v0.1",
        "version": "v0.1", "engineering_revision": "r039",
        "pippi_turn_opening_root": "c1e34137f1323e8991d10fac7f01fa3f0f0c9ba8a1472b10c22c0b6e1e7b5686",
        "predecessor_engineering_revision": "r038",
        "source_denominator_root": denominator["source_denominator_root"],
        "work_inventory_root": inventory["work_inventory_root"],
        "acceptance_case_count": len(CASES), "realization_count": 3,
        "fixed_matrix_cell_count": 45, "operator_tier1_status": "NOT_RUN_BY_BUILDER",
        **BOUNDARY}, "program_root")
    return {OUT / "SOURCE-DENOMINATOR.json": canonical(denominator) + b"\n",
            OUT / "WORK-INVENTORY.json": canonical(inventory) + b"\n",
            OUT / "PROGRAM.json": canonical(program) + b"\n"}


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--check", action="store_true")
    args = parser.parse_args(); expected = records(); stale = []
    for path, raw in expected.items():
        if args.check:
            if not path.is_file() or path.read_bytes() != raw: stale.append(str(path))
        else:
            path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(raw)
    if stale: raise SystemExit("TSS_PROGRAM_STALE:" + ",".join(stale))
    return 0


if __name__ == "__main__": raise SystemExit(main())
