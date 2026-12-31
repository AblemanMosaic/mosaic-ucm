# UGK adversarial-grade Turn 2 implementation report

Status: implementation lane; unminted r173-derived successor candidate.

## Authorized scope

Turn 2 closes the C0/T1 execution-routing, effect-boundary, environment-evidence, evidence-freshness,
and model↔realization synchronization obligations without moving UGK law, receipt schema, LEGEND, or
release identity.

## Realization added

1. `ugk.assurance.environment_evidence` — content-addressed environment-evidence records and bundles.
   Evidence is bound to an exact subject commitment plus observer/tool identity. Local observation is
   explicitly weaker than `verified_external`; self-observation cannot establish adversarial-grade
   environment assurance.
2. `ugk.assurance.adjudicator` — conservative assurance adjudication. Contradictory/stale evidence can
   REFUSE; missing independent evidence preserves `NOT_ESTABLISHED`; labels cannot manufacture standing.
3. `tools/adversarial/effect_path_inventory.py` — whole shipped-runtime Python AST inventory. Direct
   caller-effect invocation is confined to `ugk/kernel.py`; threaded/adapter surfaces do not expose a
   second direct effect executor. The compensation helper remains explicit and separately governed.
4. `tools/adversarial/turn2_execution_environment_court.py` — unified court over normal, exception,
   terminal-write retry, recovery/reconciliation, DEFER lifecycle re-entry, adapter routing,
   compensation, maintenance absence, and async/threading routing.
5. `tools/adversarial/release_sync_gate.py` + generalized `model_realization_sync.py` — exact protected
   realization hashes tied to the C0 model. Synthetic protected drift is refused with attributable
   `surface_hash_mismatch` evidence.
6. `tools/release/certify_release.py` — release certification now runs the Turn-2 synchronization gate
   whenever a Turn-2 adversarial registry is present. Historical archives without that registry remain
   NOT_APPLICABLE. For a Turn-2 archive, missing sync tooling or protected drift fails certification.
   Bundle certification also makes sync failure aggregate-fatal rather than allowing a G6 result to
   launder an unsynchronized realization.

## Effect closure claim boundary

Turn 2 establishes routing closure over the shipped Python realization, not omniscience over arbitrary
external effects. UGK's CR-04 boundary remains intact: `effect()` internals are opaque unless they
re-enter governed surfaces. CPython internals, OS/process isolation, SQLite lower layers, and native
code outside the declared realization remain explicit classified/external boundaries.

## Environment evidence boundary

An environment evidence object proves only that a named observer/tool emitted a content-addressed
claim about an exact subject. It does not prove the observation true by existence. Adversarial-grade
environment eligibility requires externally verified evidence for every declared environment dimension.
No such independent environment evidence is minted in this turn.

## Frame posture

- `ugk/invariants.py`: unchanged from Turn 1 / r173.
- receipt schema: unchanged.
- LEGEND: unchanged.
- RELEASE.txt: unchanged (r173 / v0.1.0).
- no r174 mint.
- adversarial-grade claim remains `NOT_ESTABLISHED`.
