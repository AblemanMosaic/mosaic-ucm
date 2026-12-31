# UGK Amendment 31 — pre-crown self-description, SRSA and pedagogy synchronization

## Result

This turn constitutionalizes the **current self-description boundary** before the next public crown. It is not a README-only rewrite and it does not assign a release identity.

The active frame now carries Amendment 31, a law-only successor to Amendment 30:

- amendment head: `ad02a0f50c6fb240e7318c59f91a2b0e36f7c8d363deedbd4381ec55031fcc07`
- law: `ff70559052a0ac6018ebe4af8c9bf7aba2e7361a409cabb682504fd9006f8444`
- schema: `69ead67c6245d72be122ecc8c5bab3bc40360898ac4174695f14e9dda2ed86bf` (stationary from Amendment 30)
- LEGEND: `d54c8ca2e5a111f513b9da80800679440ac7c2a4ce2fb52cae03f3b8d558d7ba` (stationary)
- ledger: 31
- invariants: 100
- canonical gates: 136
- era: `UGK-ERA-1`, unchanged

## Constitutional change

Amendment 31 does exactly two law-level things:

1. **Amends SRSA-S-01** so the LSA axis is a derived/defeasible projection of the complete active LEG-S-01..05 frame instead of a stale honest zero. The axis grants no authority or standing.
2. **Adds PED-S-02**, requiring current/full self-description surfaces to be deterministic, source-bound, coverage-complete against the governed subsystem/capability model, explicitly non-authoritative, and fail-closed on drift. Historical/roadmap artifacts are typed non-current.

The first draft Amendment-31 formulation was superseded before closure after conformance exposed a dependency cycle and incorrect historical provenance. The supersession is preserved in `AMENDMENT-31-DRAFT-DISPOSITION.json` rather than erased.

## Current self-description model

`ugk/self_description.py` now supplies one zero-authority machine-readable projection source for:

- **18 subsystems**, including JAS, legitimacy, assurance, CGP, HeadlessRunner, CTR, ESR, ESA, SRSA, removable CGProj, dormant Scale, integrity, transport, FGA and bounded GSOL/GOORRT integration;
- **38 machine capability records**: five kernel ESA self-check capabilities plus the 33-entry CGP-ESR registry;
- common `ugk explain` aliases for ASR, Theta, rank_Theta, ASRClosure, Refounding, JAS, GOORRT, GSOL, HeadlessRunner, CTR, ESR, ESA, SRSA, CGProj and Scale.

Discovery is never an authority grant. `scale` remains `DORMANT_OPT_IN`; CGProj remains `DERIVED_REMOVABLE_ZERO_AUTHORITY`; HeadlessRunner remains an evidence/reference instrument; GOORRT findings retain zero direct admission/activation authority.

## Pedagogical projections

The current public/introspective surfaces now derive from or are freshness-bound to the governed model:

- `README.md`: three connected questions — what may happen, what may be relied upon, what may legitimize reflexive change — plus generated subsystem status and current M2 receipt vocabulary.
- `SKILL.md`: agent cold-boot projection with authority/projection/refusal discipline.
- `docs/CAPABILITY_REGISTER.md`: generated current subsystem/capability/alias projection.
- `docs/DOCUMENT_REGISTRY.json` + `docs/index.md`: documents typed as current projection, derived projection, reference, doctrine, roadmap, or historical provenance.
- `ugk explain`: source-bound subsystem/capability/common-alias navigation plus removable pattern/domain explanations and existing invariant/gate/CSIL routes.
- `INVARIANT_TAXONOMY.md`, `IMPLEMENTATION_CODEX.md`, `GLOSSARY.md`: retained as governed/fresh navigation projections under their existing source contracts.

The old v0.1.0 `CAPABILITY_REGISTER.md` is preserved under `docs/provenance/` and can no longer masquerade as the current/full surface.

## Semantic defects found and closed during this turn

The audit found several cases where byte-fresh generated text encoded older semantics:

- SRSA LSA was hardcoded false despite active legitimacy law.
- README quick-start used retired `receipt.semantic_hash`; it now uses `receipt.h_r`.
- the illustrative receipt shape used `prev`; it now teaches `h_r` + `parent_h_r`.
- SRSA CSA still named the retired `prior_receipt_hash` chain; CSA/PSA now describe the current `parent_h_r -> h_r` and `h_body`/M2 provenance surfaces.
- receipt-store module/write/helper docstrings still described the retired semantic-hash receipt chain; current source documentation now matches M2 receipt behavior.

PED-S-02 directly checks the README's current M2 chain vocabulary so these stale public claims cannot silently regenerate.

## Projection-removability closure

Two adversarial seams were caught during implementation:

1. the first PED-S-02 gate required projection source paths even when `ugk/projections/` was deliberately deleted;
2. it also required pattern/domain explain output when Phase 5b deliberately removed `ugk/projections/explain.py`.

Both were corrected without weakening the normal full-tree requirement. A later direct-continuity run also exposed that Proof Model B itself omitted `PYTHONDONTWRITEBYTECODE=1` in its child environment, allowing its own imports to create a top-level `__pycache__` that the release-tree hygiene gate correctly refused. The first deterministic pre-crown archive (`deb195376462…`) was therefore superseded as zero-standing construction evidence. Proof Model B now establishes no-bytecode observation hygiene internally; the defect was not waived.

Current results:

- CGProj Phase 2 static isolation: PASS
- execution under a proven projection import barrier: PASS
- canonical 136-gate verification with all `ugk/projections/` physically deleted: PASS
- Phase 5b canonical verification with `ugk/projections/explain.py` deleted: PASS

Thus projections may teach the system without becoming execution dependencies.

## Synchronization

Historical T10/Amendment-30 registries remain historical. Current realization is bound by:

- T11 protected-surface registry: 258 protected surfaces; commitment `23410f687327d8b0a5ed754d44d7b2f25eddc37cea0e23d1f78f992deeede720`
- pedagogy synchronization registry: 12 Constitutionalizer-compiled obligations; commitment `714e87d8769918d874934690ec9131f7df4db0c9f733d33a61a04d7e1374d39b`
- release synchronization disposition: `ESTABLISHED`

Constitutionalizer compiled the model before realization and retained zero admission/activation standing.

## Verification

- canonical `verify_release.py`: **136/136 PASS**
- fast vectors: **39/39 PASS**
- CGProj P1/P2/P3/P4/P4.5/P5a/P5b/P6: **PASS**
- P6 historical r9 reconciliation: **NOT_ESTABLISHED** because the external corpus is not supplied; no current standing depends on it
- nine GRBSA leaves: **PASS**
- G6 incremental self-test: **PASS**
- B1/B2/B4a: **PASS**
- capability consistency probe: **PASS**

The monolithic `verify_deep.sh` invocation exceeded the outer tool window while Phase 2 was running. That event is retained as `UNFINISHED_RESOURCE_TIMEOUT`; every maintained leg was then given an independent terminal disposition. See `PEDAGOGY-SYNC-DEEP-VERIFICATION-DISPOSITION.json`.

## Public GitHub delta

The currently published GitHub surface is still the v0.1.0-era introduction centered on receipt-before-effect, warrants, will and the older capability register. This successor deliberately preserves that foundational story while adding the layers that now actually exist: epistemic standing/JAS, legitimacy/ASR/Theta, composable subsystem boundaries, current capability discovery, and governed self-description.

This work does **not** decide the next release name and does **not** yet bundle Constitutionalizer. It creates the synchronized UGK surface against which that packaging decision can be modeled next.
