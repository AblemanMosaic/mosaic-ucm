# UGK Implementation Codex

**Current modeled concepts are generated from `ugk.self_description.CONCEPTS` and bound to the exact current pedagogical frame.** Supplemental legacy navigation is retained below for implementation history. This document is descriptive navigation, not law, standing, or authority.

Current frame: `d6a527dcc2431e8fd4febd931f3e4d37d27ba31c51ab6bf024b63096166f5a6d`  
Law: `9e3cc389d9ad28c8f17d1ebd305bebb62ea86e5fc067ed44be5482d3d9abeedf`  
Amendment head: `f2497dabeff53a6decf19a96bf0b7bd7d59f7a9cb278e9b42cb2cfa21dd10939`  
Modeled current concepts: **22**

## Current modeled concepts

### agent-orientation

```json
{"agent_operational_rule":"Use `ugk orient` at cold boot to discover the current frame, evidence topology, nonclaims and lawful frontier, then drill into source-bound explain/health/witness routes before making consequential claims or effects.","claim_ceiling":"Descriptive navigation only; authority, standing and effect authority NONE.","common_failure_mode":"Reconstructing orientation from conversational memory, silently converting unavailable state into an established claim, or allowing the orientation summary to choose/authorize an effect.","concept_id":"agent-orientation","concept_name":"Agent Orientation / Cold Boot","constitutional_basis":["PED-S-02","CGP-S-01","JAS-S-05"],"freshness_owner":"ugk.self_description.CONCEPTS","implementation_surfaces":["ugk/orientation.py","ugk/cli.py","SKILL.md","README.md","docs/CAPABILITY_REGISTER.md"],"instantiates":"Orientation is derived from existing governed sources and explicitly carries zero authority/standing effect. Missing deployment evidence remains NOT_ESTABLISHED, while drill-down routes point to the underlying explain/health/environment surfaces rather than creating a shadow state store.","last_verified_frame":"d6a527dcc2431e8fd4febd931f3e4d37d27ba31c51ab6bf024b63096166f5a6d","modeled_current_concept":true,"related":["governed-self-description","esa","srsa","esr","headless-runner","environment-profile"],"role_in_substrate":"Deterministic cold-boot projection that composes current identity/frame, execution-environment posture, subsystem/capability topology, deployment-state availability, epistemic/reliance boundaries, and lawful next-move classes into one agent-facing entry view.","source_refs":["invariant:PED-S-02","file:ugk/orientation.py","file:ugk/self_description.py"],"status":"live","subsystem_id":"cgp","what_it_is_not":"Not an agent planner, standing store, admission result, authority grant, or cached replacement for the sources it summarizes."}
```

### asr

```json
{"agent_operational_rule":"Require the exact ASR disposition when the active law requires exact proof; infeasible exact search is NOT_ESTABLISHED rather than approximate PASS.","claim_ceiling":"May characterize anti-self-ratification standing conditions; does not itself authorize or activate a transition.","common_failure_mode":"Accepting a claim because some independent support exists while a subject-only sufficient route remains.","concept_id":"asr","concept_name":"Anti-Self-Ratification (ASR)","constitutional_basis":["LEG-S-01","LEG-S-03"],"freshness_owner":"ugk.self_description.CONCEPTS","implementation_surfaces":["ugk/assurance/asr.py"],"instantiates":"Protected standing refuses when any subject-only sufficient route remains; the existence of a separate independent route does not erase that self-ratifying alternative.","last_verified_frame":"d6a527dcc2431e8fd4febd931f3e4d37d27ba31c51ab6bf024b63096166f5a6d","modeled_current_concept":true,"related":["theta","asr-closure","jas"],"role_in_substrate":"Exact test for whether a protected standing claim still has a sufficient route controlled only by the subject whose standing is at issue.","source_refs":["invariant:LEG-S-01","file:ugk/assurance/asr.py"],"status":"live","subsystem_id":"legitimacy","what_it_is_not":"Not a quorum, confidence score, independence-presence test, or permission grant."}
```

### asr-closure

```json
{"agent_operational_rule":"Carry ASRClosure only through its governed admission path and preserve its exact subject/frame bindings.","claim_ceiling":"May establish the declared legitimacy closure result; activation/authority remains separately governed.","common_failure_mode":"Reusing closure from another subject/frame or treating closure existence as activation.","concept_id":"asr-closure","concept_name":"ASRClosure","constitutional_basis":["LEG-S-01","LEG-S-05"],"freshness_owner":"ugk.self_description.CONCEPTS","implementation_surfaces":["ugk/legitimacy"],"instantiates":"Closure is valid only over the declared subject/evidence topology and exact proof posture required by law.","last_verified_frame":"d6a527dcc2431e8fd4febd931f3e4d37d27ba31c51ab6bf024b63096166f5a6d","modeled_current_concept":true,"related":["asr","theta","refounding"],"role_in_substrate":"The governed closure condition that packages exact anti-self-ratification analysis into a subject-bound legitimacy result.","source_refs":["invariant:LEG-S-05","file:ugk/legitimacy"],"status":"live","subsystem_id":"legitimacy","what_it_is_not":"Not a bypass around JAS, an activation act, or a substitute for evidence admission."}
```

### cgproj

```json
{"agent_operational_rule":"Treat projections as descriptive convenience and prove core execution without them.","claim_ceiling":"Descriptive/removable; authority and standing NONE.","common_failure_mode":"Allowing a projection record to become an implicit authority or hard runtime dependency.","concept_id":"cgproj","concept_name":"CGProj","constitutional_basis":["JAS-S-05","PED-S-02"],"freshness_owner":"ugk.self_description.CONCEPTS","implementation_surfaces":["ugk/projections"],"instantiates":"Projection data may teach/navigation the system but execution must remain constitutionally valid when projections are physically removed.","last_verified_frame":"d6a527dcc2431e8fd4febd931f3e4d37d27ba31c51ab6bf024b63096166f5a6d","modeled_current_concept":true,"related":["governed-self-description","esa"],"role_in_substrate":"Removable deterministic pedagogical/domain/pattern projections derived from authoritative sources.","source_refs":["file:ugk/projections","invariant:PED-S-02"],"status":"live","subsystem_id":"projections","what_it_is_not":"Not law, standing, capability grant, or execution dependency."}
```

### ctr

