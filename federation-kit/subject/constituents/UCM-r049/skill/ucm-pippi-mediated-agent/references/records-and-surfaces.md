# Pippi records and surfaces

## Active ABI surfaces

Use `ucm.invoke` with the exact request schema advertised by `ucm capabilities`:

1. `BUILD_PIPPI_CONTEXT`
2. `BUILD_PIPPI_MODEL_DRAFT`
3. `EVALUATE_PIPPI_DRAFT`
4. `BUILD_PIPPI_HUMAN_PROJECTION`
5. `BUILD_PIPPI_CONSTITUTIONAL_EXCEPTION`
6. `BUILD_PIPPI_TURN_ENVELOPE`

For qualification work, use the neutral companion surfaces rather than an
application-local duplicate:

1. `BUILD_QUALIFICATION_RUN_CONTRACT`
2. `BUILD_QUALIFICATION_RUN_LEASE`
3. `BUILD_QUALIFICATION_CASE_RESULT`
4. `EVALUATE_QUALIFICATION_RUN`
5. `SEAL_QUALIFICATION_RESULT`
6. `PREPARE_QUALIFICATION_CAMPAIGN_ADVANCE`

All six are pure computation. Signed external validator and lease receipts are
inputs; case execution, resource locking, restoration and campaign writes are
not performed by these surfaces.

Use `BUILD_DEVELOPMENT_OBSERVATORY` only as a read-only projection over rooted
standards, Pippi, launcher, exception, and journal records.

For persistent roadmap and review work, use:

1. `DISCOVER_PROGRAM_GRAPH_CONTRACT`
2. `BUILD_PROGRAM_GRAPH`
3. `PROJECT_PROGRAM_GRAPH`
4. `DISCOVER_TYPED_REVIEW_PROGRAM_CONTRACT`
5. `BUILD_TYPED_REVIEW_PLAN`
6. `BUILD_TYPED_REVIEW_FINDING`
7. `EVALUATE_TYPED_REVIEW`

The Program Graph and Typed Review Program are distinct exact subjects. A
review finding influences roadmap state only through an explicit disposition.
Agent-facing projections include a rooted, non-authorizing response-context
record; preserve it alongside the substantive result instead of treating it as
evidence.

For constitutional practices and repeated failure boundaries, use:

1. `DISCOVER_CONSTITUTIONAL_PRACTICES`
2. `SEARCH_CONSTITUTIONAL_PRACTICES`
3. `EXPLAIN_CONSTITUTIONAL_PRACTICE`
4. `SCAN_CONSTITUTIONAL_BOUNDARIES`
5. `BUILD_PRACTICE_REVIEW_TEMPLATE`
6. `EVALUATE_CONSTITUTIONAL_PRACTICES`

The registry and retrieval surfaces are pure and telemetry-free. Search and
explanation return rooted `agent_context`; scanning returns conservative
candidates that require adjudication. A match can select review obligations or
context, but it cannot close a Program Graph case, prove a finding, or grant
authority.

## Campaign CLI

```text
ucm pippi-create CONTEXT WORKSPACE
ucm pippi-record-turn WORKSPACE CONTEXT DRAFT DECISION PROJECTION TURN --event-id ID
ucm pippi-status WORKSPACE --view HUMAN
ucm pippi-next WORKSPACE
ucm pippi-explain WORKSPACE
ucm pippi-verify WORKSPACE
```

The CLI may be invoked as `python -m ucm` when UCM is not installed as `ucm`.
Discover current schemas and fields from the capability registry instead of
copying stale examples.

## Record relationships

- Context binds session, subject, policies, capability registry, profile,
  jurisdiction, retained-context roots, and mediated channels.
- Draft binds the exact observable text and the complete proposal denominator.
- Decision binds the draft, semantic status, policy-evaluation roots, and one
  disposition per proposal.
- Projection binds the draft and decision; annotations supplement but do not
  alter the original text.
- Exception binds the held proposal, missing rule, affected obligations, and
  any external decision or successor policy.
- Turn binds the ordered predecessor, all mediation records, and exact tool
  proposal, dispatch-receipt, and result roots.
- Journal events make the session portable. A projection or summary is not a
  substitute for the journal.

