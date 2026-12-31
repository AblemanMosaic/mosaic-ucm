# P/PPI Typed Review Program

The Typed Review Program turns “review this thoroughly” into a bounded, inspectable program. It fixes the exact subject, lane denominator, criteria, predicates, methods, depth, coverage, reviewer roles, tools, environments, and stopping rule before findings are used. It directly addresses serial trickling: a useful first list is not permitted to masquerade as comprehensive coverage.

## Four constitutional layers

- **S — Specification:** subject class, review objective, lane vocabulary, methods, depth levels, and coverage levels.
- **CM1 — hard constraints:** exact subject binding; required lanes and obligations; criterion-specific predicates; evidence for PASS; preservation of counterevidence and unknowns; and fail-closed uncovered obligations.
- **CM2 — preferences:** lane order, bounded quiet-pass window, and severity order. CM2 chooses how to spend attention only after CM1 fixes the denominator.
- **IC — instance configuration:** subject and artifact roots, scope, reviewer-role roots, environments, tools, and review budget.

## Default lanes

The fixed vocabulary is `HAPPY_PATH`, `SEMANTIC_CORRECTNESS`, `ARCHITECTURE_CONFORMANCE`, `EVIDENCE_CUSTODY`, `FAIL_CLOSED_HARDENING`, `RECOVERY_UNCERTAINTY`, `PORTABILITY_DETERMINISM`, `PERFORMANCE_RESOURCE`, `HUMAN_PROJECTION`, `INTEGRATION_INTEROP`, and `PACKAGING_RELEASE`. A plan may mark a lane not applicable, but it cannot silently omit a required lane.

Each applicable lane contains obligations. An obligation names a criterion and a predicate, then fixes a required method (`INSPECT`, `TEST`, `REPLAY`, `RECOMPUTE`, `ANALYZE`, or `OBSERVE`), depth, coverage, and expected result. Evaluation requires an independently supplied expected plan root. An observation must use that exact predicate and an executable check identifier. A proxy check for some other invariant or a resealed smaller plan refuses. r042 also requires every PASS to resolve through a rooted Review Evidence Catalog. The catalog proves that the check exists in the named qualification receipt, operator result, or tool record; binds that record to the exact subject; and derives its independence level from the record type rather than trusting a caller label.

## Saturation

The saturation vocabulary is assurance-aware: `CONSTRUCTION_SATURATED_FOR_DECLARED_SCOPE`, `OPERATOR_SATURATED_FOR_DECLARED_SCOPE`, and `INDEPENDENT_SATURATED_FOR_DECLARED_SCOPE`. Each requires:

1. every required obligation has direct PASS evidence;
2. no open finding remains; and
3. the configured number of recent passes each covers the denominator and reports no new actionable finding.

The returned level cannot exceed the weakest minimum-independence obligation. Builder evidence can therefore close construction work without being relabelled independent. Every status means only that the declared stopping policy was met for the exact subject and scope. It is not proof of bug absence, correctness outside the lane denominator, publication permission, deployment authority, or enforced-host coverage.

Every evaluation carries a separately rooted `agent_context` with the selected review and claim-discipline rules, saturation reason, open-finding count, incomplete obligations, source roots, and next reminder. This makes each tool response a deterministic context-injection opportunity while keeping the context visibly separate from the evidential result.

Use:

```text
pippi typed-review-contract
pippi typed-review-plan REQUEST.json
pippi typed-review-finding REQUEST.json
pippi typed-review-evaluate REQUEST.json
```

The Review Evidence Catalog is available through `BUILD_REVIEW_TOOL_CHECK`, `BUILD_REVIEW_EVIDENCE_CATALOG`, and `VERIFY_REVIEW_EVIDENCE_CATALOG`; the public CLI and ABI expose the same operations.

## r039–r040 demonstration

The records under [`examples/program-review-r041`](../examples/program-review-r041/) import the exact r039 and r040 reviewer findings and reports by SHA-256. Separate review plans preserve the subject change. The r039 evaluation records the matrix, snapshot, and focused-handoff failures. The r040 evaluation records the two successful repairs while preserving three residual LOW findings. Both correctly return `CONTINUE`; neither launders an incomplete review into saturation.