```json
{"agent_operational_rule":"Use CTR to detect unmapped/unproven obligations and require the referenced evidence to establish them.","claim_ceiling":"Coverage/traceability claim only; no authority or automatic satisfaction.","common_failure_mode":"Equating traceability coverage with semantic conformance.","concept_id":"ctr","concept_name":"Constitutional Traceability Register (CTR)","constitutional_basis":["CTR-S-01","CTR-S-07"],"freshness_owner":"ugk.self_description.CONCEPTS","implementation_surfaces":["ugk/cgp/ctr"],"instantiates":"CTR can expose missing correspondence; seeing a mapping does not itself satisfy the mapped obligation.","last_verified_frame":"d6a527dcc2431e8fd4febd931f3e4d37d27ba31c51ab6bf024b63096166f5a6d","modeled_current_concept":true,"related":["esr","headless-runner","governed-self-description"],"role_in_substrate":"Traceability and coverage surface connecting governed obligations to realizations and evidence.","source_refs":["invariant:CTR-S-01","file:ugk/cgp/ctr"],"status":"live","subsystem_id":"ctr","what_it_is_not":"Not an authority ledger or proof that a referenced implementation is correct."}
```

### deep-verification-plan

```json
{"agent_operational_rule":"Bind every leaf/checkpoint/evidence item to exact plan_root and subject_root before accepting it.","claim_ceiling":"Declarative proof-work semantics only; authority NONE.","common_failure_mode":"Resuming evidence under a different plan/subject or letting environment constraints rewrite required leaves.","concept_id":"deep-verification-plan","concept_name":"DeepVerificationPlan / GovernedWorkPlan","constitutional_basis":["COMP-S-01"],"freshness_owner":"ugk.self_description.CONCEPTS","implementation_surfaces":["ugk/orchestration/work.py","ugk/orchestration/deep_plan.py"],"instantiates":"The plan fixes proof semantics before scheduling; environment policy cannot add/remove required work or change the aggregation rule.","last_verified_frame":"d6a527dcc2431e8fd4febd931f3e4d37d27ba31c51ab6bf024b63096166f5a6d","modeled_current_concept":true,"related":["verification-bundle","resource-envelope","orchestration"],"role_in_substrate":"Content-addressed declaration of the exact verification subject, required leaves, dependency DAG and deterministic aggregation rule.","source_refs":["invariant:COMP-S-01","file:ugk/orchestration/work.py","file:ugk/orchestration/deep_plan.py"],"status":"live","subsystem_id":"orchestration","what_it_is_not":"Not a schedule, result bundle, or authority grant."}
```

### environment-profile

```json
{"agent_operational_rule":"Use templates only to bootstrap; prefer observations/declarations and preserve UNKNOWN when custody/budget cannot be established.","claim_ceiling":"Descriptive execution context only; zero authority/standing/semantic effect.","common_failure_mode":"Hard-coding an inferred ChatGPT timeout or claiming child-process cancellation/durability without evidence.","concept_id":"environment-profile","concept_name":"EnvironmentProfile","constitutional_basis":["COMP-S-01"],"freshness_owner":"ugk.self_description.CONCEPTS","implementation_surfaces":["ugk/orchestration/environment.py"],"instantiates":"Observations/declarations can establish facts; template hints can only constrain conservatively. Unknowns stay explicit and no exact timeout is invented.","last_verified_frame":"d6a527dcc2431e8fd4febd931f3e4d37d27ba31c51ab6bf024b63096166f5a6d","modeled_current_concept":true,"related":["orchestration","resource-envelope","deep-verification-plan"],"role_in_substrate":"Provenance-labeled description of observed, operator-declared, template-hint, and unknown execution-environment facts.","source_refs":["invariant:COMP-S-01","file:ugk/orchestration/environment.py"],"status":"live","subsystem_id":"orchestration","what_it_is_not":"Not a platform contract, authority source, or permission to weaken work semantics."}
```

### esa

```json
{"agent_operational_rule":"Use ESA to ask what can be established and retain source/provenance for each positive claim.","claim_ceiling":"Derived/deafeasible awareness only; authority NONE.","common_failure_mode":"Reading capability awareness as authorization or subject-specific standing.","concept_id":"esa","concept_name":"Epistemic Situational Awareness (ESA)","constitutional_basis":["JAS-S-05"],"freshness_owner":"ugk.self_description.CONCEPTS","implementation_surfaces":["ugk/core/esa.py","ugk/cgp/esa"],"instantiates":"ESA is defeasible and source-bound; it can report capability/evidence posture without becoming a standing store.","last_verified_frame":"d6a527dcc2431e8fd4febd931f3e4d37d27ba31c51ab6bf024b63096166f5a6d","modeled_current_concept":true,"related":["srsa","esr","jas"],"role_in_substrate":"Derived view of what evidence/evaluative capabilities can currently be established from governed sources.","source_refs":["file:ugk/core/esa.py","file:ugk/cgp/esa"],"status":"live","subsystem_id":"esa","what_it_is_not":"Not authority, permission, or a guarantee that a capability's result is established for the present subject."}
```

### esr

```json
{"agent_operational_rule":"Use ESR to find candidate capability providers, then establish actual availability/evidence separately.","claim_ceiling":"Registry/discovery only; authority and standing NONE.","common_failure_mode":"Promoting a registry row into an established deployment capability.","concept_id":"esr","concept_name":"ESR capability registry","constitutional_basis":["CGP-S-01"],"freshness_owner":"ugk.self_description.CONCEPTS","implementation_surfaces":["ugk/cgp/esr"],"instantiates":"Registry presence establishes discoverability metadata, not deployment availability, standing, or permission.","last_verified_frame":"d6a527dcc2431e8fd4febd931f3e4d37d27ba31c51ab6bf024b63096166f5a6d","modeled_current_concept":true,"related":["esa","ctr","headless-runner"],"role_in_substrate":"Machine-readable registry of CGP evidence/specification capabilities and their classes/providers.","source_refs":["file:ugk/cgp/esr"],"status":"live","subsystem_id":"esr","what_it_is_not":"Not proof that a capability is currently realized or admissible."}
```

### goorrt

