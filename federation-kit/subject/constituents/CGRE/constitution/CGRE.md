# CGRE computational constitution — v0.1 reference profile

Standing: bounded research/review candidate; authority effect NONE. UCM is intended to be the authoritative native constitutional model when exact subject, accepted lowering and runtime admission exist. Standalone computation is a separately declared portable candidate jurisdiction, not an alternate source of native authority.

## Semantic primitives and invariants

- Distinction: typed entity identifier, not a coordinate. Relation: typed directed labeled edge in a simple edge set. Match: positive injective typed pattern. Rewrite deletes matched left-side edges; removes absent variables only if no residual incident edges remain; allocates fresh right-only entities; preserves shared types; reinserts right-side edges. Refusal or hold of a candidate cannot commit graph or program changes.
- Graph profile checks referential integrity and typed edges. Counter profile requires one control node, two rooted non-overlapping chains and no orphan/extra edge. Halt is a declared label, not inferred from deadlock. Rules are patterns; whole-state invariants apply to configurations, not isolated patterns.
- Program is the canonical set of active rules. Ceiling is the maximum permitted rule set; the catalogue may contain inactive or unpermitted rules. Admitted edits can replace the active set only inside the ceiling. A proposal for external revision binds the exact parent state, occurrence, head and epoch; this implementation cannot apply such a revision. No instruction grants authority.
- Expression identity is a content-addressed syntax DAG, not general mathematical equality. The supported numerical profiles are Q(√2), certified rational enclosures and binary64 diagnostics. Unsupported operations/insufficient precision are held. No exact physical realization is claimed.
- Observation is separate from representation. The executable search profile uses exact labeled augmented configurations; isomorphism is not a general state-merging or congruence guarantee. Distinguish relational incidence, possible/admitted/evidence-supported transitions and topology. Topology means upper sets of the declared reflexive transitive reachability relation. A bounded witnessed graph is not necessarily the complete domain.

## Compiler and operation contracts

Semantic IR captures the full model. `compile` produces the non-executable authoring projection (`execution-ir` legacy wire name). `lower` produces a separately bound `executable-ir`, including guards and compiled rules. Planning IR and explicit matches are proposals; execution checks the source, match, active program, ceiling, guards, resource bounds and resulting invariants. Search cutoff is never global unreachability. Separate replay checks the observed occurrence and supplied roots; it shares authoring/compiler validation and is not a compiler proof or authenticity check. Evidence IR is local scoped evidence.

## Realization, authority and evidence

The kernel is pure over explicit inputs; optional native C17 implements candidate rewriting only. External effects and authority belong to other governed jurisdictions. CLI file I/O and stdout are host transport; native qualification tools require operator selection. Local commitments, native structural bindings and lossless representation establish only their scoped correspondence, not mathematical truth, current-use admission or authority. A historically valid occurrence or checkpoint cannot authorize its own reuse. Only separately accepted authority can revise a constitution or promote a release. No implicit conversion of UCM_UNBOUND to standalone, native fallback, production migration or automatic retry on unknown outcome.

Normative detail: [machine contract](../specifications/MACHINE_CONTRACT.md), [runtime](../specifications/RUNTIME.md), [native](../specifications/NATIVE_AND_OPTIMIZATION.md), [continuity](../specifications/CONTINUITY.md), [applications](../specifications/APPLICATIONS.md). Wire schemas remain v0.1; their actual constraints are part of this profile.
