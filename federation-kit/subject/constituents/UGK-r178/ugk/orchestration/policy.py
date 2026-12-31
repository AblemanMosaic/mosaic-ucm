"""Derive execution policy from a descriptive EnvironmentProfile.

Policy adaptation is deliberately monotone-safe: weak/unestablished environment information can
force more conservative execution, but template hints cannot unlock parallelism or weaken
checkpointing.  The governed work plan and its aggregation rule are inputs, never products, of this
policy layer.
"""
from __future__ import annotations
from dataclasses import dataclass
from .canonical import commitment
from .environment import EnvironmentProfile


@dataclass(frozen=True)
class OrchestrationPolicy:
    environment_profile_root: str
    orchestration_class: str
    max_concurrency: int
    checkpoint_each_terminal_leaf: bool
    retry_resource_holds: bool
    allow_nested_aggregation: bool
    default_leaf_timeout_seconds: int
    max_leaf_attempts_per_invocation: int | None
    checkpoint_before_leaf_attempt: bool
    checkpoint_after_terminal_leaf: bool
    isolate_leaf_subject: bool
    unknown_capability_posture: str = "CONSERVATIVE"
    semantic_effect: str = "NONE"
    authority_effect: str = "NONE"
    standing_effect: str = "NONE"

    def as_dict(self):
        body = {
            "environment_profile_root": self.environment_profile_root,
            "orchestration_class": self.orchestration_class,
            "max_concurrency": self.max_concurrency,
            "checkpoint_each_terminal_leaf": self.checkpoint_each_terminal_leaf,
            "retry_resource_holds": self.retry_resource_holds,
            "allow_nested_aggregation": self.allow_nested_aggregation,
            "default_leaf_timeout_seconds": self.default_leaf_timeout_seconds,
            "max_leaf_attempts_per_invocation": self.max_leaf_attempts_per_invocation,
            "checkpoint_before_leaf_attempt": self.checkpoint_before_leaf_attempt,
            "checkpoint_after_terminal_leaf": self.checkpoint_after_terminal_leaf,
            "isolate_leaf_subject": self.isolate_leaf_subject,
            "unknown_capability_posture": self.unknown_capability_posture,
            "semantic_effect": self.semantic_effect,
            "authority_effect": self.authority_effect,
            "standing_effect": self.standing_effect,
            "claim_boundary": "execution strategy only; governed work semantics are immutable here",
        }
        body["policy_root"] = commitment("UGK.ORCHESTRATION_POLICY.v1", body)
        return body

    @property
    def policy_root(self):
        return self.as_dict()["policy_root"]


def derive_orchestration_policy(
    profile: EnvironmentProfile,
    *,
    requested_concurrency: int | None = None,
    default_leaf_timeout_seconds: int = 300,
) -> OrchestrationPolicy:
    if default_leaf_timeout_seconds <= 0:
        raise ValueError("default leaf timeout must be positive")
    bounded = profile.fact("outer_execution_bounded")
    durable = profile.fact("durable_processes")
    checkpoint = profile.fact("checkpoint_storage")
    # Hints/unknowns can force bounded-resumable posture; they never unlock a stronger one.
    if bounded.value is True or bounded.basis in {"TEMPLATE_HINT", "UNKNOWN"}:
        klass = "BOUNDED_RESUMABLE"
    elif bounded.established and bounded.value is False and durable.established and durable.value is True:
        klass = "PERSISTENT_LOCAL"
    else:
        klass = "CONSERVATIVE_RESUMABLE"

    max_conc = 1
    if requested_concurrency is not None:
        if requested_concurrency < 1:
            raise ValueError("requested concurrency must be >= 1")
        par = profile.fact("parallelism")
        # Only established numeric evidence/declaration can increase concurrency. A template label
        # such as "local-linux" cannot silently authorize concurrency.
        if requested_concurrency > 1:
            if not par.established or not isinstance(par.value, int) or isinstance(par.value, bool) or par.value < requested_concurrency:
                raise ValueError("parallelism upgrade not established by current environment profile")
            max_conc = requested_concurrency

    checkpoint_each = True
    # An established explicit lack of checkpoint storage cannot be wished away. Keep execution
    # serial and resumability unavailable; callers can decide whether that posture is sufficient.
    if checkpoint.established and checkpoint.value is False:
        checkpoint_each = False

    budget_observable = profile.fact("outer_execution_budget_observable")
    cancellation = profile.fact("caller_cancellation_propagates")
    # An opaque bounded caller envelope warrants short, explicit quanta; no guessed timeout is needed.
    opaque_bounded = bounded.value is True and budget_observable.value is not True
    max_attempts = 1 if opaque_bounded else None
    # When caller->child cancellation/process custody is not established, verification work must run
    # on disposable subjects so a surviving child cannot mutate or race the live governed subject.
    cancellation_established = cancellation.established and cancellation.value is True
    durable_known_safe = durable.established and durable.value is True
    isolate = bool(opaque_bounded and not (cancellation_established or durable_known_safe))

    return OrchestrationPolicy(
        environment_profile_root=profile.profile_root,
        orchestration_class=klass,
        max_concurrency=max_conc,
        checkpoint_each_terminal_leaf=checkpoint_each,
        retry_resource_holds=True,
        allow_nested_aggregation=False,
        default_leaf_timeout_seconds=int(default_leaf_timeout_seconds),
        max_leaf_attempts_per_invocation=max_attempts,
        checkpoint_before_leaf_attempt=True,
        checkpoint_after_terminal_leaf=True,
        isolate_leaf_subject=isolate,
    )