```json
{"agent_operational_rule":"Treat GOORRT output as proposed semantic evidence and route consequential transitions back through admission.","claim_ceiling":"Semantic finding only; zero direct admission or activation authority.","common_failure_mode":"Letting a semantically persuasive GOORRT finding acquire activation authority by provenance alone.","concept_id":"goorrt","concept_name":"GOORRT","constitutional_basis":["JAS-S-05"],"freshness_owner":"ugk.self_description.CONCEPTS","implementation_surfaces":["construction/goorrt_joint_admission","ugk/joint_admission"],"instantiates":"GOORRT findings are subject-bound semantic evidence with may_admit=false and may_activate=false until returned through UGK admission.","last_verified_frame":"d6a527dcc2431e8fd4febd931f3e4d37d27ba31c51ab6bf024b63096166f5a6d","modeled_current_concept":true,"related":["gsol","jas","ctr"],"role_in_substrate":"Read/reconstruct/propose semantic frontier that can expose governed transition evidence without directly admitting it.","source_refs":["file:construction/goorrt_joint_admission","file:ugk/joint_admission"],"status":"live","subsystem_id":"goorrt-gsol","what_it_is_not":"Not an authority source, executor, or self-ratifying semantic oracle."}
```

### governed-self-description

```json
{"agent_operational_rule":"Generate current surfaces from the modeled current frame/concept registry and fail closed when a required concept or frame pin drifts.","claim_ceiling":"Descriptive/pedagogical governance only; does not itself grant authority or standing.","common_failure_mode":"A perfectly regenerated but semantically incomplete source registry producing a false-green current/full projection.","concept_id":"governed-self-description","concept_name":"Governed self-description / PED-S-02","constitutional_basis":["PED-S-02"],"freshness_owner":"ugk.self_description.CONCEPTS","implementation_surfaces":["ugk/self_description.py","README.md","GLOSSARY.md","IMPLEMENTATION_CODEX.md","INVARIANT_TAXONOMY.md"],"instantiates":"Projection freshness is insufficient when the source model is undercovered; the modeled pedagogical concept surface must itself close over the current architecture it claims to teach.","last_verified_frame":"d6a527dcc2431e8fd4febd931f3e4d37d27ba31c51ab6bf024b63096166f5a6d","modeled_current_concept":true,"related":["cgproj","ctr","environment-profile"],"role_in_substrate":"Law requiring current/full pedagogical surfaces to be exact-frame-bound, source-bound, coverage-complete and explicitly non-authoritative.","source_refs":["invariant:PED-S-02","file:ugk/self_description.py"],"status":"live","subsystem_id":"projections","what_it_is_not":"Not a declaration that documentation becomes law or authority."}
```

### gsol

```json
{"agent_operational_rule":"Use GSOL to make semantic transitions explicit; do not infer execution/admission from a valid semantic expression.","claim_ceiling":"May describe governed semantic transitions; has zero direct effect/admission authority.","common_failure_mode":"Confusing semantic well-formedness with admissibility or effect authority.","concept_id":"gsol","concept_name":"GSOL","constitutional_basis":["JAS-S-05"],"freshness_owner":"ugk.self_description.CONCEPTS","implementation_surfaces":["construction/goorrt_joint_admission"],"instantiates":"GSOL gives transitions a typed semantic form while UGK remains the authority/admission boundary.","last_verified_frame":"d6a527dcc2431e8fd4febd931f3e4d37d27ba31c51ab6bf024b63096166f5a6d","modeled_current_concept":true,"related":["goorrt","jas"],"role_in_substrate":"Governed semantic operation/transition grammar used to describe subject-bound semantic state changes and propositions.","source_refs":["file:construction/goorrt_joint_admission","file:ugk/joint_admission"],"status":"live","subsystem_id":"goorrt-gsol","what_it_is_not":"Not the receipt chain, an execution scheduler, or a grant of authority."}
```

### headless-runner

```json
{"agent_operational_rule":"Prefer the runner to prose inference when direct evidence can be produced, then admit/rely on that evidence only under its declared rules.","claim_ceiling":"Evidence instrument only; no authority by presence.","common_failure_mode":"Treating runner availability or a scenario PASS as constitutional authority.","concept_id":"headless-runner","concept_name":"HeadlessRunner","constitutional_basis":["CGP-S-01","CGP-S-03"],"freshness_owner":"ugk.self_description.CONCEPTS","implementation_surfaces":["ugk/cgp/runner","ugk/testing/headless_runner.py"],"instantiates":"The runner acquires evidence through declared interfaces; results keep their ordinary evidence/admission ceilings.","last_verified_frame":"d6a527dcc2431e8fd4febd931f3e4d37d27ba31c51ab6bf024b63096166f5a6d","modeled_current_concept":true,"related":["ctr","esr","esa"],"role_in_substrate":"Reference CGP evidence runner for scenarios, batches, gates, sweeps, checkpoints, fingerprints, receipt deltas and anomaly evidence.","source_refs":["file:ugk/cgp/runner","file:ugk/testing/headless_runner.py"],"status":"live","subsystem_id":"headless-runner","what_it_is_not":"Not an authority store, truth oracle, or substitute for canonical receipt verification."}
```

### jas

```json
{"agent_operational_rule":"Use JAS only where joint_admission_required is declared and keep each admission dimension subject-bound.","claim_ceiling":"May describe/compute marked-operation admission; does not widen the marked operation set.","common_failure_mode":"Combining evidence/authority/effect claims from different subjects or treating a lit projection as admission.","concept_id":"jas","concept_name":"Joint Admission (JAS)","constitutional_basis":["JAS-S-01","JAS-S-05","JAS-S-06"],"freshness_owner":"ugk.self_description.CONCEPTS","implementation_surfaces":["ugk/joint_admission"],"instantiates":"A protected operation may proceed only when all required JAS dimensions are established for the same subject; projection or evidence presence alone cannot satisfy the product.","last_verified_frame":"d6a527dcc2431e8fd4febd931f3e4d37d27ba31c51ab6bf024b63096166f5a6d","modeled_current_concept":true,"related":["asr","esa","srsa"],"role_in_substrate":"Subject-fibered product admission that keeps epistemic standing, constitutional authority, and effect authority distinct for marked operations.","source_refs":["invariant:JAS-S-01","file:ugk/joint_admission"],"status":"live","subsystem_id":"joint-admission","what_it_is_not":"Not a global wrapper over every legacy execute path and not a standing store."}
```

### orchestration

