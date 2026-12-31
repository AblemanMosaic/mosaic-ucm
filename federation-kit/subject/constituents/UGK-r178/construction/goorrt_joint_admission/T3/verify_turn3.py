#!/usr/bin/env python3
from __future__ import annotations

import ast
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
T3 = Path(__file__).resolve().parent

# Only externally frozen commitments are hard-coded here. All Turn-3 roots are
# recomputed from the candidate under verification and cross-checked against
# the candidate's own generated metadata.
EXPECTED = {
    "baseline_r175": "b5430a200f91efb9c31e4cabb547a6fb30b03db8c32a1743f2b519740725afdc",
    "turn2_candidate": "44995e6e682c8c3f22fc70811062c4552f4d10034f2c5e74d72305416b4724a0",
    "turn2_handoff": "536d19a8f08ef687da8e7cd0910fceffc31e39f371b1731e68365d31a8bb9b9d",
    "grammar": "4c44b08446b2b557e6ade59150b72e922223af4bb5deed8046be83ba9cef4120",
    "interface": "fcabe12c97b1c7afe20f9fac61b983e3e060a9be6c11ea334fe951842fd8e854",
    "turn1_interface": "6d291bcf7307c1c981ff20233c59da173381ebafe7a925b2dcb00d74486bf69d",
}


def _reject_float(v):
    if isinstance(v, bool):
        return
    if isinstance(v, float):
        raise TypeError("float")
    if isinstance(v, dict):
        for x in v.values():
            _reject_float(x)
    elif isinstance(v, (list, tuple)):
        for x in v:
            _reject_float(x)


def commit(domain: str, value) -> str:
    _reject_float(value)
    raw = json.dumps(value, sort_keys=True, ensure_ascii=True).encode("utf-8")
    return hashlib.sha256(domain.encode("utf-8") + b"\0" + raw).hexdigest()


def sha(path: Path | str) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(name: str):
    return json.loads((T3 / name).read_text(encoding="utf-8"))


def check_commit(obj: dict, domain: str) -> str:
    body = dict(obj)
    got = body.pop("commitment", None)
    calc = commit(domain, body)
    assert got == calc, (domain, got, calc)
    return got


def no_contamination() -> None:
    assert not (ROOT / "genesis").exists(), "repo-local genesis contamination"
    for p in ROOT.rglob("*"):
        assert p.name not in {"__pycache__", ".pytest_cache"}, p
        assert p.suffix != ".pyc", p


# ---------------------------------------------------------------------------
# Frozen inputs and release neutrality.
# ---------------------------------------------------------------------------
pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
assert 'version = "0.2.1"' in pyproject
release = (ROOT / "RELEASE.txt").read_text(encoding="utf-8")
assert "r175" in release and "0.2.1" in release

turn2_handoff = json.loads((T3 / "INPUTS/TURN2/TURN3-HANDOFF-CONTRACT.json").read_text(encoding="utf-8"))
assert turn2_handoff["commitment"] == EXPECTED["turn2_handoff"]
assert turn2_handoff["grammar_commitment"] == EXPECTED["grammar"]
assert turn2_handoff["goorrt_ugk_interface_commitment"] == EXPECTED["interface"]
assert turn2_handoff["turn1_interface_freeze_commitment"] == EXPECTED["turn1_interface"]
assert turn2_handoff["fixed_output_authority"] == {
    "authority_effect": "NONE",
    "may_activate": False,
    "may_admit": False,
}

# ---------------------------------------------------------------------------
# Dynamic implementation root and exact court bindings.
# ---------------------------------------------------------------------------
runtime_paths = ["ugk/kernel.py", "ugk/ops.py"] + [
    str(p.relative_to(ROOT)) for p in sorted((ROOT / "ugk/joint_admission").glob("*.py"))
]
surfaces = [{"path": p, "sha256": sha(ROOT / p)} for p in runtime_paths]
implementation_root = commit("UGK.T3.JOINT_ADMISSION_IMPLEMENTATION.v1", {"surfaces": surfaces})

court = load("COURT-IMPLEMENTATION-REGISTRY.json")
court_commitment = check_commit(court, "UGK.T3.COURT_IMPLEMENTATION_REGISTRY.v1")
assert court["baseline_r175_sha256"] == EXPECTED["baseline_r175"]
assert court["turn2_handoff_commitment"] == EXPECTED["turn2_handoff"]
assert court["turn3_implementation_root"] == implementation_root
assert set(court["reserved_unrealized_courts"]) == {
    "PROJECTION_SOUNDNESS_COURT",
    "CALIBRATION_AUDIT_COURT",
    "MODEL_CHECK_REACHABILITY_COURT",
}

