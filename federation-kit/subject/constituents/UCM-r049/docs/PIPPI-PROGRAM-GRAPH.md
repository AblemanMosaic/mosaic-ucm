# P/PPI Program Graph

The Program Graph is P/PPI's content-addressed roadmap and goal model. It gives a human or agent one durable answer to four questions: what outcome is being pursued, what is ready now, what is blocked, and what evidence is required before anything may be called complete. It is an information-only projection. It does not dispatch work, grant authority, or turn progress into evidence.

## Four constitutional layers

- **S — Specification:** the objective, outcome vocabulary, node kinds, edge kinds, and status vocabulary.
- **CM1 — hard constraints:** exact subject and predecessor bindings; an acyclic prerequisite/refinement subgraph; required acceptance cases; direct acceptance predicates; executable check identifiers; and evidence for closure. Unknown dependency state fails closed.
- **CM2 — preferences:** lexicographic ranking among work that already satisfies CM1. Priority, risk reduction, unblock value, and estimated cost can order eligible work, but cannot bypass a prerequisite, blocker, hold, or missing acceptance proof.
- **IC — instance configuration:** project, subject, journal head, standards, owner roles, environments, and descriptive work budget for this exact graph.

## Graph vocabulary

Nodes are `GOAL`, `STAGE`, `ACCEPTANCE_CASE`, `WORK_UNIT`, `FINDING`, `DECISION`, `ARTIFACT`, `EVIDENCE`, or `BLOCKER`. Edges are `REFINES_AND`, `REFINES_OR`, `PREREQUISITE`, `BLOCKS`, `ADDRESSES`, `PRODUCES`, `SUPPORTS`, `SUPERSEDES`, or `RELATED_TO`.

The Program Graph is deliberately not the Dependency and Evidence Graph. The Program Graph answers *which governed work should happen next?* DEG answers *which claims and evidence are invalidated by changed dependencies?* They may cross-reference roots, but neither substitutes for the other.

## Closure and projection

An `ACCEPTANCE_CASE` can be `CLOSED` only when it names its own predicate, a real check identifier, and at least one evidence root. r042 makes “real” referential rather than nominal: the identifier and evidence root must resolve in the graph's exact-subject Review Evidence Catalog. A `WORK_UNIT` can be closed only when its `ADDRESSES` target is a closed acceptance case. The read-only projection requires an independently supplied expected graph root, then derives ready and blocked work, counts statuses, shows every required acceptance case, and selects the next eligible work by CM2 ranking.

Every projection also carries a separately rooted `agent_context`. It names the selected P/PPI rules, selection reasons, exact graph/subject/next-work variables, source roots, and reminders required for the next agent step. This is a visible context-injection surface, not evidence or authority.

Use:

```text
pippi program-graph-contract
pippi program-graph-build REQUEST.json
pippi program-graph-project {"graph": ..., "expected_graph_root": "..."}
```

The public ABI surfaces are `DISCOVER_PROGRAM_GRAPH_CONTRACT`, `BUILD_PROGRAM_GRAPH`, and `PROJECT_PROGRAM_GRAPH`.

## Read-only collaboration transports

A future multi-machine projection can bind a DKN signer identity, artifact root, publication receipt, and declared outgoing read-only path for each publisher, plus read-only retrieval locations for collaborators. Paths are locators only: they convey neither identity nor authority. A sync cycle must discover bytes, verify the DKN/signature and artifact root, compare Program Graph heads, and create an explicit import or integration work unit. It must never silently merge a shared folder. This keeps local workspaces parsimonious while making new systems and workflow machinery discoverable across sessions and machines.

## r039–r040 demonstration

[`examples/program-review-r041/PROGRAM-GRAPH.json`](../examples/program-review-r041/PROGRAM-GRAPH.json) records the r039 TSS HOLD, the r040 repairs, the three r040 residual findings, and the corresponding r041 work. Its projection chooses the criterion-specific matrix repair first because it is ready and has the greatest declared risk reduction. That ranking is advisory; it authorizes nothing.