```json
{"agent_operational_rule":"Derive conservative policy from established/unknown environment facts, checkpoint terminal work, and aggregate only through the pure verifier.","claim_ceiling":"Execution strategy only; semantic/authority/standing effects NONE.","common_failure_mode":"Inferring PASS/FAIL from caller lifetime, silently crossing subjects on resume, or treating provider choice as semantic.","concept_id":"orchestration","concept_name":"Compositional orchestration","constitutional_basis":["COMP-S-01"],"freshness_owner":"ugk.self_description.CONCEPTS","implementation_surfaces":["ugk/orchestration"],"instantiates":"Scheduling may change how eligible work runs; COMP-S-01 forbids scheduling, interruption, resume or provider choice from changing subject, dependencies, required evidence or verdict truth conditions.","last_verified_frame":"d6a527dcc2431e8fd4febd931f3e4d37d27ba31c51ab6bf024b63096166f5a6d","modeled_current_concept":true,"related":["environment-profile","resource-envelope","deep-verification-plan","verification-bundle","scale"],"role_in_substrate":"Execution substrate that applies environment-aware scheduling/checkpoint policy to an immutable governed work plan and emits terminal leaf evidence for pure aggregation.","source_refs":["invariant:COMP-S-01","file:ugk/orchestration"],"status":"live","subsystem_id":"orchestration","what_it_is_not":"Not the dormant Scale scheduler, not a semantic verifier, and not authority."}
```

### refounding

```json
{"agent_operational_rule":"Treat Era/Refounding as a protected transition requiring its declared legitimacy and admission evidence.","claim_ceiling":"May describe the protected refounding transition; cannot initiate or ratify it by description.","common_failure_mode":"Using current-frame authority to silently validate a transition whose legitimacy basis changes the current frame itself.","concept_id":"refounding","concept_name":"Era / Refounding","constitutional_basis":["LEG-S-04","LEG-S-05"],"freshness_owner":"ugk.self_description.CONCEPTS","implementation_surfaces":["ugk/legitimacy"],"instantiates":"Refounding changes the legitimacy frame through an explicit governed transition rather than allowing the current subject to silently crown its successor.","last_verified_frame":"d6a527dcc2431e8fd4febd931f3e4d37d27ba31c51ab6bf024b63096166f5a6d","modeled_current_concept":true,"related":["theta","asr-closure","jas"],"role_in_substrate":"Governed boundary for reflexive constitutional succession when ordinary standing cannot safely ratify its own basis.","source_refs":["invariant:LEG-S-05","file:ugk/legitimacy"],"status":"live","subsystem_id":"legitimacy","what_it_is_not":"Not an ordinary config edit, release bump, or emergency self-authorization."}
```

### resource-envelope

```json
{"agent_operational_rule":"Represent exhaustion as HOLD_RESOURCE_ENVELOPE and resume only against exact plan/subject bindings.","claim_ceiling":"Operational bound only; no semantic, authority or standing effect.","common_failure_mode":"Translating an outer timeout into verifier FAIL/PASS or discarding already-terminal evidence.","concept_id":"resource-envelope","concept_name":"ResourceEnvelope","constitutional_basis":["COMP-S-01"],"freshness_owner":"ugk.self_description.CONCEPTS","implementation_surfaces":["ugk/orchestration/policy.py"],"instantiates":"Resource exhaustion is operational state, not semantic evidence; completed admissible leaf evidence survives while remaining work stays unfinished.","last_verified_frame":"d6a527dcc2431e8fd4febd931f3e4d37d27ba31c51ab6bf024b63096166f5a6d","modeled_current_concept":true,"related":["environment-profile","orchestration","verification-bundle"],"role_in_substrate":"Declared/derived bounds around an execution attempt whose exhaustion produces an explicit unfinished HOLD.","source_refs":["invariant:COMP-S-01","file:ugk/orchestration/policy.py"],"status":"live","subsystem_id":"orchestration","what_it_is_not":"Not a failure verdict, success verdict, or guessed wall-clock constant."}
```

### scale

```json
{"agent_operational_rule":"Keep Scale dormant unless a distinct governed integration activates it; never route default execute() through it by convenience.","claim_ceiling":"Laboratory/dormant; authority NONE until separately governed.","common_failure_mode":"Documentation or orchestration reuse silently turning dormant Scale into authority-bearing infrastructure.","concept_id":"scale","concept_name":"Scale lane","constitutional_basis":["COMP-S-01"],"freshness_owner":"ugk.self_description.CONCEPTS","implementation_surfaces":["ugk/scale"],"instantiates":"Scale may later implement a separately admitted scheduling-provider interface, but COMP-S-01 semantics remain above and immutable across providers.","last_verified_frame":"d6a527dcc2431e8fd4febd931f3e4d37d27ba31c51ab6bf024b63096166f5a6d","modeled_current_concept":true,"related":["orchestration","deep-verification-plan"],"role_in_substrate":"Optional dependency-aware scheduling/backpressure laboratory packaged with UGK but excluded from default execution semantics.","source_refs":["file:ugk/scale","invariant:COMP-S-01"],"status":"dormant","subsystem_id":"scale","what_it_is_not":"Not active merely because it is installed or explained; its internal receipts are not the canonical UGK authority lineage."}
```

### semantic-preservation-under-decomposition

```json
{"agent_operational_rule":"Decompose only along declared semantic conjuncts/dependencies; a composite court is not atomic merely because it is packaged as one script.","claim_ceiling":"Constitutional semantic boundary; does not grant execution authority or activate providers.","common_failure_mode":"Letting resource/caller behavior alter proof truth or treating an orchestration timeout as semantic failure.","concept_id":"semantic-preservation-under-decomposition","concept_name":"Semantic Preservation Under Decomposition","constitutional_basis":["COMP-S-01"],"freshness_owner":"ugk.self_description.CONCEPTS","implementation_surfaces":["ugk/invariants.py","ugk/orchestration"],"instantiates":"Exact subject, dependency semantics, evidence/authority/standing ceilings and aggregation truth conditions are invariant while orchestration strategy may vary.","last_verified_frame":"d6a527dcc2431e8fd4febd931f3e4d37d27ba31c51ab6bf024b63096166f5a6d","modeled_current_concept":true,"related":["orchestration","resource-envelope","deep-verification-plan","scale"],"role_in_substrate":"Cross-cutting law requiring governed meaning to survive decomposition, interruption, checkpoint/resume, environment adaptation and provider substitution.","source_refs":["invariant:COMP-S-01","adr:AD-75"],"status":"live","subsystem_id":"orchestration","what_it_is_not":"Not a timeout value, shell topology, scheduler implementation, or claim that all work is safely parallelizable."}
```

