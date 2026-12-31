"""Execution-environment templates and derived zero-authority profiles.

Templates are BOOTSTRAP HINTS, never established facts.  Selecting ``chatgpt`` therefore does
not claim a particular timeout or capability.  Runtime observations and explicit operator
declarations can replace hints, while unknowns remain first-class.

A template/profile may make orchestration MORE conservative.  Template hints alone may never
upgrade concurrency, authority, standing, evidence ceilings, or semantic truth conditions.
"""
from __future__ import annotations
from dataclasses import dataclass
import os
from typing import Any, Iterable, Mapping
from .canonical import commitment

FACT_KEYS = (
    "outer_execution_bounded",
    "persistent_filesystem",
    "durable_processes",
    "parallelism",
    "checkpoint_storage",
    "exact_outer_timeout_seconds",
    "outer_execution_budget_observable",
    "caller_cancellation_propagates",
)

# Deliberately descriptive.  The values are conservative expectations, not platform contracts.
# None = unknown.  Exact timeout values are intentionally absent for agent platforms.
_TEMPLATES: dict[str, dict[str, Any]] = {
    "generic": {
        "environment_family": "unknown",
        "version": 1,
        "facts": {},
    },
    "chatgpt": {
        "environment_family": "chatgpt",
        "version": 2,
        "facts": {
            "outer_execution_bounded": True,
            "outer_execution_budget_observable": False,
            "persistent_filesystem": "SESSION_SCOPED_OR_UNKNOWN",
            "durable_processes": "UNRELIABLE_OR_UNKNOWN",
            "caller_cancellation_propagates": None,
            "parallelism": "LIMITED_OR_UNKNOWN",
            "checkpoint_storage": True,
            "exact_outer_timeout_seconds": None,
        },
    },
    "local-windows": {
        "environment_family": "local-windows",
        "version": 1,
        "facts": {
            "outer_execution_bounded": False,
            "persistent_filesystem": True,
            "durable_processes": True,
            "parallelism": None,
            "checkpoint_storage": True,
            "exact_outer_timeout_seconds": None,
        },
    },
    "local-linux": {
        "environment_family": "local-linux",
        "version": 1,
        "facts": {
            "outer_execution_bounded": False,
            "persistent_filesystem": True,
            "durable_processes": True,
            "parallelism": None,
            "checkpoint_storage": True,
            "exact_outer_timeout_seconds": None,
        },
    },
    "ci-container": {
        "environment_family": "ci-container",
        "version": 1,
        "facts": {
            "outer_execution_bounded": True,
            "persistent_filesystem": "JOB_SCOPED_OR_UNKNOWN",
            "durable_processes": False,
            "parallelism": None,
            "checkpoint_storage": True,
            "exact_outer_timeout_seconds": None,
        },
    },
}

_VALID_BASES = {"OBSERVED", "OPERATOR_DECLARED", "TEMPLATE_HINT", "UNKNOWN"}


@dataclass(frozen=True)
class EnvironmentFact:
    key: str
    value: Any
    basis: str
    source: str

    def __post_init__(self):
        if self.key not in FACT_KEYS:
            raise ValueError(f"unknown environment fact: {self.key}")
        if self.basis not in _VALID_BASES:
            raise ValueError(f"invalid fact basis: {self.basis}")

    @property
    def established(self) -> bool:
        return self.basis in {"OBSERVED", "OPERATOR_DECLARED"}

    def as_dict(self) -> dict[str, Any]:
        return {"key": self.key, "value": self.value, "basis": self.basis, "source": self.source}


