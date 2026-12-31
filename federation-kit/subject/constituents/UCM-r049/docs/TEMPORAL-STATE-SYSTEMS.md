# Temporal State Systems (TSS)

Temporal State Systems is a descriptive UCM working label for the constitutional treatment of state derived from history. It is not asserted to be an Ableman-corpus canonical term. The r040 integration draws on event-sourcing practice while preserving UCM's existing separation among AMCAS requirements, P/PPI process records, integration journals, the Dependency and Evidence Graph, CCP point-of-use admissibility, Operational Gateway effect custody, and transtemporal archive reconstruction.

## Constitutional contract

The machine-readable contract is [`spec/TEMPORAL-STATE-CONTRACT.json`](../spec/TEMPORAL-STATE-CONTRACT.json). Its CM1 invariants require typed statements; exact source, epoch, position, predecessor, and head commitments; complete read sets including absence and range predicates; distinct occurrence, record, validity, governance, and effect times; explicit causal cuts; deterministic reducers with pinned readers; separate integrity, completeness, freshness, current-use, and authority claims; append-only correction and compensation; delivery/effect custody distinct from domain mutation; and claim-specific reconstruction horizons.

CM2 may compare snapshot cadence, index strategy, compaction, partitioning, cache policy, and storage engine only after CM1 admission. The compiled UCL/Tessera projection lowers pure structural predicates and marks filesystem, clock, executor, signature, and external-evidence checks as evidence boundaries.

## Three bounded realizations and an honest matrix

The fixed suite contains exactly 45 rooted invariant-by-realization cells. A cell is `PASS_DEMONSTRATED`, `EXTERNAL_EVIDENCE_REQUIRED`, or `NOT_APPLICABLE`. A pass must name an acceptance predicate that the referenced demonstration actually produced; counting a cell never makes it pass. This keeps Operational Gateway compensation and uncertain-effect custody, and correspondence-court writer cutover, visibly external instead of laundering them into local reference evidence.

1. **Authoritative event stream** — a P/PPI work order is withdrawn while a Courthouse result is already in flight. The result remains in history but is not admitted as projected logical state; causal cuts distinguish known in-flight dependencies from complete knowledge.
2. **Current state plus transactional change feed** — sequential conditional-write decisions exercise stale-head and range-predicate conflict detection. Delivery *records* are reconciled without reapplying the domain mutation; the fixture does not claim actual concurrency or external delivery.
3. **Base snapshot plus suffix archive** — logical state reconstruction proceeds from a base and suffix, after the base is re-derived from history. Corrections remain append-only and requests before the claim-specific retained horizon refuse. The fixture retains the full prefix and does not claim physical compaction or exact-byte reconstruction.

Run `ucm tss-suite`, or inspect [`examples/temporal-state-systems/DEMONSTRATION-SUITE.json`](../examples/temporal-state-systems/DEMONSTRATION-SUITE.json). These are local deterministic reference demonstrations, not production, deployment, semantic-equivalence, or effect-authority claims.

## Public workflow

Use `ucm tss-contract`, `ucm tss-compile CONTRACT.json`, `ucm tss-validate-history HISTORY.json`, `ucm tss-demonstrate ID`, or the corresponding stable ABI surfaces. Causal cuts require an independently supplied exact stream scope (history id, epoch, and root); event references are stream-qualified; unresolved dependencies are distinct from known in-flight dependencies. The reference reducer implements only `STRICT_ORIGINAL`; the other named replay modes refuse until an actual upcaster registry is supplied. `CURRENT_USE` also refuses here and must be adjudicated through CCP.

P/PPI injects `TEMPORAL_STATE_DISCIPLINE` for temporal state changes and recovery. AMCAS classifies TSS as a partial, profile-required integration with external Gateway, CCP, correspondence, and archive obligations still visible. An application may select it without pretending every UCM application must use event sourcing or that a local reference demonstration closes those external obligations.

All r040 TSS results retain standing `INFORMATION_ONLY`, authority effect `NONE`, real A5 `false`, and G0 `CLOSED`.