### srsa

```json
{"agent_operational_rule":"Use SRSA to bound reliance claims in the present situation; rederive when frame/evidence changes.","claim_ceiling":"Derived/deafeasible reliance projection only; zero authority effect.","common_failure_mode":"Treating a lit axis as permission or continuing to rely on a stale axis after the frame changes.","concept_id":"srsa","concept_name":"Situated Reliance / SRSA","constitutional_basis":["SRSA-S-01","JAS-S-05"],"freshness_owner":"ugk.self_description.CONCEPTS","implementation_surfaces":["ugk/core/srsa.py"],"instantiates":"SRSA axes are defeasible projections. LSA may light when the full LEG frame is active, but a lit axis creates no authority or standing.","last_verified_frame":"d6a527dcc2431e8fd4febd931f3e4d37d27ba31c51ab6bf024b63096166f5a6d","modeled_current_concept":true,"related":["esa","jas","theta"],"role_in_substrate":"Situated projection of what may safely be relied upon in the current frame/situation, including derived legitimacy awareness.","source_refs":["invariant:SRSA-S-01","file:ugk/core/srsa.py"],"status":"live","subsystem_id":"srsa","what_it_is_not":"Not an authorization vector or permanent truth store."}
```

### theta

```json
{"agent_operational_rule":"Use Theta/control-domain structure as input to legitimacy analysis; do not infer authority from topological independence.","claim_ceiling":"May describe control-domain independence topology only; grants no standing or authority.","common_failure_mode":"Treating a numerically higher rank_Theta as permission or as proof that every sufficient route is independent.","concept_id":"theta","concept_name":"Theta control-domain topology","constitutional_basis":["LEG-S-01","LEG-S-02"],"freshness_owner":"ugk.self_description.CONCEPTS","implementation_surfaces":["ugk/legitimacy"],"instantiates":"Theta describes who controls the evidence and admissible support structure; rank_Theta is a derived property of that topology, not an authority rank.","last_verified_frame":"d6a527dcc2431e8fd4febd931f3e4d37d27ba31c51ab6bf024b63096166f5a6d","modeled_current_concept":true,"related":["asr","asr-closure","refounding"],"role_in_substrate":"The modeled control-domain topology over evidence/providers used to determine which routes can establish a protected claim without collapsing into subject control.","source_refs":["invariant:LEG-S-01","file:ugk/legitimacy"],"status":"live","subsystem_id":"legitimacy","what_it_is_not":"Not ASR itself, not an institutional prestige score, and not an authority hierarchy."}
```

### verification-bundle

```json
{"agent_operational_rule":"Verify roots/dependencies/terminal dispositions mechanically; never infer missing leaves from orchestration history.","claim_ceiling":"Carries evidence only; final semantics are those of its declared pure aggregation rule.","common_failure_mode":"Rounding partial progress into PASS or accepting duplicated/stale/foreign leaf evidence.","concept_id":"verification-bundle","concept_name":"VerificationBundle","constitutional_basis":["COMP-S-01"],"freshness_owner":"ugk.self_description.CONCEPTS","implementation_surfaces":["ugk/orchestration/work.py","tools/verify_deep_bundle.py"],"instantiates":"The bundle may represent incomplete work; only all required admissible terminal PASS leaves establish conjunctive PASS.","last_verified_frame":"d6a527dcc2431e8fd4febd931f3e4d37d27ba31c51ab6bf024b63096166f5a6d","modeled_current_concept":true,"related":["deep-verification-plan","orchestration","resource-envelope"],"role_in_substrate":"Content-addressed collection of subject/plan-bound leaf evidence consumed by a pure deterministic aggregate verifier.","source_refs":["invariant:COMP-S-01","file:ugk/orchestration/work.py"],"status":"live","subsystem_id":"orchestration","what_it_is_not":"Not proof merely because it exists, and not an execution orchestrator."}
```

## Supplemental legacy implementation navigation

These entries remain useful navigation/provenance. They are not the completeness oracle for the current pedagogical surface.

### amendment-ledger

```json
{"agent_operational_rule":"Treat law/schema/legend moves as amendment-governed unless explicitly proven frame-stationary.","claim_ceiling":"May cite ledger-backed frame succession; may not infer unrecorded amendments.","common_failure_mode":"Calling a release docs-only while quietly moving a frame leg.","concept_id":"amendment-ledger","concept_name":"Amendment Ledger","freshness_owner":"release-lane author","implementation_surfaces":["ugk/amendment.py","ugk/amendment_ledger.json","ugk/conformance/amendment_model_gate.py","ugk/conformance/amendment_admissibility_gate.py"],"instantiates":"constitutional frame succession evidence","last_verified_release":"r174","related":["proof-model-b","release-certification-stack"],"role_in_substrate":"Append-only record of frame-moving constitutional amendments and successor hashes.","source_refs":["invariant:AMD-S-03","release:r165"],"status":"live","what_it_is_not":"Not a mutable changelog and not a substitute for release certification."}
```

### bridge-binding

```json
{"agent_operational_rule":"Keep MCIR representation and SMH resolution read-only evidence, never authority.","claim_ceiling":"May claim committed bridge-surface validation; may not claim embedded external semantics.","common_failure_mode":"Importing external artifact bodies or treating resolver success as governance authority.","concept_id":"bridge-binding","concept_name":"BRIDGE-BINDING Verification Boundary","freshness_owner":"release-lane author","implementation_surfaces":["ugk/storage/bridge_binding.py","ugk/conformance/bridge_binding_gate.py","ugk/conformance/bridge_surface_gate.py"],"instantiates":"bridge surface integrity rule","last_verified_release":"r174","related":["native-bridge","mcir-smh-resolver-boundary"],"role_in_substrate":"Resolver-parameterized validity rule for committed v8 BridgeRecord surfaces.","source_refs":["invariant:BRIDGE-BINDING","release:r165"],"status":"live","what_it_is_not":"Not embedded MCIR/SMH authority and not kernel-owned semantic resolution."}
```

### ck-canon-float-ban

