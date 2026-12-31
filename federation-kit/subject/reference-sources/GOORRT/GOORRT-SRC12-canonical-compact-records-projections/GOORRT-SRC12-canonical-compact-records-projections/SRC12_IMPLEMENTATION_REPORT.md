# SRC-1 + SRC-2 Implementation Report

## Verdict

`PASS_SRC1_SRC2_CANONICAL_COMPACT_RECORDS_PROJECTIONS_DETERMINISTIC_RECONSTRUCTION_NO_CONTINUITY_NO_ADMISSION_NO_EXECUTION_NO_STANDING`

## Scope

SRC-1/SRC-2 implements twelve canonical Semantic Reactor record families, six independently versioned projection families, bounded CSIL bindings sourced read-only from the supplied GMB archive, deterministic syntactic reconstruction, self-contained archive bundles, and missing-dependency refusal witnesses.

No upstream source was modified. No model, composition, domain, adapter, runtime, or memory profile was activated.

## Record families

- EpistemicPosition
- GovernanceDecision
- DomainVerdict
- GovernanceReceipt
- MaterializationAuthority
- AttemptReceipt
- OutcomeReceipt
- FeedbackAttestation
- RoleSeparationFinding
- GapRecord
- UnknownRecord
- SRSAVector

## Projection classes

- Expanded canonical JSON — exact and canonical.
- Normalized reference JSON — exact syntactic reconstruction.
- CSIL-bound reference form — exact syntactic reconstruction using a pinned bounded candidate subset.
- SemCrys/RPZ compact form — bounded symbol projection with exact syntax reconstruction.
- Human explanatory form — display-only and non-reconstructible.
- Archive bundle — self-contained deterministic custody package with exact reconstruction.

## Reconstruction

- Exact syntactic witnesses: **65/65 PASS**.
- Human display-only refusals: **13/13 PASS**.
- Missing or wrong dependency refusals: **5/5 PASS**.
- Static positive/refusal vectors: **44/44 PASS**.

Exact reconstruction means that canonical JSON hashes match after decoding. It does not establish semantic continuity, binding quality, field preservation, or admissible path survival. Those questions remain reserved for SRC-3/SRC-4.

## Bounded GMB use

The candidate uses 62 CSIL bindings from the supplied GMB table. The full CSIL table and canonical Legend are hash-pinned, but their standing does not transfer. Unknown strings remain explicit fallback strings. No new semantic identity is guessed.

## Aggregate size observations

Expanded canonical JSON: 17666 bytes.
Normalized reference JSON: 26420 bytes (1.496x).
CSIL-bound reference form: 28063 bytes (1.589x).
SemCrys/RPZ form: 28147 bytes (1.593x).
Human explanatory form: 3820 bytes (0.216x).
Archive bundles: 94668 bytes (5.359x).

Per-record wrappers exceed the expanded form at this sample size. The shared-reference corpus pack removes repeated tables across all twelve records:

Shared expanded corpus: 17668 bytes.
Shared normalized pack: 14083 bytes (0.797x).
Shared CSIL-bound pack: 14603 bytes (0.827x).
Shared SemCrys/RPZ pack: 14687 bytes (0.831x).
Shared human projection: 3864 bytes (0.219x; display-only).
Shared archive bundle: 17124 bytes (0.969x; custody package).

The normalized shared pack is materially smaller while retaining exact syntactic reconstruction. This remains a bounded sample result, not a production or semantic-equivalence claim.

## Boundaries

- continuity adjudicated: false;
- semantic equivalence claimed: false;
- MCIR admission: false;
- runtime activation: false;
- execution capability: none;
- standing increase: zero.

## Next batch

Proceed with SRC-3 + SRC-4: identity, binding-quality, field, continuity, path-composition, and ablation courts.