binding_text = (ROOT / "ugk/joint_admission/court_bindings.py").read_text(encoding="utf-8")
for c in court["courts"]:
    hashes = [sha(ROOT / p) for p in c["source_paths"]]
    assert hashes == c["source_sha256"], c["court_id"]
    impl = hashes[0] if len(hashes) == 1 else commit(
        "UGK.T3.COURT_IMPLEMENTATION_SET.v1",
        {"paths": c["source_paths"], "sha256": hashes},
    )
    assert impl == c["implementation_commitment"], c["court_id"]
    root = commit(
        "UGK.T3.COURT_BINDING.v1",
        {
            "court_id": c["court_id"],
            "court_version": c["court_version"],
            "implementation_commitment": impl,
        },
    )
    assert root == c["court_root"], c["court_id"]
    prefix = c["court_id"]
    assert f'{prefix}_IMPLEMENTATION_COMMITMENT = "{impl}"' in binding_text
    assert f'{prefix}_ROOT = "{root}"' in binding_text

# ---------------------------------------------------------------------------
# Dynamic synchronization cross-links and protected surface hashes.
# ---------------------------------------------------------------------------
registry = load("TURN3-PROTECTED-SURFACE-REGISTRY.json")
registry_commitment = check_commit(registry, "UGK.T3.PROTECTED_SURFACE_REGISTRY.v1")
assert registry["baseline_r175_sha256"] == EXPECTED["baseline_r175"]
assert registry["turn2_candidate_sha256"] == EXPECTED["turn2_candidate"]
assert registry["turn2_handoff_commitment"] == EXPECTED["turn2_handoff"]
assert registry["turn3_implementation_root"] == implementation_root
for binding in registry["bindings"]:
    for surface in binding["surfaces"]:
        assert sha(ROOT / surface["path"]) == surface["sha256"], (
            binding["obligation_id"],
            surface["path"],
        )

realmap = load("TURN3-REALIZATION-MAP.json")
realmap_commitment = check_commit(realmap, "UGK.T3.REALIZATION_MAP.v1")
assert realmap["turn3_implementation_root"] == implementation_root
assert realmap["court_registry_commitment"] == court_commitment
assert realmap["protected_surface_registry_commitment"] == registry_commitment
assert set(realmap["realized_turn3_courts"]) == {
    "AUTHORITY_FRESHNESS_COURT",
    "EFFECT_COMPOSITION_COURT",
    "JOINT_ADMISSION_COURT",
    "TOCTOU_REVALIDATION_COURT",
}

sync = load("TURN3-SYNC-COURT.json")
sync_commitment = check_commit(sync, "UGK.T3.MODEL_REALIZATION_SYNC_COURT.v1")
assert sync["implementation_root"] == implementation_root
assert sync["protected_surface_registry_commitment"] == registry_commitment
assert sync["realization_map_commitment"] == realmap_commitment
assert sync["court_registry_commitment"] == court_commitment
assert sync["unbound_turn3_obligations"] == []
assert sync["release_sync_effect"] == "NONE"

handoff = load("TURN4-HANDOFF-CONTRACT.json")
handoff_commitment = check_commit(handoff, "UGK.T3.TURN4_HANDOFF_CONTRACT.v1")
assert handoff["baseline_r175_sha256"] == EXPECTED["baseline_r175"]
assert handoff["turn1_interface_freeze_commitment"] == EXPECTED["turn1_interface"]
assert handoff["turn2_candidate_sha256"] == EXPECTED["turn2_candidate"]
assert handoff["turn2_handoff_commitment"] == EXPECTED["turn2_handoff"]
assert handoff["turn3_implementation_root"] == implementation_root
assert handoff["turn3_court_registry_commitment"] == court_commitment
assert handoff["turn3_protected_surface_registry_commitment"] == registry_commitment
assert handoff["no_mint_before_turn4"] is True

court_result = load("TURN3-JOINT-ADMISSION-COURT.json")
court_result_commitment = check_commit(court_result, "UGK.T3.JOINT_ADMISSION_COURT_RESULT.v1")
assert court_result["turn3_implementation_root"] == implementation_root
assert court_result["court_registry_commitment"] == court_commitment
assert court_result["test_vectors"] == 64 and court_result["test_failures"] == 0

# ---------------------------------------------------------------------------
# Static architectural invariants.
# ---------------------------------------------------------------------------
names = {p.name for p in (ROOT / "ugk/joint_admission").glob("*.py")}
assert "ledger.py" not in names and "store.py" not in names

ops_text = (ROOT / "ugk/ops.py").read_text(encoding="utf-8")
kernel_text = (ROOT / "ugk/kernel.py").read_text(encoding="utf-8")
for name in (
    "semantic_transition_record",
    "authority_grant_record",
    "authority_defeater_record",
    "authority_petition_record",
):
    assert name in ops_text