```json
{"agent_operational_rule":"Treat as roadmap guidance until a CK profile lane mints tests and profile artifacts.","claim_ceiling":"May identify a design guardrail; may not claim implementation completeness.","common_failure_mode":"Claiming CK canonicalization is fully packaged from a design note.","concept_id":"ck-canon-float-ban","concept_name":"CK Canon Float Ban","freshness_owner":"release-lane author","implementation_surfaces":["tools/smh/ck_canon.py","UGK_SCAVENGE_INTEGRATION_ROADMAP.md"],"instantiates":"future CK profile canonicalization guardrail","last_verified_release":"r174","related":["mcir-smh-resolver-boundary","generated-codex-boundary"],"role_in_substrate":"Roadmapped rule that CK canonicalization should avoid floating-point ambiguity.","source_refs":["doc:UGK_SCAVENGE_INTEGRATION_ROADMAP.md","release:r165"],"status":"design-only","what_it_is_not":"Not current runtime law and not a completed CK profile packaging claim."}
```

### classified-remainders

```json
{"agent_operational_rule":"When work is deferred, name the class and proof boundary instead of implying closure.","claim_ceiling":"May identify classified residues; may not clear them without implementation proof.","common_failure_mode":"Letting design residue masquerade as implemented substrate.","concept_id":"classified-remainders","concept_name":"Classified Remainders","freshness_owner":"release-lane author","implementation_surfaces":["ugk/conformance/classified_remainders_gate.py","ugk/invariants.py","ugk/codex/CODEX.md"],"instantiates":"gap classification discipline","last_verified_release":"r174","related":["generated-codex-boundary","release-certification-stack"],"role_in_substrate":"Tracks explicitly classified non-realized or deferred residue so gaps are named.","source_refs":["invariant:AUDIT-S-02","release:r165"],"status":"live","what_it_is_not":"Not completion and not a permission to ignore deferred work."}
```

### compliance-posture-scalar

```json
{"agent_operational_rule":"Report posture as a computable claim over declared surfaces, not as broad compliance certification.","claim_ceiling":"May describe phi/posture computation; may not certify real-world legal compliance.","common_failure_mode":"Converting a posture metric into a universal pass/fail claim.","concept_id":"compliance-posture-scalar","concept_name":"Compliance Posture Scalar","freshness_owner":"release-lane author","implementation_surfaces":["ugk/cgp/posture.py","ugk/governance/posture.py","ugk/conformance/alt_instance_gate.py","ugk/conformance/posture_gate.py"],"instantiates":"audit-visible posture measurement","last_verified_release":"r174","related":["classified-remainders","release-certification-stack"],"role_in_substrate":"Computable posture surfaces for governance/enabler orientation claims.","source_refs":["invariant:ALT-I-04","invariant:CGP-S-01","release:r165"],"status":"live","what_it_is_not":"Not a moral score and not ambient authority."}
```

### defer-lifecycle

```json
{"agent_operational_rule":"Treat resume as re-entry through execute(), never as replay of a stored decision.","claim_ceiling":"May describe the certified lifecycle and support surface; may not claim CRISIS or new expiry bases.","common_failure_mode":"Reading continuation_state as mutable state instead of later receipt markers.","concept_id":"defer-lifecycle","concept_name":"DEFER Continuation Lifecycle","freshness_owner":"release-lane author","implementation_surfaces":["ugk/kernel.py","ugk/storage/store.py","ugk/conformance/defer_lifecycle_gate.py","ugk/conformance/continuation_record_surface_gate.py"],"instantiates":"continuation record lifecycle under committed evidence","last_verified_release":"r174","related":["terminal-outcome-lattice","three-disjunct-receipt"],"role_in_substrate":"Append-only continuation lifecycle for held, resumed, resolved, expired, or refused deferred operations.","source_refs":["invariant:DEFER-S-01","invariant:TO-S-01","release:r165"],"status":"live","what_it_is_not":"Not a bypass around execute() and not wall-clock scheduling."}
```

### effect-atomicity

```json
{"agent_operational_rule":"Require declared effect class and class-appropriate trail before asserting integrity.","claim_ceiling":"May describe certified class-relative behavior; may not certify arbitrary integrations.","common_failure_mode":"Collapsing PURE, STORE_LOCAL, EXTERNAL_REVERSIBLE, and EXTERNAL_IRREVERSIBLE into one safety story.","concept_id":"effect-atomicity","concept_name":"Effect Atomicity","freshness_owner":"release-lane author","implementation_surfaces":["ugk/integrity/external_irreversible.py","ugk/integrity/external_reversible.py","ugk/conformance/effect_atomicity_declaration_gate.py","ugk/conformance/effect_trail_integrity_gate.py"],"instantiates":"IEL effect discipline","last_verified_release":"r174","related":["wge-reactor","three-disjunct-receipt"],"role_in_substrate":"Class-relative discipline for effect-bearing operations and receipt trails.","source_refs":["invariant:EFFECT-S-01","release:r165"],"status":"live","what_it_is_not":"Not a blanket guarantee that all external effects are reversible."}
```

### epoch-seal-semantics

```json
{"agent_operational_rule":"Treat seal/prune as an atomic governed transition with receipt discipline.","claim_ceiling":"May cite the certified atomicity gate; may not claim every archive policy is validated.","common_failure_mode":"Describing pruning as a storage cleanup independent of governance.","concept_id":"epoch-seal-semantics","concept_name":"Epoch Seal Semantics","freshness_owner":"release-lane author","implementation_surfaces":["ugk/kernel.py","ugk/conformance/seal_and_prune_atomicity_gate.py","ugk/integrity/transaction.py"],"instantiates":"IEL atomic destructive-path discipline","last_verified_release":"r174","related":["effect-atomicity","integrity-basis"],"role_in_substrate":"Atomic seal/prune behavior for epoch lifecycle integrity.","source_refs":["invariant:IEL-S-01","release:r165"],"status":"live","what_it_is_not":"Not arbitrary compaction and not lossy history deletion."}
```

### generated-codex-boundary

