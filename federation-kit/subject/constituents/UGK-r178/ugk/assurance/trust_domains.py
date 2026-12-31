from __future__ import annotations

from dataclasses import asdict, dataclass
from itertools import combinations
from typing import Iterable, Mapping

from ugk.joint_admission.canonical import commitment

THETA_SCHEMA = "ugk.legitimacy.theta.v1"
THETA_CONTROL_COURT_VERSION = "TRUST_DOMAIN_CONTROL_COURT/v1"
THETA_RANK_COURT_VERSION = "TRUST_DOMAIN_RANK_COURT/v1"

CONTROL_CHANNELS = (
    "CREATE",
    "ALTER",
    "SUPPRESS",
    "SUBSTITUTE",
    "DETERMINE_RELEVANT_VALUE",
    "SELECT_OUTPUT",
    "CONTROL_INPUT",
    "CONTROL_EXECUTABLE",
    "CONTROL_CONFIGURATION",
    "CONTROL_SIGNING_KEY",
    "CONTROL_RETENTION_OR_PUBLICATION",
)


class ThetaRefusal(ValueError):
    def __init__(self, code: str, detail: str = "") -> None:
        self.code = code
        self.detail = detail
        super().__init__(f"{code}:{detail}")


@dataclass(frozen=True)
class TrustDomainDeclaration:
    domain_id: str
    controller_set: tuple[str, ...]
    control_channels: tuple[str, ...]
    custody_root: str
    key_or_identity_roots: tuple[str, ...]
    environment_roots: tuple[str, ...]
    declared_independence_edges: tuple[str, ...]
    threat_model_epoch: str

    @property
    def declaration_root(self) -> str:
        return commitment("UGK.LEGITIMACY.THETA.DOMAIN.v1", asdict(self))


@dataclass(frozen=True)
class EvidenceBinding:
    evidence_root: str
    issuer: str
    subject_commitment: str
    method: str
    time_or_epoch: str
    domain_id: str
    custody_position: str
    digest: str

    @property
    def root(self) -> str:
        return commitment("UGK.LEGITIMACY.THETA.EVIDENCE_BINDING.v1", asdict(self))


@dataclass(frozen=True)
class ThetaModel:
    theta_epoch: str
    domains: tuple[TrustDomainDeclaration, ...]

    @property
    def root(self) -> str:
        body = {
            "schema": THETA_SCHEMA,
            "theta_epoch": self.theta_epoch,
            "domains": [asdict(d) | {"declaration_root": d.declaration_root} for d in sorted(self.domains, key=lambda x: x.domain_id)],
        }
        return commitment("UGK.LEGITIMACY.THETA.MODEL.v1", body)

    def domain_map(self) -> dict[str, TrustDomainDeclaration]:
        out: dict[str, TrustDomainDeclaration] = {}
        for d in self.domains:
            if not d.domain_id or d.domain_id in out:
                raise ThetaRefusal("THETA_DECLARATION_MISSING_REFUSED", f"duplicate-or-empty:{d.domain_id}")
            unknown = sorted(set(d.control_channels) - set(CONTROL_CHANNELS))
            if unknown:
                raise ThetaRefusal("THETA_CONTROL_CHANNEL_UNMODELED_REFUSED", ",".join(unknown))
            if not d.threat_model_epoch:
                raise ThetaRefusal("THETA_DECLARATION_MISSING_REFUSED", f"epoch:{d.domain_id}")
            if d.domain_id in d.declared_independence_edges:
                raise ThetaRefusal("THETA_DECLARATION_MISSING_REFUSED", f"self-independence:{d.domain_id}")
            out[d.domain_id] = d
        for d in out.values():
            missing_edges = sorted(set(d.declared_independence_edges) - set(out))
            if missing_edges:
                raise ThetaRefusal("THETA_DECLARATION_MISSING_REFUSED", f"independence-edge:{d.domain_id}:{','.join(missing_edges)}")
        return out


