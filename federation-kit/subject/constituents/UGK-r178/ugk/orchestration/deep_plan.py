"""Declarative deep-verification plan for the maintained UGK deep surface.

The plan is semantic: it binds the exact subject tree, required leaf identities/commands,
dependency relationships and aggregation rule. Environment-specific budgets and scheduling live in
the derived OrchestrationPolicy and therefore cannot change what counts as deep verification.
"""
from __future__ import annotations
import hashlib
from pathlib import Path
from .canonical import commitment
from .work import GovernedWorkPlan, WorkLeaf

_RUNTIME_EVIDENCE_PREFIXES = (
    "construction/deep_orchestration/runtime/",
    ".ugk-deep/",
)
_EXCLUDE_NAMES = {"__pycache__", ".git", ".pytest_cache"}


def subject_manifest(repo: Path) -> list[dict[str,str]]:
    repo = repo.resolve()
    rows=[]
    for p in sorted(repo.rglob("*")):
        if not p.is_file():
            continue
        rel=p.relative_to(repo).as_posix()
        if any(part in _EXCLUDE_NAMES for part in p.relative_to(repo).parts):
            continue
        if rel.endswith(".pyc"):
            continue
        if any(rel.startswith(prefix) for prefix in _RUNTIME_EVIDENCE_PREFIXES):
            continue
        rows.append({"path":rel,"sha256":hashlib.sha256(p.read_bytes()).hexdigest()})
    return rows


def subject_root(repo: Path) -> str:
    return commitment("UGK.DEEP_VERIFICATION.SUBJECT.v1", subject_manifest(repo))


def build_deep_plan(repo: Path) -> GovernedWorkPlan:
    root=repo.resolve(); sr=subject_root(root)
    leaves:list[WorkLeaf]=[]
    leaves.append(WorkLeaf(
        "release.canonical", "release verifier (live gate suite)",
        ("{python}", "{repo}/verify_release.py"), isolated_repo_copy=True,
    ))

    # Phase 1 remains a bounded atomic court. Phase 2 is an explicit conjunction and is
    # recursively decomposed under COMP-S-01 (AD-77).
    leaves.append(WorkLeaf("cgproj.phase1", "cgproj:phase1 structural validity",
        ("{python}","{repo}/construction/cgproj/phase1_structural_validity_gate.py","{repo}"), isolated_repo_copy=True))
    for cid in ("static","barrier.m2","barrier.a1","barrier.rho","barrier.scale","barrier.scale-al","deleted-canonical"):
        leaves.append(WorkLeaf(f"cgproj.phase2.{cid}",f"cgproj:phase2:{cid}",
            ("{python}","{repo}/construction/cgproj/deep_component.py",f"phase2.{cid}","{repo}"), isolated_repo_copy=True))

    for g in ("phase3_determinism_gate","phase4_fidelity_gate"):
        leaves.append(WorkLeaf(f"cgproj.{g}",f"cgproj:{g}",
            ("{python}",f"{{repo}}/construction/cgproj/{g}.py","{repo}"), isolated_repo_copy=True))

    # Phase 4.5's six semantic conjuncts are independently terminal (AD-79).
    for cid in ("deleted-canonical","deleted-vectors","metadata","execution-barrier","execution-deleted","static"):
        leaves.append(WorkLeaf(f"cgproj.phase45.{cid}",f"cgproj:phase4.5:{cid}",
            ("{python}","{repo}/construction/cgproj/deep_component.py",f"phase45.{cid}","{repo}"), isolated_repo_copy=True))

    for g in ("phase5a_docs_integration_gate","phase5b_explain_gate"):
        leaves.append(WorkLeaf(f"cgproj.{g}",f"cgproj:{g}",
            ("{python}",f"{{repo}}/construction/cgproj/{g}.py","{repo}"), isolated_repo_copy=True))

    # Phase 6 positive closure is also an explicit conjunction. Historical r9 reconciliation
    # and its self-fail negative control remain outside required current-release standing (AD-80).
    for cid in ("prior-sources","canonical","m2","a1","rho","scale","scale-al","law","hygiene"):
        leaves.append(WorkLeaf(f"cgproj.phase6.{cid}",f"cgproj:phase6:{cid}",
            ("{python}","{repo}/construction/cgproj/deep_component.py",f"phase6.{cid}","{repo}"), isolated_repo_copy=True))

    for g in (
        "g1_core_shape_gate", "g1_separation_symmetry_gate", "g2_substrate_naming_gate",
        "g3_adapter_equivalence_gate", "g4a_adapter_generality_gate", "g4b_projection_adapter_gate",
        "g4c_explain_adapter_gate", "category_separation_gate", "g5_execution_adapter_gate",
    ):
        leaves.append(WorkLeaf(f"grbsa.{g}",f"grbsa:{g}",(
            "{python}",f"{{repo}}/tools/grbsa/{g}.py","{repo}")))
    leaves.append(WorkLeaf("grbsa.g6_incremental_selftest","G6 verifier self-test",(
        "{python}","{repo}/tools/grbsa/g6_incremental_gate.py")))
    for t in ("b1_conformance","b2_conformance","b4a_conformance","capability_register_check"):
        leaves.append(WorkLeaf(f"probe.{t}",f"probe:{t}",(
            "{python}",f"{{repo}}/tools/{t}.py")))
    return GovernedWorkPlan(
        plan_id="ugk-maintained-deep-verification-v5",
        subject_root=sr, leaves=tuple(leaves),
    )


def plan_from_dict(d: dict) -> GovernedWorkPlan:
    leaves=tuple(WorkLeaf(
        leaf_id=x["leaf_id"], label=x["label"], argv=tuple(x["argv"]),
        dependencies=tuple(x.get("dependencies",())), required=bool(x.get("required",True)),
        isolated_repo_copy=bool(x.get("isolated_repo_copy",False)),
        not_established_markers=tuple(x.get("not_established_markers",())),
    ) for x in d["leaves"])
    return GovernedWorkPlan(
        plan_id=d["plan_id"], subject_root=d["subject_root"], leaves=leaves,
        aggregation_rule=d.get("aggregation_rule","required-leaves-conjunctive-v1"),
        authority_effect=d.get("authority_effect","NONE_BY_PLAN"),
    )