```json
{"agent_operational_rule":"Never hand-edit generated CODEX claims through IMPLEMENTATION_CODEX.md.","claim_ceiling":"May explain boundary; may not restate generated CODEX as source law.","common_failure_mode":"Using a human map to overwrite generated law projection.","concept_id":"generated-codex-boundary","concept_name":"Generated CODEX Boundary","freshness_owner":"release-lane author","implementation_surfaces":["ugk/codex/CODEX.md","ugk/codex/CODEX_HASH.txt","codex_gen.py","ugk/conformance/codex_freshness_gate.py"],"instantiates":"generated projection freshness discipline","last_verified_release":"r174","related":["classified-remainders","ck-canon-float-ban"],"role_in_substrate":"Separates generated constitutional projection from human navigation docs.","source_refs":["doc:ugk/codex/CODEX.md","release:r165"],"status":"live","what_it_is_not":"Not this file and not a hand-edited orientation map."}
```

### grundnorm-layer

```json
{"agent_operational_rule":"Treat founding-root changes as constitutional events, not local setup tweaks.","claim_ceiling":"May cite read-only root gates; may not authorize root mutation.","common_failure_mode":"Mutating root posture to satisfy a test or convenience path.","concept_id":"grundnorm-layer","concept_name":"Grundnorm Layer","freshness_owner":"release-lane author","implementation_surfaces":["ugk/conformance/grundnorm_readonly_gate.py","ugk/conformance/governor_key_unset_gate.py","ugk/invariants.py"],"instantiates":"constitutional root read-only discipline","last_verified_release":"r174","related":["integrity-basis","amendment-ledger"],"role_in_substrate":"Read-only constitutional root posture and founding constraints.","source_refs":["invariant:GK-S-01","release:r165"],"status":"live","what_it_is_not":"Not mutable configuration and not deployer convenience state."}
```

### integrity-basis

```json
{"agent_operational_rule":"Anchor integrity claims to a specific transaction, receipt, or validation surface.","claim_ceiling":"May describe certified integrity primitives; may not extend them to uncertified adapters.","common_failure_mode":"Using 'integrity' as a broad unstated guarantee.","concept_id":"integrity-basis","concept_name":"Integrity Basis","freshness_owner":"release-lane author","implementation_surfaces":["INTEGRITY_BASIS.md","ugk/integrity/validation.py","ugk/integrity/transaction.py","ugk/conformance/receipt_commitment_integrity_gate.py"],"instantiates":"IEL substrate support","last_verified_release":"r174","related":["effect-atomicity","epoch-seal-semantics","rho-integration-posture"],"role_in_substrate":"Shared integrity and transaction primitives behind IEL safety claims.","source_refs":["doc:INTEGRITY_BASIS.md","invariant:IEL-S-01","release:r165"],"status":"live","what_it_is_not":"Not a claim that every external system is integrity-preserving."}
```

### mcir-smh-resolver-boundary

```json
{"agent_operational_rule":"Keep refs and hashes committed; keep bodies external; keep authority in UGK.","claim_ceiling":"May describe current boundary and roadmap adjacency; may not claim MCIR/SMH profile completion.","common_failure_mode":"Letting semantic resolution become an admissibility authority without a law lane.","concept_id":"mcir-smh-resolver-boundary","concept_name":"MCIR/SMH Resolver Boundary","freshness_owner":"release-lane author","implementation_surfaces":["tools/smh/ck_canon.py","tools/smh/smh_projection_registry.py","ugk/conformance/csh_mcir_gate.py","ugk/storage/bridge_binding.py"],"instantiates":"external representation/resolution boundary","last_verified_release":"r174","related":["bridge-binding","native-bridge","ck-canon-float-ban"],"role_in_substrate":"Keeps MCIR representation and SMH resolution as read-only evidence around bridge checks.","source_refs":["invariant:BRIDGE-BINDING","doc:UGK_SCAVENGE_INTEGRATION_ROADMAP.md","release:r165"],"status":"bounded-external","what_it_is_not":"Not authority, not embedded artifact storage, and not a UGK-owned semantic universe."}
```

### native-bridge

```json
{"agent_operational_rule":"Only describe BRIDGE as live through explicit kernel emit_bridge with valid BRIDGE-BINDING at emit time.","claim_ceiling":"May claim native BRIDGE exists under its gate; may not claim autonomous bridge synthesis.","common_failure_mode":"Assuming structural divergence automatically emits BRIDGE.","concept_id":"native-bridge","concept_name":"Native BRIDGE Outcome","freshness_owner":"release-lane author","implementation_surfaces":["ugk/kernel.py","ugk/storage/store.py","ugk/conformance/bridge_emission_gate.py","ugk/conformance/bridge_surface_gate.py"],"instantiates":"explicit bridge terminal path","last_verified_release":"r174","related":["bridge-binding","terminal-outcome-lattice","mcir-smh-resolver-boundary"],"role_in_substrate":"Opt-in native BRIDGE emission path gated by committed bridge surface verification.","source_refs":["invariant:TO-S-01","invariant:BRIDGE-BINDING","release:r165"],"status":"live","what_it_is_not":"Not spontaneous bridging and not an implicit semantic conversion."}
```

### proof-model-b

```json
{"agent_operational_rule":"Use it to bound continuity claims, especially B4 declared-surface drift.","claim_ceiling":"May speak to certified archive continuity; may not certify live runtime behavior alone.","common_failure_mode":"Treating a passed runtime suite as release continuity proof.","concept_id":"proof-model-b","concept_name":"Proof Model B","freshness_owner":"release-lane author","implementation_surfaces":["tools/grbsa/proof_model_b.py","tools/grbsa/verifier.py","tools/grbsa/g6_aggregate_validation_gate.py"],"instantiates":"GRBSA continuity proof discipline","last_verified_release":"r174","related":["amendment-ledger","release-certification-stack"],"role_in_substrate":"Continuity proof model for release-to-release declared surface and frame transition checks.","source_refs":["doc:ROADMAP_G6.md","release:r165"],"status":"live","what_it_is_not":"Not runtime law and not a replacement for conformance gates."}
```

### release-certification-stack

```json
{"agent_operational_rule":"Report which layer passed: verify_release, gates, quick cert, bundle cert, or G6.","claim_ceiling":"May summarize local certification surfaces; may not claim unrun phases passed.","common_failure_mode":"Saying 'certified' without naming the phase and archive boundary.","concept_id":"release-certification-stack","concept_name":"Release Certification Stack","freshness_owner":"release-lane author","implementation_surfaces":["verify_release.py","verify_release.sh","tools/release/certify_release.py","ugk/conformance/run_gates_batch.py"],"instantiates":"release proof bundle discipline","last_verified_release":"r174","related":["proof-model-b","verifier-boundary","amendment-ledger"],"role_in_substrate":"Coordinates verify, conformance, archive certification, GRBSA, and continuity checks.","source_refs":["doc:RELEASE.txt","release:r165"],"status":"live","what_it_is_not":"Not a single command guarantee and not a production deployment audit."}
```

