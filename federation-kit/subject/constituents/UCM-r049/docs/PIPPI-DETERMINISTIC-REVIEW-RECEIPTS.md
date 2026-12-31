# Deterministic focused-review receipts

Focused qualification and full-release qualification are different verdict
axes. A focused PASS applies only to its exact subject denominator. When the
release is intentionally outside that denominator, record
`NOT_IN_DENOMINATOR`; do not weaken the focused verdict to `INCOMPLETE_REVIEW`
and do not imply a release verdict.

Semantic qualification identity includes only canonical test identities,
outcomes, generator result codes, exact subject and dependency roots, and the
declared authority ceiling. Elapsed time, timestamps, local paths, and raw
stdout/stderr are diagnostic observations. Preserve them in a separately
rooted diagnostic record whose mutation cannot change the semantic
qualification root.

Every qualifier input must be present in its exact dependency denominator.
The qualifier verifies that denominator against an externally supplied root
and a complete required-path list before running. A resealed omission refuses.

Program Graph projections state one of two anchor modes:

- `EXTERNAL_ANCHORED`: expected subject and evidence-catalog roots came from a
  separately pinned custody boundary; closure projection is permitted.
- `UNANCHORED_INFORMATIONAL`: the projection may help a person navigate, but
  it cannot close work or report verified adherence.

Successor operator courts record an expected refusal code, observed refusal
code, and evidence root for every refusal case. A label-only PASS is not typed
refusal evidence.
