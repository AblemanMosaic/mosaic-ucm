"""Governed work-plan, leaf-evidence and pure bundle-verification model for COMP-S-01."""
from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Iterable
from .canonical import commitment

AGGREGATION_RULE_ID = "required-leaves-conjunctive-v1"


class SemanticDisposition(str, Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    REFUSE = "REFUSE"
    NOT_ESTABLISHED = "NOT_ESTABLISHED"
    HOLD_RESOURCE_ENVELOPE = "HOLD_RESOURCE_ENVELOPE"


_TERMINAL = {
    SemanticDisposition.PASS,
    SemanticDisposition.FAIL,
    SemanticDisposition.REFUSE,
    SemanticDisposition.NOT_ESTABLISHED,
}


@dataclass(frozen=True)
class WorkLeaf:
    leaf_id: str
    label: str
    argv: tuple[str, ...]
    dependencies: tuple[str, ...] = ()
    required: bool = True
    isolated_repo_copy: bool = False
    not_established_markers: tuple[str, ...] = ()

    def semantic_dict(self) -> dict[str, Any]:
        return {
            "leaf_id": self.leaf_id,
            "label": self.label,
            "argv": list(self.argv),
            "dependencies": list(self.dependencies),
            "required": self.required,
            "isolated_repo_copy": self.isolated_repo_copy,
            "not_established_markers": list(self.not_established_markers),
        }

    @property
    def leaf_root(self) -> str:
        return commitment("UGK.WORK_LEAF.v1", self.semantic_dict())


@dataclass(frozen=True)
class GovernedWorkPlan:
    plan_id: str
    subject_root: str
    leaves: tuple[WorkLeaf, ...]
    aggregation_rule: str = AGGREGATION_RULE_ID
    authority_effect: str = "NONE_BY_PLAN"

    def __post_init__(self):
        ids = [x.leaf_id for x in self.leaves]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate leaf_id in work plan")
        known = set(ids)
        for leaf in self.leaves:
            unknown = set(leaf.dependencies) - known
            if unknown:
                raise ValueError(f"{leaf.leaf_id}: unknown dependencies {sorted(unknown)}")
            if leaf.leaf_id in leaf.dependencies:
                raise ValueError(f"{leaf.leaf_id}: self dependency")
        # Deterministic DAG check.
        visiting: set[str] = set(); done: set[str] = set(); by = {x.leaf_id:x for x in self.leaves}
        def visit(i: str):
            if i in done: return
            if i in visiting: raise ValueError("work-plan dependency cycle")
            visiting.add(i)
            for d in by[i].dependencies: visit(d)
            visiting.remove(i); done.add(i)
        for i in sorted(known): visit(i)
        if self.aggregation_rule != AGGREGATION_RULE_ID:
            raise ValueError("unsupported aggregation rule")

    def as_dict(self) -> dict[str, Any]:
        body = {
            "plan_id": self.plan_id,
            "subject_root": self.subject_root,
            "aggregation_rule": self.aggregation_rule,
            "authority_effect": self.authority_effect,
            "leaves": [x.semantic_dict() for x in sorted(self.leaves, key=lambda x: x.leaf_id)],
        }
        body["plan_root"] = commitment("UGK.GOVERNED_WORK_PLAN.v1", body)
        return body

    @property
    def plan_root(self) -> str:
        return self.as_dict()["plan_root"]

    def leaf_map(self) -> dict[str, WorkLeaf]:
        return {x.leaf_id:x for x in self.leaves}


@dataclass(frozen=True)
class LeafEvidence:
    leaf_id: str
    leaf_root: str
    plan_root: str
    subject_root: str
    disposition: SemanticDisposition
    exit_code: int | None
    stdout_sha256: str
    stderr_sha256: str
    environment_profile_root: str
    orchestration_policy_root: str
    provider_id: str
    dependency_evidence_roots: tuple[tuple[str, str], ...] = ()

    @property
    def terminal(self) -> bool:
        return self.disposition in _TERMINAL

    def as_dict(self) -> dict[str, Any]:
        body = {
            "leaf_id": self.leaf_id,
            "leaf_root": self.leaf_root,
            "plan_root": self.plan_root,
            "subject_root": self.subject_root,
            "disposition": self.disposition.value,
            "exit_code": self.exit_code,
            "stdout_sha256": self.stdout_sha256,
            "stderr_sha256": self.stderr_sha256,
            "environment_profile_root": self.environment_profile_root,
            "orchestration_policy_root": self.orchestration_policy_root,
            "provider_id": self.provider_id,
            "dependency_evidence_roots": [[k,v] for k,v in self.dependency_evidence_roots],
            "authority_effect": "NONE",
            "standing_effect": "EVIDENCE_CLASS_DEPENDENT",
        }
        body["evidence_root"] = commitment("UGK.LEAF_EVIDENCE.v1", body)
        return body

    @property
    def evidence_root(self) -> str:
        return self.as_dict()["evidence_root"]

    @staticmethod
    def from_dict(d: dict[str, Any]) -> "LeafEvidence":
        return LeafEvidence(
            leaf_id=d["leaf_id"], leaf_root=d["leaf_root"], plan_root=d["plan_root"],
            subject_root=d["subject_root"], disposition=SemanticDisposition(d["disposition"]),
            exit_code=d.get("exit_code"), stdout_sha256=d["stdout_sha256"], stderr_sha256=d["stderr_sha256"],
            environment_profile_root=d["environment_profile_root"], orchestration_policy_root=d["orchestration_policy_root"],
            provider_id=d["provider_id"], dependency_evidence_roots=tuple((str(a),str(b)) for a,b in d.get("dependency_evidence_roots",[])),
        )


@dataclass(frozen=True)
class VerificationBundle:
    plan_root: str
    subject_root: str
    leaves: tuple[LeafEvidence, ...] = ()

    def as_dict(self) -> dict[str, Any]:
        body = {
            "plan_root": self.plan_root,
            "subject_root": self.subject_root,
            "leaves": [x.as_dict() for x in sorted(self.leaves, key=lambda x:x.leaf_id)],
        }
        body["bundle_root"] = commitment("UGK.VERIFICATION_BUNDLE.v1", body)
        return body

    @property
    def bundle_root(self) -> str:
        return self.as_dict()["bundle_root"]

    @staticmethod
    def from_dict(d: dict[str, Any]) -> "VerificationBundle":
        return VerificationBundle(
            plan_root=d["plan_root"], subject_root=d["subject_root"],
            leaves=tuple(LeafEvidence.from_dict(x) for x in d.get("leaves", [])),
        )


@dataclass(frozen=True)
class BundleVerdict:
    disposition: SemanticDisposition
    detail: str
    completed_terminal: tuple[str, ...]
    remaining_frontier: tuple[str, ...]
    invalid: tuple[str, ...] = ()

    @property
    def pass_(self) -> bool:
        return self.disposition == SemanticDisposition.PASS and not self.invalid

    def as_dict(self) -> dict[str, Any]:
        return {
            "disposition": self.disposition.value,
            "detail": self.detail,
            "completed_terminal": list(self.completed_terminal),
            "remaining_frontier": list(self.remaining_frontier),
            "invalid": list(self.invalid),
        }


def _aggregate(ds: Iterable[SemanticDisposition], *, missing: bool) -> SemanticDisposition:
    values = set(ds)
    # A terminal contradiction/refusal/insufficiency cannot be rescued by completing unrelated
    # unfinished leaves; therefore they dominate HOLD in that order.
    if SemanticDisposition.FAIL in values: return SemanticDisposition.FAIL
    if SemanticDisposition.REFUSE in values: return SemanticDisposition.REFUSE
    if SemanticDisposition.NOT_ESTABLISHED in values: return SemanticDisposition.NOT_ESTABLISHED
    if missing or SemanticDisposition.HOLD_RESOURCE_ENVELOPE in values: return SemanticDisposition.HOLD_RESOURCE_ENVELOPE
    return SemanticDisposition.PASS


def verify_bundle(plan: GovernedWorkPlan, bundle: VerificationBundle) -> BundleVerdict:
    """PURE bundle consumer. It never executes a command or mutates evidence."""
    invalid: list[str] = []
    if bundle.plan_root != plan.plan_root: invalid.append("PLAN_ROOT_MISMATCH")
    if bundle.subject_root != plan.subject_root: invalid.append("SUBJECT_ROOT_MISMATCH")
    by_plan = plan.leaf_map(); by_ev: dict[str, LeafEvidence] = {}
    # First index the entire bundle. Verification must not depend on evidence serialization/order.
    for ev in bundle.leaves:
        if ev.leaf_id in by_ev:
            invalid.append("DUPLICATE_LEAF:"+ev.leaf_id); continue
        by_ev[ev.leaf_id] = ev
    # Then validate each indexed leaf against the complete evidence map.
    for leaf_id, ev in by_ev.items():
        leaf = by_plan.get(leaf_id)
        if leaf is None:
            invalid.append("UNKNOWN_LEAF:"+leaf_id); continue
        if ev.leaf_root != leaf.leaf_root: invalid.append("LEAF_ROOT_MISMATCH:"+leaf_id)
        if ev.plan_root != plan.plan_root: invalid.append("LEAF_PLAN_MISMATCH:"+leaf_id)
        if ev.subject_root != plan.subject_root: invalid.append("LEAF_SUBJECT_MISMATCH:"+leaf_id)
        dep_roots = dict(ev.dependency_evidence_roots)
        if set(dep_roots) != set(leaf.dependencies): invalid.append("DEPENDENCY_SET_MISMATCH:"+leaf_id)
        for dep in leaf.dependencies:
            dev = by_ev.get(dep)
            if dev is not None and dep_roots.get(dep) != dev.evidence_root:
                invalid.append("DEPENDENCY_EVIDENCE_MISMATCH:"+leaf_id+":"+dep)
        # Any leaf that claims terminal execution before a required dependency is PASS is invalid.
        if ev.terminal:
            for dep in leaf.dependencies:
                dev = by_ev.get(dep)
                if dev is None or dev.disposition != SemanticDisposition.PASS:
                    invalid.append("DEPENDENCY_NOT_PASS:"+leaf_id+":"+dep)

    required = [x for x in plan.leaves if x.required]
    missing_ids = [x.leaf_id for x in required if x.leaf_id not in by_ev or not by_ev[x.leaf_id].terminal]
    completed = sorted(i for i,e in by_ev.items() if e.terminal and i in by_plan)
    # Frontier = required unfinished leaves whose dependencies are either PASS or not yet complete.
    remaining = sorted(missing_ids)
    if invalid:
        return BundleVerdict(SemanticDisposition.REFUSE, "bundle structural/binding refusal", tuple(completed), tuple(remaining), tuple(sorted(set(invalid))))
    ds = [by_ev[x.leaf_id].disposition for x in required if x.leaf_id in by_ev]
    disposition = _aggregate(ds, missing=bool(missing_ids))
    detail = {
        SemanticDisposition.PASS: "all required leaves terminal PASS under exact plan/subject bindings",
        SemanticDisposition.FAIL: "at least one required leaf terminal FAIL",
        SemanticDisposition.REFUSE: "at least one required leaf terminal REFUSE",
        SemanticDisposition.NOT_ESTABLISHED: "at least one required leaf terminal NOT_ESTABLISHED",
        SemanticDisposition.HOLD_RESOURCE_ENVELOPE: "required frontier unfinished; resource/interruption state is non-semantic HOLD",
    }[disposition]
    return BundleVerdict(disposition, detail, tuple(completed), tuple(remaining))