### rho-integration-posture

```json
{"agent_operational_rule":"Describe rho as bounded posture/support unless an integration path is separately certified.","claim_ceiling":"May identify rho hardening surfaces; may not claim full rho runtime integration.","common_failure_mode":"Promoting a hardening fixture into a production dependency claim.","concept_id":"rho-integration-posture","concept_name":"Rho Integration Posture","freshness_owner":"release-lane author","implementation_surfaces":["ugk/rho_hardened.py","ugk/conformance/rho_fixtures.py","INTEGRITY_BASIS.md"],"instantiates":"bounded integration posture","last_verified_release":"r174","related":["integrity-basis","verifier-boundary"],"role_in_substrate":"Hardening posture fixtures and boundary language for rho-adjacent integration.","source_refs":["doc:INTEGRITY_BASIS.md","release:r165"],"status":"dormant","what_it_is_not":"Not a live authority substrate and not a completed external integration."}
```

### terminal-outcome-lattice

```json
{"agent_operational_rule":"Never claim a new terminal outcome unless TO-S-01 and the store/gate path establish it.","claim_ceiling":"May identify live/reserved terminal outcomes and their committed surfaces; may not extend the lattice.","common_failure_mode":"Treating an observed string as emittable without the committed outcome path.","concept_id":"terminal-outcome-lattice","concept_name":"Terminal Outcome Lattice","freshness_owner":"release-lane author","implementation_surfaces":["ugk/fga/terminal_outcome.py","ugk/storage/store.py","ugk/conformance/terminal_outcome_gate.py","ugk/conformance/terminal_outcome_commit_gate.py"],"instantiates":"closed outcome vocabulary for W/G/E receipts","last_verified_release":"r174","related":["defer-lifecycle","native-bridge","three-disjunct-receipt"],"role_in_substrate":"Closed terminal-outcome vocabulary and commitment path for governed receipts.","source_refs":["invariant:TO-S-01","release:r165"],"status":"live","what_it_is_not":"Not a free-form status field and not an authority decision by itself."}
```

### three-disjunct-receipt

```json
{"agent_operational_rule":"Name which receipt disjunct was produced and cite its committed body surface.","claim_ceiling":"May describe current receipt disjuncts and body commitments; may not invent extra result classes.","common_failure_mode":"Treating protocol errors, refusals, and admitted outcomes as equivalent failures.","concept_id":"three-disjunct-receipt","concept_name":"Three-Disjunct Receipt","freshness_owner":"release-lane author","implementation_surfaces":["ugk/storage/store.py","ugk/conformance/refusal_gate.py","ugk/conformance/structural_error_receipt_gate.py","ugk/conformance/body_integrity_gate.py"],"instantiates":"closed receipt/refusal/error disjunction","last_verified_release":"r174","related":["terminal-outcome-lattice","wge-reactor","effect-atomicity"],"role_in_substrate":"Receipt outcome discipline separating admit, refuse, and structural-error paths.","source_refs":["invariant:TO-S-01","release:r165"],"status":"live","what_it_is_not":"Not a four-way freeform result and not a silent exception policy."}
```

### three-tier-jurisdiction

```json
{"agent_operational_rule":"State the UGK jurisdiction tier involved before claiming an operation is in scope.","claim_ceiling":"May describe UGK internal jurisdiction behavior; may not claim external legal effect.","common_failure_mode":"Conflating UGK jurisdiction labels with real-world legal authority.","concept_id":"three-tier-jurisdiction","concept_name":"Three-Tier Jurisdiction","freshness_owner":"release-lane author","implementation_surfaces":["ugk/conformance/three_tier_jurisdiction_gate.py","ugk/decision.py","docs/papers/cryptographic-admissibility-and-jurisdiction.md"],"instantiates":"jurisdiction routing boundary","last_verified_release":"r174","related":["wge-reactor","bridge-binding","compliance-posture-scalar"],"role_in_substrate":"Jurisdiction tiering and fail-closed routing discipline for governed operations.","source_refs":["invariant:CM-OP-01","release:r165"],"status":"live","what_it_is_not":"Not an ambient namespace and not an external legal jurisdiction model."}
```

### verifier-boundary

```json
{"agent_operational_rule":"Phrase verifier results as bounded proofs, not global correctness.","claim_ceiling":"May summarize verifier scope; may not assert untested operational guarantees.","common_failure_mode":"Overclaiming from a passing verifier into production readiness.","concept_id":"verifier-boundary","concept_name":"Verifier Boundary","freshness_owner":"release-lane author","implementation_surfaces":["VERIFIER_BOUNDARY.md","tools/grbsa/verifier.py","tools/release/certify_release.py"],"instantiates":"bounded verification posture","last_verified_release":"r174","related":["release-certification-stack","proof-model-b"],"role_in_substrate":"Defines what verification tools may prove and what remains outside verifier authority.","source_refs":["doc:VERIFIER_BOUNDARY.md","release:r165"],"status":"live","what_it_is_not":"Not a grant of runtime authority to verifier tooling."}
```

### wge-reactor

```json
{"agent_operational_rule":"Route execution claims through execute() and its receipts unless a method is explicitly proved as a governed wrapper.","claim_ceiling":"May describe the certified execution path; may not certify arbitrary caller workflows.","common_failure_mode":"Calling helper methods governance-equivalent without receipt proof.","concept_id":"wge-reactor","concept_name":"W/G/E Reactor","freshness_owner":"release-lane author","implementation_surfaces":["ugk/kernel.py","ugk/storage/store.py","ugk/conformance/admission_gate.py","ugk/conformance/choke_point_gate.py"],"instantiates":"governed transition execution path","last_verified_release":"r174","related":["effect-atomicity","three-disjunct-receipt","defer-lifecycle"],"role_in_substrate":"Kernel transition path across warrant, governance, and effect receipt formation.","source_refs":["invariant:CTR-S-01","release:r165"],"status":"live","what_it_is_not":"Not a generic task runner and not bypassable by lifecycle helpers."}
```