@dataclass(frozen=True)
class EnvironmentProfile:
    environment_family: str
    template_id: str
    template_version: int
    facts: tuple[EnvironmentFact, ...]
    authority_effect: str = "NONE"
    standing_effect: str = "NONE"

    def fact(self, key: str) -> EnvironmentFact:
        for f in self.facts:
            if f.key == key:
                return f
        raise KeyError(key)

    def as_dict(self) -> dict[str, Any]:
        body = {
            "environment_family": self.environment_family,
            "template_id": self.template_id,
            "template_version": self.template_version,
            "facts": [f.as_dict() for f in sorted(self.facts, key=lambda x: x.key)],
            "authority_effect": self.authority_effect,
            "standing_effect": self.standing_effect,
            "claim_boundary": (
                "descriptive execution context only; may constrain orchestration but cannot grant "
                "authority/standing or alter governed work truth conditions"
            ),
        }
        body["profile_root"] = commitment("UGK.ENVIRONMENT_PROFILE.v1", body)
        return body

    @property
    def profile_root(self) -> str:
        return self.as_dict()["profile_root"]


@dataclass(frozen=True)
class EnvironmentTransition:
    prior_profile_root: str
    successor_profile_root: str
    changed_facts: tuple[str, ...]
    semantic_effect: str = "NONE"
    authority_effect: str = "NONE"
    standing_effect: str = "NONE"

    def as_dict(self) -> dict[str, Any]:
        body = {
            "prior_profile_root": self.prior_profile_root,
            "successor_profile_root": self.successor_profile_root,
            "changed_facts": list(self.changed_facts),
            "semantic_effect": self.semantic_effect,
            "authority_effect": self.authority_effect,
            "standing_effect": self.standing_effect,
        }
        body["transition_root"] = commitment("UGK.ENVIRONMENT_TRANSITION.v1", body)
        return body


def environment_template_ids() -> tuple[str, ...]:
    return tuple(sorted(_TEMPLATES))


def _pairs(items: Mapping[str, Any] | Iterable[tuple[str, Any]] | None) -> dict[str, Any]:
    if items is None:
        return {}
    return dict(items)


def derive_environment_profile(
    template_id: str | None = None,
    *,
    observations: Mapping[str, Any] | Iterable[tuple[str, Any]] | None = None,
    declarations: Mapping[str, Any] | Iterable[tuple[str, Any]] | None = None,
) -> EnvironmentProfile:
    """Derive a zero-authority environment profile.

    Precedence is OBSERVED > OPERATOR_DECLARED > TEMPLATE_HINT > UNKNOWN.  Template selection can be
    supplied explicitly or through ``UGK_ENVIRONMENT_TEMPLATE``.  The latter is intentionally a
    session-scoped bootstrap flag rather than persistent constitutional state.
    """
    tid = template_id or os.environ.get("UGK_ENVIRONMENT_TEMPLATE") or "generic"
    if tid not in _TEMPLATES:
        raise ValueError(f"unknown environment template {tid!r}; choose one of {environment_template_ids()}")
    tpl = _TEMPLATES[tid]
    obs = _pairs(observations)
    dec = _pairs(declarations)
    unknown = (set(obs) | set(dec)) - set(FACT_KEYS)
    if unknown:
        raise ValueError(f"unknown environment facts: {sorted(unknown)}")
    facts: list[EnvironmentFact] = []
    for key in FACT_KEYS:
        if key in obs:
            facts.append(EnvironmentFact(key, obs[key], "OBSERVED", "runtime-observation"))
        elif key in dec:
            facts.append(EnvironmentFact(key, dec[key], "OPERATOR_DECLARED", "operator-declaration"))
        elif key in tpl.get("facts", {}):
            facts.append(EnvironmentFact(key, tpl["facts"].get(key), "TEMPLATE_HINT", f"template:{tid}"))
        else:
            facts.append(EnvironmentFact(key, None, "UNKNOWN", "unestablished"))
    return EnvironmentProfile(
        environment_family=str(tpl.get("environment_family", tid)),
        template_id=tid,
        template_version=int(tpl.get("version", 1)),
        facts=tuple(facts),
    )


def compare_environment_profiles(before: EnvironmentProfile, after: EnvironmentProfile) -> EnvironmentTransition:
    changed = []
    for key in FACT_KEYS:
        a, b = before.fact(key), after.fact(key)
        if (a.value, a.basis, a.source) != (b.value, b.basis, b.source):
            changed.append(key)
    return EnvironmentTransition(before.profile_root, after.profile_root, tuple(sorted(changed)))
