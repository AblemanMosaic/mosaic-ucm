"""Governed self-description source for UGK current-system projections.

This module is descriptive, not authoritative.  It is the machine-readable source used by
``ugk explain``, the generated capability/subsystem projection, and PED-S-02 conformance.
Authority continues to come from the constitutional frame, admitted receipts, and courts.

Status vocabulary is deliberately explicit so presence in the package can never be confused
with activation or authority.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Iterable


@dataclass(frozen=True)
class SubsystemDescription:
    subsystem_id: str
    name: str
    status: str
    role: str
    authority_effect: str
    standing_effect: str
    source_refs: tuple[str, ...]
    explain_key: str
    boundary: str


SUBSYSTEMS: tuple[SubsystemDescription, ...] = (
    SubsystemDescription("kernel", "Governance kernel", "ACTIVE", "Receipt-before-effect execution, refusal, session and constitutional choke points.", "GOVERNED_EFFECTS_ONLY", "NONE_BY_DESCRIPTION", ("ugk/kernel.py", "invariant:UL-S-02", "invariant:UL-S-03"), "subsystem:kernel", "Description does not grant execution authority."),
    SubsystemDescription("authority", "Authority and Governor", "ACTIVE", "Authority models, Governor signatures, capabilities, warrants and governed amendment authority.", "CONSTITUTIONAL", "NONE_BY_DESCRIPTION", ("ugk/authority", "ugk/governance", "invariant:AMD-S-03"), "subsystem:authority", "Authority must be established by the active frame and admitted evidence."),
    SubsystemDescription("receipts", "Receipt storage and integrity", "ACTIVE", "Canonical receipt lineage, body commitments, schema epochs and verification.", "AUTHORITATIVE_HISTORY", "HISTORICAL_EVIDENCE", ("ugk/storage", "invariant:IEL-S-01", "invariant:JAS-S-02"), "subsystem:receipts", "The canonical receipt chain is authoritative history; this projection is not."),
    SubsystemDescription("joint-admission", "Joint Admission (JAS)", "ACTIVE_PROFILE_BOUNDED", "Subject-fibered epistemic + authority + effect admission for operations explicitly marked joint_admission_required.", "ADMISSION_ON_MARKED_OPS", "GOVERNED_STANDING", ("ugk/joint_admission", "invariant:JAS-S-01", "invariant:JAS-S-06"), "subsystem:joint-admission", "Unmarked legacy execute paths are outside the global product-law claim."),
    SubsystemDescription("legitimacy", "Legitimacy / ASR / Theta", "ACTIVE", "Anti-self-ratification, control-domain independence, ASRClosure, governed liveness, and Era/Refounding boundaries.", "PROTECTED_STANDING_GATES", "DEFEASIBLE_GOVERNED_STANDING", ("ugk/legitimacy", "ugk/assurance/asr.py", "invariant:LEG-S-01", "invariant:LEG-S-05"), "subsystem:legitimacy", "ASR assessments do not self-ratify; protected standing still enters through governed admission."),
    SubsystemDescription("assurance", "Assurance", "ACTIVE_BOUNDED", "Adversarial-profile contracts, verifier/environment admission, ASR assessment machinery and assurance evidence.", "EVIDENCE_AND_ADMISSION_BOUNDARIES", "EVIDENCE_ONLY_UNTIL_ADMITTED", ("ugk/assurance", "invariant:ADV-S-01", "invariant:LEG-S-01"), "subsystem:assurance", "Running assurance code alone does not establish adversarial deployment standing."),
    SubsystemDescription("cgp", "Constitutional Governance Platform (CGP)", "ACTIVE", "Governance posture, evidence dispatch, capability sufficiency and execution-instrument coordination.", "INSTRUMENTATION_AND_GOVERNED_INTERFACES", "DERIVED_OR_RECEIPT_BACKED", ("ugk/cgp", "invariant:CGP-S-01", "invariant:CGP-S-03"), "subsystem:cgp", "CGP instruments surface evidence; they do not silently widen kernel authority."),
    SubsystemDescription("headless-runner", "HeadlessRunner", "ACTIVE_REFERENCE_INSTRUMENT", "Reference CGP runner for scenarios, gates, sweeps, checkpoints, fingerprints and evidence extraction.", "NONE_BY_PRESENCE", "OBSERVATION_OR_TEST_EVIDENCE", ("ugk/cgp/runner",), "subsystem:headless-runner", "Runner results require their ordinary evidence/admission path; the runner is not an authority store."),
    SubsystemDescription("ctr", "Constitutional Traceability Register (CTR)", "ACTIVE", "Traceability/coverage and evidence registration used to expose whether governed obligations are realized and evidenced.", "NONE_BY_DESCRIPTION", "DERIVED_OR_RECEIPT_BACKED", ("ugk/cgp/ctr", "invariant:CTR-S-01", "invariant:CTR-S-07"), "subsystem:ctr", "Coverage visibility does not itself satisfy an obligation."),
    SubsystemDescription("esr", "Evidence Specification / CGP-ESR registry", "ACTIVE_REGISTRY", "Machine-readable CGP capability family registry with deterministic, receipt-backed and interpretive classes.", "NONE", "REGISTRY_ONLY", ("ugk/cgp/esr",), "subsystem:esr", "A registry declaration is not proof that a realization is currently available or authorized."),
    SubsystemDescription("esa", "Epistemic Situational Awareness (ESA)", "ACTIVE_DERIVED", "Kernel self-check plus broader evidence/standing situational projection over admitted sources.", "NONE", "DERIVED_DEFEASIBLE", ("ugk/core/esa.py", "ugk/cgp/esa", "invariant:JAS-S-05"), "subsystem:esa", "ESA is a projection, never an authoritative standing store."),
    SubsystemDescription("srsa", "Situated Reliance / SRSA", "ACTIVE_DERIVED", "Ten-axis situated-awareness baseline including derived legitimacy awareness under the active LEG frame.", "NONE", "DERIVED_DEFEASIBLE", ("ugk/core/srsa.py", "invariant:SRSA-S-01", "invariant:JAS-S-05"), "subsystem:srsa", "A lit axis means the capability/basis is represented, not that an operation is authorized."),
    SubsystemDescription("projections", "CGProj projections", "DERIVED_REMOVABLE_ZERO_AUTHORITY", "Deterministic pedagogical/domain/pattern projections that may teach the system but may not govern it.", "NONE", "NONE", ("ugk/projections", "invariant:JAS-S-05"), "subsystem:projections", "Execution must remain valid with the projection package physically removed."),
    SubsystemDescription("orchestration", "Compositional orchestration / environment profiles", "ACTIVE_ZERO_AUTHORITY_SUBSTRATE", "Typed governed-work plans, zero-authority environment profiles, conservative orchestration policy, exact checkpoints/resume, leaf evidence bundles and pure aggregation under COMP-S-01.", "NONE_BY_PROFILE_OR_PROVIDER", "EVIDENCE_ONLY", ("ugk/orchestration", "invariant:COMP-S-01"), "subsystem:orchestration", "Environment adaptation may change execution strategy only; it cannot change truth conditions, authority, standing, dependencies, or required evidence. Scheduling providers are replaceable and ugk.scale remains separately dormant."),
    SubsystemDescription("scale", "Scale lane", "DORMANT_OPT_IN", "Optional dependency-aware scheduling/backpressure laboratory; not part of default execute() semantics.", "NONE_UNTIL_SEPARATELY_INTEGRATED", "LABORATORY_EVIDENCE", ("ugk/scale",), "subsystem:scale", "Presence in the package is not activation; internal scale receipts are not the canonical UGK authority chain."),
    SubsystemDescription("integrity", "Integrity", "ACTIVE", "Context, integrity and anti-tamper helpers used by receipt and frame verification.", "ENFORCEMENT_SUPPORT", "VERIFICATION_EVIDENCE", ("ugk/integrity", "invariant:IEL-S-01"), "subsystem:integrity", "Integrity checks prove only their declared surface."),
    SubsystemDescription("transport", "Transport", "ACTIVE_BOUNDED", "Transport-safe representation and boundary utilities for governed artifacts.", "NONE_BY_PRESENCE", "NONE", ("ugk/transport",), "subsystem:transport", "Transport does not transfer standing or authority by itself."),
    SubsystemDescription("fga", "FGA / effect and outcome surfaces", "ACTIVE", "Typed terminal outcomes, effect trails, capability evidence and continuation/bridge surfaces.", "GOVERNED_EFFECT_SUPPORT", "COMMITTED_EVIDENCE", ("ugk/fga", "invariant:TO-S-01", "invariant:EFFECT-S-01"), "subsystem:fga", "Typed surfaces do not independently authorize an effect."),
    SubsystemDescription("goorrt-gsol", "GSOL / GOORRT integration", "ACTIVE_BOUNDED", "Subject-bound semantic transition grammar and read/reconstruct/propose semantic frontier feeding joint admission.", "ZERO_DIRECT_ADMISSION", "SEMANTIC_FINDING_ONLY", ("ugk/joint_admission", "construction/goorrt_joint_admission"), "subsystem:goorrt-gsol", "GOORRT findings have may_admit=false/may_activate=false and require UGK admission."),
)


@dataclass(frozen=True)
class ConceptDescription:
    concept_id: str
    name: str
    aliases: tuple[str, ...]
    subsystem_id: str
    status: str
    definition: str
    constitutional_physics: str
    what_it_is_not: str
    constitutional_basis: tuple[str, ...]
    source_refs: tuple[str, ...]
    implementation_surfaces: tuple[str, ...]
    related: tuple[str, ...]
    operational_rule: str
    failure_mode: str
    claim_ceiling: str


CONCEPTS: tuple[ConceptDescription, ...] = (
    ConceptDescription("asr", "Anti-Self-Ratification (ASR)", ("ASR",), "legitimacy", "ACTIVE",
        "Exact test for whether a protected standing claim still has a sufficient route controlled only by the subject whose standing is at issue.",
        "Protected standing refuses when any subject-only sufficient route remains; the existence of a separate independent route does not erase that self-ratifying alternative.",
        "Not a quorum, confidence score, independence-presence test, or permission grant.",
        ("LEG-S-01","LEG-S-03"), ("invariant:LEG-S-01","file:ugk/assurance/asr.py"), ("ugk/assurance/asr.py",), ("theta","asr-closure","jas"),
        "Require the exact ASR disposition when the active law requires exact proof; infeasible exact search is NOT_ESTABLISHED rather than approximate PASS.",
        "Accepting a claim because some independent support exists while a subject-only sufficient route remains.",
        "May characterize anti-self-ratification standing conditions; does not itself authorize or activate a transition."),
    ConceptDescription("theta", "Theta control-domain topology", ("Theta","rank_Theta"), "legitimacy", "ACTIVE",
        "The modeled control-domain topology over evidence/providers used to determine which routes can establish a protected claim without collapsing into subject control.",
        "Theta describes who controls the evidence and admissible support structure; rank_Theta is a derived property of that topology, not an authority rank.",
        "Not ASR itself, not an institutional prestige score, and not an authority hierarchy.",
        ("LEG-S-01","LEG-S-02"), ("invariant:LEG-S-01","file:ugk/legitimacy"), ("ugk/legitimacy",), ("asr","asr-closure","refounding"),
        "Use Theta/control-domain structure as input to legitimacy analysis; do not infer authority from topological independence.",
        "Treating a numerically higher rank_Theta as permission or as proof that every sufficient route is independent.",
        "May describe control-domain independence topology only; grants no standing or authority."),
    ConceptDescription("asr-closure", "ASRClosure", ("ASRClosure",), "legitimacy", "ACTIVE",
        "The governed closure condition that packages exact anti-self-ratification analysis into a subject-bound legitimacy result.",
        "Closure is valid only over the declared subject/evidence topology and exact proof posture required by law.",
        "Not a bypass around JAS, an activation act, or a substitute for evidence admission.",
        ("LEG-S-01","LEG-S-05"), ("invariant:LEG-S-05","file:ugk/legitimacy"), ("ugk/legitimacy",), ("asr","theta","refounding"),
        "Carry ASRClosure only through its governed admission path and preserve its exact subject/frame bindings.",
        "Reusing closure from another subject/frame or treating closure existence as activation.",
        "May establish the declared legitimacy closure result; activation/authority remains separately governed."),
    ConceptDescription("refounding", "Era / Refounding", ("Refounding",), "legitimacy", "ACTIVE",
        "Governed boundary for reflexive constitutional succession when ordinary standing cannot safely ratify its own basis.",
        "Refounding changes the legitimacy frame through an explicit governed transition rather than allowing the current subject to silently crown its successor.",
        "Not an ordinary config edit, release bump, or emergency self-authorization.",
        ("LEG-S-04","LEG-S-05"), ("invariant:LEG-S-05","file:ugk/legitimacy"), ("ugk/legitimacy",), ("theta","asr-closure","jas"),
        "Treat Era/Refounding as a protected transition requiring its declared legitimacy and admission evidence.",
        "Using current-frame authority to silently validate a transition whose legitimacy basis changes the current frame itself.",
        "May describe the protected refounding transition; cannot initiate or ratify it by description."),
    ConceptDescription("jas", "Joint Admission (JAS)", ("JAS","JointAdmission"), "joint-admission", "ACTIVE_PROFILE_BOUNDED",
        "Subject-fibered product admission that keeps epistemic standing, constitutional authority, and effect authority distinct for marked operations.",
        "A protected operation may proceed only when all required JAS dimensions are established for the same subject; projection or evidence presence alone cannot satisfy the product.",
        "Not a global wrapper over every legacy execute path and not a standing store.",
        ("JAS-S-01","JAS-S-05","JAS-S-06"), ("invariant:JAS-S-01","file:ugk/joint_admission"), ("ugk/joint_admission",), ("asr","esa","srsa"),
        "Use JAS only where joint_admission_required is declared and keep each admission dimension subject-bound.",
        "Combining evidence/authority/effect claims from different subjects or treating a lit projection as admission.",
        "May describe/compute marked-operation admission; does not widen the marked operation set."),
    ConceptDescription("goorrt", "GOORRT", ("GOORRT",), "goorrt-gsol", "ACTIVE_BOUNDED",
        "Read/reconstruct/propose semantic frontier that can expose governed transition evidence without directly admitting it.",
        "GOORRT findings are subject-bound semantic evidence with may_admit=false and may_activate=false until returned through UGK admission.",
        "Not an authority source, executor, or self-ratifying semantic oracle.",
        ("JAS-S-05",), ("file:construction/goorrt_joint_admission","file:ugk/joint_admission"), ("construction/goorrt_joint_admission","ugk/joint_admission"), ("gsol","jas","ctr"),
        "Treat GOORRT output as proposed semantic evidence and route consequential transitions back through admission.",
        "Letting a semantically persuasive GOORRT finding acquire activation authority by provenance alone.",
        "Semantic finding only; zero direct admission or activation authority."),
    ConceptDescription("gsol", "GSOL", ("GSOL",), "goorrt-gsol", "ACTIVE_BOUNDED",
        "Governed semantic operation/transition grammar used to describe subject-bound semantic state changes and propositions.",
        "GSOL gives transitions a typed semantic form while UGK remains the authority/admission boundary.",
        "Not the receipt chain, an execution scheduler, or a grant of authority.",
        ("JAS-S-05",), ("file:construction/goorrt_joint_admission","file:ugk/joint_admission"), ("construction/goorrt_joint_admission",), ("goorrt","jas"),
        "Use GSOL to make semantic transitions explicit; do not infer execution/admission from a valid semantic expression.",
        "Confusing semantic well-formedness with admissibility or effect authority.",
        "May describe governed semantic transitions; has zero direct effect/admission authority."),
    ConceptDescription("headless-runner", "HeadlessRunner", ("HeadlessRunner",), "headless-runner", "ACTIVE_REFERENCE_INSTRUMENT",
        "Reference CGP evidence runner for scenarios, batches, gates, sweeps, checkpoints, fingerprints, receipt deltas and anomaly evidence.",
        "The runner acquires evidence through declared interfaces; results keep their ordinary evidence/admission ceilings.",
        "Not an authority store, truth oracle, or substitute for canonical receipt verification.",
        ("CGP-S-01","CGP-S-03"), ("file:ugk/cgp/runner","file:ugk/testing/headless_runner.py"), ("ugk/cgp/runner","ugk/testing/headless_runner.py"), ("ctr","esr","esa"),
        "Prefer the runner to prose inference when direct evidence can be produced, then admit/rely on that evidence only under its declared rules.",
        "Treating runner availability or a scenario PASS as constitutional authority.",
        "Evidence instrument only; no authority by presence."),
    ConceptDescription("ctr", "Constitutional Traceability Register (CTR)", ("CTR",), "ctr", "ACTIVE",
        "Traceability and coverage surface connecting governed obligations to realizations and evidence.",
        "CTR can expose missing correspondence; seeing a mapping does not itself satisfy the mapped obligation.",
        "Not an authority ledger or proof that a referenced implementation is correct.",
        ("CTR-S-01","CTR-S-07"), ("invariant:CTR-S-01","file:ugk/cgp/ctr"), ("ugk/cgp/ctr",), ("esr","headless-runner","governed-self-description"),
        "Use CTR to detect unmapped/unproven obligations and require the referenced evidence to establish them.",
        "Equating traceability coverage with semantic conformance.",
        "Coverage/traceability claim only; no authority or automatic satisfaction."),
    ConceptDescription("esr", "ESR capability registry", ("ESR",), "esr", "ACTIVE_REGISTRY",
        "Machine-readable registry of CGP evidence/specification capabilities and their classes/providers.",
        "Registry presence establishes discoverability metadata, not deployment availability, standing, or permission.",
        "Not proof that a capability is currently realized or admissible.",
        ("CGP-S-01",), ("file:ugk/cgp/esr",), ("ugk/cgp/esr",), ("esa","ctr","headless-runner"),
        "Use ESR to find candidate capability providers, then establish actual availability/evidence separately.",
        "Promoting a registry row into an established deployment capability.",
        "Registry/discovery only; authority and standing NONE."),
    ConceptDescription("esa", "Epistemic Situational Awareness (ESA)", ("ESA",), "esa", "ACTIVE_DERIVED",
        "Derived view of what evidence/evaluative capabilities can currently be established from governed sources.",
        "ESA is defeasible and source-bound; it can report capability/evidence posture without becoming a standing store.",
        "Not authority, permission, or a guarantee that a capability's result is established for the present subject.",
        ("JAS-S-05",), ("file:ugk/core/esa.py","file:ugk/cgp/esa"), ("ugk/core/esa.py","ugk/cgp/esa"), ("srsa","esr","jas"),
        "Use ESA to ask what can be established and retain source/provenance for each positive claim.",
        "Reading capability awareness as authorization or subject-specific standing.",
        "Derived/deafeasible awareness only; authority NONE."),
    ConceptDescription("srsa", "Situated Reliance / SRSA", ("SRSA",), "srsa", "ACTIVE_DERIVED",
        "Situated projection of what may safely be relied upon in the current frame/situation, including derived legitimacy awareness.",
        "SRSA axes are defeasible projections. LSA may light when the full LEG frame is active, but a lit axis creates no authority or standing.",
        "Not an authorization vector or permanent truth store.",
        ("SRSA-S-01","JAS-S-05"), ("invariant:SRSA-S-01","file:ugk/core/srsa.py"), ("ugk/core/srsa.py",), ("esa","jas","theta"),
        "Use SRSA to bound reliance claims in the present situation; rederive when frame/evidence changes.",
        "Treating a lit axis as permission or continuing to rely on a stale axis after the frame changes.",
        "Derived/deafeasible reliance projection only; zero authority effect."),
    ConceptDescription("cgproj", "CGProj", ("CGProj",), "projections", "DERIVED_REMOVABLE_ZERO_AUTHORITY",
        "Removable deterministic pedagogical/domain/pattern projections derived from authoritative sources.",
        "Projection data may teach/navigation the system but execution must remain constitutionally valid when projections are physically removed.",
        "Not law, standing, capability grant, or execution dependency.",
        ("JAS-S-05","PED-S-02"), ("file:ugk/projections","invariant:PED-S-02"), ("ugk/projections",), ("governed-self-description","esa"),
        "Treat projections as descriptive convenience and prove core execution without them.",
        "Allowing a projection record to become an implicit authority or hard runtime dependency.",
        "Descriptive/removable; authority and standing NONE."),
    ConceptDescription("orchestration", "Compositional orchestration", ("Orchestration",), "orchestration", "ACTIVE_ZERO_AUTHORITY_SUBSTRATE",
        "Execution substrate that applies environment-aware scheduling/checkpoint policy to an immutable governed work plan and emits terminal leaf evidence for pure aggregation.",
        "Scheduling may change how eligible work runs; COMP-S-01 forbids scheduling, interruption, resume or provider choice from changing subject, dependencies, required evidence or verdict truth conditions.",
        "Not the dormant Scale scheduler, not a semantic verifier, and not authority.",
        ("COMP-S-01",), ("invariant:COMP-S-01","file:ugk/orchestration"), ("ugk/orchestration",), ("environment-profile","resource-envelope","deep-verification-plan","verification-bundle","scale"),
        "Derive conservative policy from established/unknown environment facts, checkpoint terminal work, and aggregate only through the pure verifier.",
        "Inferring PASS/FAIL from caller lifetime, silently crossing subjects on resume, or treating provider choice as semantic.",
        "Execution strategy only; semantic/authority/standing effects NONE."),
    ConceptDescription("environment-profile", "EnvironmentProfile", ("EnvironmentProfile",), "orchestration", "ACTIVE_ZERO_AUTHORITY_SUBSTRATE",
        "Provenance-labeled description of observed, operator-declared, template-hint, and unknown execution-environment facts.",
        "Observations/declarations can establish facts; template hints can only constrain conservatively. Unknowns stay explicit and no exact timeout is invented.",
        "Not a platform contract, authority source, or permission to weaken work semantics.",
        ("COMP-S-01",), ("invariant:COMP-S-01","file:ugk/orchestration/environment.py"), ("ugk/orchestration/environment.py",), ("orchestration","resource-envelope","deep-verification-plan"),
        "Use templates only to bootstrap; prefer observations/declarations and preserve UNKNOWN when custody/budget cannot be established.",
        "Hard-coding an inferred ChatGPT timeout or claiming child-process cancellation/durability without evidence.",
        "Descriptive execution context only; zero authority/standing/semantic effect."),
    ConceptDescription("resource-envelope", "ResourceEnvelope", ("ResourceEnvelope",), "orchestration", "ACTIVE_ZERO_AUTHORITY_SUBSTRATE",
        "Declared/derived bounds around an execution attempt whose exhaustion produces an explicit unfinished HOLD.",
        "Resource exhaustion is operational state, not semantic evidence; completed admissible leaf evidence survives while remaining work stays unfinished.",
        "Not a failure verdict, success verdict, or guessed wall-clock constant.",
        ("COMP-S-01",), ("invariant:COMP-S-01","file:ugk/orchestration/policy.py"), ("ugk/orchestration/policy.py",), ("environment-profile","orchestration","verification-bundle"),
        "Represent exhaustion as HOLD_RESOURCE_ENVELOPE and resume only against exact plan/subject bindings.",
        "Translating an outer timeout into verifier FAIL/PASS or discarding already-terminal evidence.",
        "Operational bound only; no semantic, authority or standing effect."),
    ConceptDescription("deep-verification-plan", "DeepVerificationPlan / GovernedWorkPlan", ("DeepVerificationPlan","GovernedWorkPlan"), "orchestration", "ACTIVE_ZERO_AUTHORITY_SUBSTRATE",
        "Content-addressed declaration of the exact verification subject, required leaves, dependency DAG and deterministic aggregation rule.",
        "The plan fixes proof semantics before scheduling; environment policy cannot add/remove required work or change the aggregation rule.",
        "Not a schedule, result bundle, or authority grant.",
        ("COMP-S-01",), ("invariant:COMP-S-01","file:ugk/orchestration/work.py","file:ugk/orchestration/deep_plan.py"), ("ugk/orchestration/work.py","ugk/orchestration/deep_plan.py"), ("verification-bundle","resource-envelope","orchestration"),
        "Bind every leaf/checkpoint/evidence item to exact plan_root and subject_root before accepting it.",
        "Resuming evidence under a different plan/subject or letting environment constraints rewrite required leaves.",
        "Declarative proof-work semantics only; authority NONE."),
    ConceptDescription("verification-bundle", "VerificationBundle", ("VerificationBundle",), "orchestration", "ACTIVE_ZERO_AUTHORITY_SUBSTRATE",
        "Content-addressed collection of subject/plan-bound leaf evidence consumed by a pure deterministic aggregate verifier.",
        "The bundle may represent incomplete work; only all required admissible terminal PASS leaves establish conjunctive PASS.",
        "Not proof merely because it exists, and not an execution orchestrator.",
        ("COMP-S-01",), ("invariant:COMP-S-01","file:ugk/orchestration/work.py"), ("ugk/orchestration/work.py","tools/verify_deep_bundle.py"), ("deep-verification-plan","orchestration","resource-envelope"),
        "Verify roots/dependencies/terminal dispositions mechanically; never infer missing leaves from orchestration history.",
        "Rounding partial progress into PASS or accepting duplicated/stale/foreign leaf evidence.",
        "Carries evidence only; final semantics are those of its declared pure aggregation rule."),
    ConceptDescription("scale", "Scale lane", ("Scale",), "scale", "DORMANT_OPT_IN",
        "Optional dependency-aware scheduling/backpressure laboratory packaged with UGK but excluded from default execution semantics.",
        "Scale may later implement a separately admitted scheduling-provider interface, but COMP-S-01 semantics remain above and immutable across providers.",
        "Not active merely because it is installed or explained; its internal receipts are not the canonical UGK authority lineage.",
        ("COMP-S-01",), ("file:ugk/scale","invariant:COMP-S-01"), ("ugk/scale",), ("orchestration","deep-verification-plan"),
        "Keep Scale dormant unless a distinct governed integration activates it; never route default execute() through it by convenience.",
        "Documentation or orchestration reuse silently turning dormant Scale into authority-bearing infrastructure.",
        "Laboratory/dormant; authority NONE until separately governed."),
    ConceptDescription("semantic-preservation-under-decomposition", "Semantic Preservation Under Decomposition", ("COMP-S-01","SemanticPreservationUnderDecomposition"), "orchestration", "ACTIVE_CONSTITUTIONAL_MECHANISM",
        "Cross-cutting law requiring governed meaning to survive decomposition, interruption, checkpoint/resume, environment adaptation and provider substitution.",
        "Exact subject, dependency semantics, evidence/authority/standing ceilings and aggregation truth conditions are invariant while orchestration strategy may vary.",
        "Not a timeout value, shell topology, scheduler implementation, or claim that all work is safely parallelizable.",
        ("COMP-S-01",), ("invariant:COMP-S-01","adr:AD-75"), ("ugk/invariants.py","ugk/orchestration"), ("orchestration","resource-envelope","deep-verification-plan","scale"),
        "Decompose only along declared semantic conjuncts/dependencies; a composite court is not atomic merely because it is packaged as one script.",
        "Letting resource/caller behavior alter proof truth or treating an orchestration timeout as semantic failure.",
        "Constitutional semantic boundary; does not grant execution authority or activate providers."),
    ConceptDescription("agent-orientation", "Agent Orientation / Cold Boot", ("Orientation","Orient","ColdBootOrientation"), "cgp", "ACTIVE_DERIVED_ZERO_AUTHORITY",
        "Deterministic cold-boot projection that composes current identity/frame, execution-environment posture, subsystem/capability topology, deployment-state availability, epistemic/reliance boundaries, and lawful next-move classes into one agent-facing entry view.",
        "Orientation is derived from existing governed sources and explicitly carries zero authority/standing effect. Missing deployment evidence remains NOT_ESTABLISHED, while drill-down routes point to the underlying explain/health/environment surfaces rather than creating a shadow state store.",
        "Not an agent planner, standing store, admission result, authority grant, or cached replacement for the sources it summarizes.",
        ("PED-S-02","CGP-S-01","JAS-S-05"), ("invariant:PED-S-02","file:ugk/orientation.py","file:ugk/self_description.py"), ("ugk/orientation.py","ugk/cli.py","SKILL.md","README.md","docs/CAPABILITY_REGISTER.md"), ("governed-self-description","esa","srsa","esr","headless-runner","environment-profile"),
        "Use `ugk orient` at cold boot to discover the current frame, evidence topology, nonclaims and lawful frontier, then drill into source-bound explain/health/witness routes before making consequential claims or effects.",
        "Reconstructing orientation from conversational memory, silently converting unavailable state into an established claim, or allowing the orientation summary to choose/authorize an effect.",
        "Descriptive navigation only; authority, standing and effect authority NONE."),
    ConceptDescription("governed-self-description", "Governed self-description / PED-S-02", ("PED-S-02","GovernedSelfDescription"), "projections", "ACTIVE_CONSTITUTIONAL_MECHANISM",
        "Law requiring current/full pedagogical surfaces to be exact-frame-bound, source-bound, coverage-complete and explicitly non-authoritative.",
        "Projection freshness is insufficient when the source model is undercovered; the modeled pedagogical concept surface must itself close over the current architecture it claims to teach.",
        "Not a declaration that documentation becomes law or authority.",
        ("PED-S-02",), ("invariant:PED-S-02","file:ugk/self_description.py"), ("ugk/self_description.py","README.md","GLOSSARY.md","IMPLEMENTATION_CODEX.md","INVARIANT_TAXONOMY.md"), ("cgproj","ctr","environment-profile"),
        "Generate current surfaces from the modeled current frame/concept registry and fail closed when a required concept or frame pin drifts.",
        "A perfectly regenerated but semantically incomplete source registry producing a false-green current/full projection.",
        "Descriptive/pedagogical governance only; does not itself grant authority or standing."),
)


def concept_map() -> dict[str, ConceptDescription]:
    return {c.concept_id: c for c in CONCEPTS}


def concept_ids() -> tuple[str, ...]:
    return tuple(sorted(c.concept_id for c in CONCEPTS))


def concept_alias_map() -> dict[str, str]:
    out: dict[str, str] = {}
    for c in CONCEPTS:
        for key in (c.concept_id, c.name, *c.aliases):
            out[key.lower()] = c.concept_id
    return out


def current_frame() -> dict[str, str]:
    """Exact descriptive frame binding for current pedagogical projections."""
    import hashlib, json
    root = Path(__file__).resolve().parents[1]
    law = hashlib.sha256((root / "ugk/invariants.py").read_bytes()).hexdigest()
    ledger = json.loads((root / "ugk/amendment_ledger.json").read_text(encoding="utf-8"))
    head = ledger[-1]["amendment_hash"] if ledger else ""
    frame_id = hashlib.sha256(("UGK.PEDAGOGICAL_FRAME.v1\0" + law + "\0" + head).encode()).hexdigest()
    return {"law_hash": law, "amendment_head": head, "frame_id": frame_id}


def explain_concept(concept_id: str) -> str:
    c = concept_map()[concept_id]
    return (
        f"Concept: {c.concept_id}\n"
        f"Name: {c.name}\n"
        f"Subsystem: {c.subsystem_id}\n"
        f"Status: {c.status}\n"
        f"Definition: {c.definition}\n"
        f"Physics: {c.constitutional_physics}\n"
        f"Not this: {c.what_it_is_not}\n"
        f"Constitutional basis: {', '.join(c.constitutional_basis) or 'none'}\n"
        f"Sources: {', '.join(c.source_refs)}\n"
        f"Implementation: {', '.join(c.implementation_surfaces)}\n"
        f"Operational rule: {c.operational_rule}\n"
        f"Failure mode: {c.failure_mode}\n"
        f"Claim ceiling: {c.claim_ceiling}\n"
        f"Related: {', '.join(c.related) or 'none'}\n"
        "Projection: descriptive only; discoverability grants no authority or standing.\n"
    )


# Human-facing explain aliases resolve to distinct pedagogical concepts, not generic subsystems.
EXPLAIN_ALIASES: dict[str, str] = {
    'ASR': 'asr',
    'Theta': 'theta',
    'rank_Theta': 'theta',
    'ASRClosure': 'asr-closure',
    'Refounding': 'refounding',
    'JAS': 'jas',
    'JointAdmission': 'jas',
    'GOORRT': 'goorrt',
    'GSOL': 'gsol',
    'HeadlessRunner': 'headless-runner',
    'CTR': 'ctr',
    'ESR': 'esr',
    'ESA': 'esa',
    'SRSA': 'srsa',
    'CGProj': 'cgproj',
    'Orchestration': 'orchestration',
    'EnvironmentProfile': 'environment-profile',
    'ResourceEnvelope': 'resource-envelope',
    'DeepVerificationPlan': 'deep-verification-plan',
    'GovernedWorkPlan': 'deep-verification-plan',
    'VerificationBundle': 'verification-bundle',
    'Scale': 'scale',
    'COMP-S-01': 'semantic-preservation-under-decomposition',
    'PED-S-02': 'governed-self-description',
    'SemanticPreservationUnderDecomposition': 'semantic-preservation-under-decomposition',
    'GovernedSelfDescription': 'governed-self-description',
    'Orientation': 'agent-orientation',
    'Orient': 'agent-orientation',
    'ColdBootOrientation': 'agent-orientation',
}


def subsystem_map() -> dict[str, SubsystemDescription]:
    return {s.subsystem_id: s for s in SUBSYSTEMS}


def subsystem_ids() -> tuple[str, ...]:
    return tuple(sorted(s.subsystem_id for s in SUBSYSTEMS))


def capability_records() -> list[dict]:
    """Return the current descriptive capability index.

    Capability availability is not authority.  ESR entries are filtered to their UGK realization
    status when present; kernel KCaps are independently listed.
    """
    out: list[dict] = []
    from ugk.core.esa import ESA_KERNEL_CAPS
    for cap_id, cap in sorted(ESA_KERNEL_CAPS.items()):
        out.append({
            "capability_id": cap_id,
            "name": cap.name,
            "provider": "ugk.core.esa",
            "status": "ACTIVE_KERNEL_SELF_CHECK",
            "authority_effect": "NONE",
            "standing_effect": "OBSERVATION_ONLY",
            "description": cap.description,
            "evidence": cap.evidence_method,
        })
    from ugk.cgp.esr import REGISTRY
    for cap_id, entry in sorted(REGISTRY.items()):
        ugk_real = (entry.get("realizations") or {}).get("UGK")
        status = (ugk_real or {}).get("status", "DECLARED_NO_UGK_REALIZATION")
        out.append({
            "capability_id": cap_id,
            "name": entry["name"],
            "provider": "ugk.cgp.esr",
            "status": status,
            "authority_effect": "NONE_BY_REGISTRY_DECLARATION",
            "standing_effect": "EVIDENCE_CLASS_DEPENDENT",
            "description": entry["abstract"],
            "evidence": entry["evidence"],
        })
    return out


def explain_subsystem(subsystem_id: str) -> str:
    s = subsystem_map()[subsystem_id]
    lines = [
        f"Subsystem: {s.subsystem_id}",
        f"  Name:        {s.name}",
        f"  Status:      {s.status}",
        f"  Role:        {s.role}",
        f"  Authority:   {s.authority_effect}",
        f"  Standing:    {s.standing_effect}",
        f"  Sources:     {', '.join(s.source_refs)}",
        f"  Boundary:    {s.boundary}",
        "  Projection:  descriptive only; discoverable != authorized",
    ]
    return "\n".join(lines) + "\n"


def explain_capability(capability_id: str) -> str:
    records = {r["capability_id"]: r for r in capability_records()}
    if capability_id not in records:
        # Accept historical ESR aliases through its canonicalizer.
        try:
            from ugk.cgp.esr import canonicalize_cap_id
            capability_id = canonicalize_cap_id(capability_id)
        except Exception:
            raise KeyError(capability_id)
    r = records[capability_id]
    return "\n".join([
        f"Capability: {r['capability_id']}",
        f"  Name:        {r['name']}",
        f"  Provider:    {r['provider']}",
        f"  Status:      {r['status']}",
        f"  Authority:   {r['authority_effect']}",
        f"  Standing:    {r['standing_effect']}",
        f"  Description: {r['description']}",
        f"  Evidence:    {r['evidence']}",
        "  Boundary:    capability discovery is descriptive; it never grants authority",
    ]) + "\n"


__all__ = [
    "SubsystemDescription", "SUBSYSTEMS", "ConceptDescription", "CONCEPTS", "EXPLAIN_ALIASES", "subsystem_map", "subsystem_ids", "concept_map", "concept_ids", "concept_alias_map", "current_frame", "explain_concept",
    "capability_records", "explain_subsystem", "explain_capability",
]