@dataclass(frozen=True)
class ThetaControlAssessment:
    actor: str
    evidence_root: str
    domain_id: str
    controlled: bool
    matched_channels: tuple[str, ...]
    theta_root: str
    court_version: str = THETA_CONTROL_COURT_VERSION
    standing_effect: str = "NONE"

    @property
    def assessment_root(self) -> str:
        return commitment("UGK.LEGITIMACY.THETA.CONTROL_ASSESSMENT.v1", asdict(self))


@dataclass(frozen=True)
class ThetaRankAssessment:
    evidence_roots: tuple[str, ...]
    represented_domains: tuple[str, ...]
    independent_domain_set: tuple[str, ...]
    rank_theta: int
    theta_root: str
    court_version: str = THETA_RANK_COURT_VERSION
    standing_effect: str = "NONE"

    @property
    def assessment_root(self) -> str:
        return commitment("UGK.LEGITIMACY.THETA.RANK_ASSESSMENT.v1", asdict(self))


def _domain_for(evidence: EvidenceBinding, theta: ThetaModel) -> TrustDomainDeclaration:
    domains = theta.domain_map()
    try:
        return domains[evidence.domain_id]
    except KeyError as exc:
        raise ThetaRefusal("THETA_DECLARATION_MISSING_REFUSED", evidence.domain_id) from exc


def control_theta(actor: str, evidence: EvidenceBinding, theta: ThetaModel) -> ThetaControlAssessment:
    domain = _domain_for(evidence, theta)
    controlled = actor in domain.controller_set
    channels = tuple(sorted(domain.control_channels if controlled else ()))
    return ThetaControlAssessment(
        actor=actor,
        evidence_root=evidence.evidence_root,
        domain_id=evidence.domain_id,
        controlled=controlled,
        matched_channels=channels,
        theta_root=theta.root,
    )


def _independent(a: TrustDomainDeclaration, b: TrustDomainDeclaration) -> bool:
    # Independence is explicit and symmetric, and shared decisive controllers invalidate it.
    if b.domain_id not in a.declared_independence_edges or a.domain_id not in b.declared_independence_edges:
        return False
    if set(a.controller_set) & set(b.controller_set):
        return False
    return True


def _max_independent_clique(domains: list[TrustDomainDeclaration]) -> tuple[str, ...]:
    if not domains:
        return ()
    ordered = sorted(domains, key=lambda d: d.domain_id)
    best: tuple[str, ...] = ()
    # Evidence bundles are intentionally small; exact clique enumeration is deterministic and audit-friendly.
    for size in range(1, len(ordered) + 1):
        for combo in combinations(ordered, size):
            if all(_independent(a, b) for a, b in combinations(combo, 2)):
                ids = tuple(d.domain_id for d in combo)
                if len(ids) > len(best) or (len(ids) == len(best) and ids < best):
                    best = ids
    return best


def rank_theta(evidence: Iterable[EvidenceBinding], theta: ThetaModel) -> ThetaRankAssessment:
    items = tuple(evidence)
    domains_by_id = theta.domain_map()
    represented_ids = tuple(sorted({e.domain_id for e in items}))
    missing = [d for d in represented_ids if d not in domains_by_id]
    if missing:
        raise ThetaRefusal("THETA_DECLARATION_MISSING_REFUSED", ",".join(missing))
    represented = [domains_by_id[d] for d in represented_ids]
    independent = _max_independent_clique(represented)
    return ThetaRankAssessment(
        evidence_roots=tuple(sorted(e.evidence_root for e in items)),
        represented_domains=represented_ids,
        independent_domain_set=independent,
        rank_theta=len(independent),
        theta_root=theta.root,
    )


def require_rank_theta(evidence: Iterable[EvidenceBinding], theta: ThetaModel, minimum_rank: int) -> ThetaRankAssessment:
    assessment = rank_theta(evidence, theta)
    if assessment.rank_theta < minimum_rank:
        raise ThetaRefusal("THETA_SYBIL_RANK_REFUSED", f"rank={assessment.rank_theta}<required={minimum_rank}")
    return assessment
