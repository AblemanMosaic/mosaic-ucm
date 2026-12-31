"""UGK orchestration — constitutionally bounded work decomposition substrate.

This package realizes COMP-S-01 without activating ``ugk.scale``.  It separates:

* governed work semantics (subject, required leaves, dependency DAG, aggregation rule),
* execution-environment description (descriptive profile; zero authority),
* derived orchestration policy (how work is scheduled/checkpointed), and
* pure bundle verification (what the evidence means).

Environment adaptation may change HOW a work plan executes.  It may never change the plan's
truth conditions, authority, standing, required evidence, or dependency semantics.
"""
from .environment import (
    EnvironmentFact, EnvironmentProfile, EnvironmentTransition,
    derive_environment_profile, environment_template_ids, compare_environment_profiles,
)
from .policy import OrchestrationPolicy, derive_orchestration_policy
from .work import (
    WorkLeaf, GovernedWorkPlan, LeafEvidence, VerificationBundle, BundleVerdict,
    SemanticDisposition, verify_bundle,
)

__all__ = [
    "EnvironmentFact", "EnvironmentProfile", "EnvironmentTransition",
    "derive_environment_profile", "environment_template_ids", "compare_environment_profiles",
    "OrchestrationPolicy", "derive_orchestration_policy",
    "WorkLeaf", "GovernedWorkPlan", "LeafEvidence", "VerificationBundle", "BundleVerdict",
    "SemanticDisposition", "verify_bundle",
]
