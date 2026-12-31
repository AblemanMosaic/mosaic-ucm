# Temporal state systems

Read this reference when a turn creates, changes, replays, migrates, compacts, recovers, or reports state derived from history.

## Required orientation

Run `ucm tss-contract` and pin its contract root. Treat `TSS` as a descriptive UCM working label, not a corpus-canonical term. Use P/PPI scenario `TEMPORAL_STATE_CHANGE`; its required `TEMPORAL_STATE_DISCIPLINE` context cannot be omitted by the caller.

Keep these systems distinct:

- AMCAS says whether the application requires temporal-state behavior.
- TSS defines event meaning, histories, read sets, temporal coordinates, causal cuts, replay and retention.
- P/PPI records project work and injects the applicable rule.
- The Integration Journal is campaign custody, not automatically the domain event store.
- DEG establishes dependency and evidence closure, not domain-state truth.
- CCP evaluates current use under present evidence, not historical integrity.
- The Operational Gateway owns effect dispatch and uncertain-outcome reconciliation.
- Transtemporal Custody reconstructs artifact bytes and revisions, not application semantics.

## Decision checklist

Before admitting a history-derived state claim, require:

1. Exact subject, history ID, stream epoch, genesis, ordered position, expected head and predecessor roots.
2. A typed statement kind: command, decision, fact, observation, correction, compensation, delivery or checkpoint.
3. A complete conditional read set, including every absence or negative predicate that influenced the decision.
4. Separate occurrence, record, validity, governance and effect times. Do not silently use one timestamp for another claim.
5. A declared causal cut. Preserve `INCOMPLETE_IN_FLIGHT_CAUSALITY` when dependencies have not arrived.
6. A deterministic reducer, replay mode and complete historical reader set for the requested projection.
7. Separate integrity, completeness, freshness, current-use and authority claims.
8. Corrections and compensation as additive statements; never erase history to make the current view look clean.
9. Delivery and effect receipts separate from the domain mutation. Uncertain delivery never authorizes mutation replay.
10. A base/suffix contract, earliest reconstructable position and claim-specific retention horizon before promising replay.

Use `ucm tss-suite` for the three bounded reference realizations. A local PASS establishes only the declared reference matrix; it does not qualify an application adapter, external store, production migration or effect path.

When selecting a concrete storage implementation, enforce CM1 first. Compare snapshot cadence, indexes, partitioning, compaction, caches and storage engines only as CM2 preferences among admitted realizations.
