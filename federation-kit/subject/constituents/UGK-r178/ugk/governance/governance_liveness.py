from __future__ import annotations

from collections import deque
from dataclasses import asdict, dataclass
from ugk.joint_admission.canonical import commitment
from ugk.legitimacy.policy import validate_permanent_unavailability

GOVERNANCE_LIVENESS_COURT_VERSION = "GOVERNANCE_LIVENESS_COURT/v1"


@dataclass(frozen=True)
class GovernanceState:
    state_id: str
    legal: bool = True
    eligible: bool = False
    evidence_complete: bool = False
    terminal_decision: bool = False
    amendment_permissible: bool = False
    amendment_decision: bool = False
    permanent_unavailable_condition: str | None = None

    @property
    def root(self) -> str:
        return commitment("UGK.LEGITIMACY.GOV_STATE.v1", asdict(self))


@dataclass(frozen=True)
class GovernanceEdge:
    source: str
    target: str
    lawful: bool
    continuation: str
    fair_execution_required: bool = True

    @property
    def root(self) -> str:
        return commitment("UGK.LEGITIMACY.GOV_EDGE.v1", asdict(self))


@dataclass(frozen=True)
class GovernanceLivenessAssessment:
    result: str
    checked_state_ids: tuple[str, ...]
    dead_end_state_ids: tuple[str, ...]
    exempt_permanent_unavailability: tuple[str, ...]
    amendment_unreachable_state_ids: tuple[str, ...]
    witness_paths: tuple[tuple[str, ...], ...]
    graph_root: str
    court_version: str = GOVERNANCE_LIVENESS_COURT_VERSION
    standing_effect: str = "NONE"
    fair_execution_assumed: bool = True
    completeness: str = "FINITE_GRAPH_REACHABILITY_ONLY"

    @property
    def assessment_root(self) -> str:
        return commitment("UGK.LEGITIMACY.GOV_LIVENESS_ASSESSMENT.v1", asdict(self))


def _path(start: str, goals: set[str], adjacency: dict[str, tuple[str, ...]]) -> tuple[str, ...] | None:
    q = deque([(start, (start,))])
    seen = {start}
    while q:
        node, path = q.popleft()
        if node in goals:
            return path
        for nxt in adjacency.get(node, ()): 
            if nxt not in seen:
                seen.add(nxt)
                q.append((nxt, path + (nxt,)))
    return None


def evaluate_governance_liveness(states: tuple[GovernanceState, ...], edges: tuple[GovernanceEdge, ...], *, fair_execution_assumed: bool = True) -> GovernanceLivenessAssessment:
    by_id = {s.state_id: s for s in states}
    if len(by_id) != len(states):
        raise ValueError("GOVERNANCE_DEAD_END_REFUSED:duplicate-state")
    adjacency: dict[str, list[str]] = {s.state_id: [] for s in states}
    for e in edges:
        if e.source not in by_id or e.target not in by_id:
            raise ValueError("GOVERNANCE_DEAD_END_REFUSED:edge-unknown-state")
        if e.lawful and by_id[e.target].legal and (fair_execution_assumed or not e.fair_execution_required):
            adjacency[e.source].append(e.target)
    adj = {k: tuple(sorted(v)) for k, v in adjacency.items()}
    terminal = {s.state_id for s in states if s.legal and s.terminal_decision}
    amendment_terminal = {s.state_id for s in states if s.legal and s.amendment_decision}
    checked = []
    dead = []
    exempt = []
    amendment_dead = []
    witnesses: list[tuple[str, ...]] = []
    for s in sorted(states, key=lambda x: x.state_id):
        validate_permanent_unavailability(s.permanent_unavailable_condition)
        if not (s.legal and s.eligible and s.evidence_complete):
            continue
        checked.append(s.state_id)
        p = _path(s.state_id, terminal, adj)
        if p is None:
            if s.permanent_unavailable_condition:
                exempt.append(s.state_id)
            else:
                dead.append(s.state_id)
        else:
            witnesses.append(p)
        if s.amendment_permissible:
            ap = _path(s.state_id, amendment_terminal, adj)
            if ap is None:
                amendment_dead.append(s.state_id)
            else:
                witnesses.append(ap)
    graph_root = commitment("UGK.LEGITIMACY.GOV_GRAPH.v1", {
        "states": [asdict(s) for s in sorted(states, key=lambda x: x.state_id)],
        "edges": [asdict(e) for e in sorted(edges, key=lambda x: (x.source, x.target, x.continuation))],
    })
    # Turn B measures both ordinary decision reachability and potential amendment dead-ends.
    result = "PASS" if not dead and not amendment_dead else "REFUSE"
    return GovernanceLivenessAssessment(
        result=result,
        checked_state_ids=tuple(checked),
        dead_end_state_ids=tuple(dead),
        exempt_permanent_unavailability=tuple(exempt),
        amendment_unreachable_state_ids=tuple(amendment_dead),
        witness_paths=tuple(witnesses),
        graph_root=graph_root,
        fair_execution_assumed=fair_execution_assumed,
    )