assert "_validate_governed_execution_seal" in kernel_text
assert "governed_execution_seal" in kernel_text

composition_text = (ROOT / "ugk/joint_admission/composition.py").read_text(encoding="utf-8")
assert "recognized_court_implementation" not in composition_text
assert "caller-supplied-court-result" in composition_text

adjudicator_text = (ROOT / "ugk/joint_admission/adjudicator.py").read_text(encoding="utf-8")
assert "court_version_roots:" not in adjudicator_text
assert "realized_court_roots()" in adjudicator_text
adjudicator_ast = ast.parse(adjudicator_text)
adjudicate_fn = next(n for n in adjudicator_ast.body if isinstance(n, ast.FunctionDef) and n.name == "adjudicate")
adjudicate_args = {a.arg for a in adjudicate_fn.args.args + adjudicate_fn.args.kwonlyargs}
assert "finding" not in adjudicate_args and "proposal" not in adjudicate_args
assert "court_version_roots" not in adjudicate_args

projection_text = (ROOT / "ugk/joint_admission/projections.py").read_text(encoding="utf-8")
assert "from ugk.core.esa import run_selfcheck" in projection_text
assert "from ugk.core.srsa import srsa_vector" in projection_text
assert "verify_frontier(frontier)" in projection_text
assert "verify_decision(decision)" in projection_text

runtime_text = (ROOT / "ugk/joint_admission/runtime.py").read_text(encoding="utf-8")
assert "verify_decision(decision)" in runtime_text
assert "effect_success_epistemic_standing" in runtime_text

semantic_ops_text = (ROOT / "ugk/joint_admission/ops.py").read_text(encoding="utf-8")
assert "transition_record" not in re.search(
    r"def record_semantic_transition\((.*?)\)\s*->",
    semantic_ops_text,
    re.S,
).group(1)
assert "source_finding_root" in semantic_ops_text
assert "semantic_epoch_root" in semantic_ops_text

bridge_text = (ROOT / "ugk/joint_admission/bridge.py").read_text(encoding="utf-8")
for required in (
    "verify_transition_proposal",
    "standing_root",
    "finding_root",
    "frontier_root",
):
    assert required in bridge_text

verification_text = (ROOT / "ugk/joint_admission/verification.py").read_text(encoding="utf-8")
for required in (
    "verify_epistemic",
    "verify_authority",
    "verify_frontier",
    "verify_classified_effect",
    "verify_decision",
):
    assert required in verification_text

# ---------------------------------------------------------------------------
# Hygiene and behavioral court. The verifier itself writes nothing into the
# candidate tree; all subprocess output stays in memory.
# ---------------------------------------------------------------------------
no_contamination()
env = dict(os.environ)
env["PYTHONDONTWRITEBYTECODE"] = "1"
env["PYTHONPATH"] = str(ROOT)
r = subprocess.run(
    [sys.executable, str(T3 / "test_turn3_joint.py")],
    cwd=ROOT,
    env=env,
    text=True,
    capture_output=True,
)
combined = r.stdout + r.stderr
assert r.returncode == 0, (r.returncode, combined[-8000:])
assert "Ran 64 tests" in combined and "\nOK" in combined, combined[-8000:]
no_contamination()

# Closed candidate file inventory (self-excluded to avoid self-reference).
inventory_path = T3 / "FILE-INVENTORY.json"
if inventory_path.exists():
    inventory = json.loads(inventory_path.read_text(encoding="utf-8"))
    inventory_commitment = check_commit(inventory, "UGK.T3.FILE_INVENTORY.v1")
    assert inventory.get("excluded_paths") == ["construction/goorrt_joint_admission/T3/FILE-INVENTORY.json"]
    actual = []
    excluded = set(inventory["excluded_paths"])
    for p in sorted(ROOT.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(ROOT).as_posix()
        if rel in excluded:
            continue
        actual.append({"path": rel, "sha256": sha(p), "bytes": p.stat().st_size})
    assert actual == inventory["files"], "closed file inventory mismatch"
else:
    inventory_commitment = None

print(json.dumps({
    "pass": True,
    "implementation_root": implementation_root,
    "tests": "64/64",
    "court_registry_commitment": court_commitment,
    "protected_registry_commitment": registry_commitment,
    "realization_map_commitment": realmap_commitment,
    "sync_commitment": sync_commitment,
    "court_result_commitment": court_result_commitment,
    "turn4_handoff_commitment": handoff_commitment,
    "file_inventory_commitment": inventory_commitment,
    "release_effect": "NONE",
    "standing": "TURN3_REFERENCE_INTEGRATION_ONLY",
}, sort_keys=True))
