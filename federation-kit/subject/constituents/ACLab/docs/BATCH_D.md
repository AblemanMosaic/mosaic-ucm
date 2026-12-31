# Batch D — executable systems engineering

## Jurisdiction and objective

Synthetic construction workflow, not actual job data, scheduling advice or legal clearance. Mandatory nonpreemptive tasks have fixed integer durations, releases, deadlines, resource demands and fixed cost. Calendar capacities and rates are exact per slot. Intervals are half-open [start, start+duration). Dependencies are finish-to-start. A cycle of positive-duration tasks is infeasible. Costs are abstract integer units, not currency. Optimize earliest makespan, then least total cost, then lexicographically smallest start vector in sorted task order. No claim about other objectives.

Profile: up to 16 slots, eight tasks, four resources, 250,000 Cartesian start assignments (also bounding nonempty prefix domains). Runtime validation enforces sorted unique task/edge identities, dimensions, integer types, references and signed gate profile; schemas are structural subsets. Topological DFS maintains calendar loads and prunes with incumbent makespan. One probe is one attempted start value. Exact completion at budget boundary is allowed; when another probe is required return HELD_SEARCH_BUDGET. A verified incumbent is feasible, not necessarily optimal. No incumbent at cutoff is not infeasibility.

The independent checker directly evaluates capacities, precedence, deadlines, load rows, cost and makespan. It exhaustively enumerates the finite Cartesian domain for complete claims without calling producer search. For held claims it verifies a supplied incumbent and the stated hold boundary, not the necessity of the hold. Probe and leaf counts are reported, not independently checked by the oracle. This is not an industrial-scale solver.

## Separate evidentiary gate

The Batch C signed-Horn proof system checks the declared query `proceed` separately. CONFLICT, REFUTED, UNDETERMINED and HELD_BUDGET remain distinct and hold the proceed standing. Only a checked optimum and SUPPORTED gate yield MODEL_SUPPORT_ONLY, never permission. Hypothetical removal of a dependency is not evidence it may be removed; the gate does not check that change's legality or physical meaning. External facts must be authored and validated independently.

## Protocol

`system-fixtures` yields sixteen scenarios. `system-solve` requires exact problem root. `system-verify` also requires certificate root. `system-investigate` binds ordered scenarios with identical sorted task roster and expected roots, compares each complete optimum with the first scenario if optimal, projects dependencies, and checks full graph closure. No delta for held or infeasible results. `system-impact` checks path/cut witnesses by revision/source/target index. Edge direction is prerequisite to dependent, reachability reflexive. Calendar and gate changes can matter even if graph closure does not change. Native CGRE conducts dependency and signed-gate subproblems, not schedule search.

## Reproduction

Predeclared sixteen scenarios: baseline; permit conflict, missing permit, stop; release delay; capacity shortage; outage; deadline; cycle; dependency removal alone and with delay; two search-budget cases; gate budget; high-cost window and cost tie-break. Research oracle also enumerates held cases separately; its optimum does not enter the held certificate. All 12 ordered distinct task pairs per revision checked. Four graph realizations, five trials each; complete observation checked. Execute and replay each gate against reference and native CGRE; compare finite valuation oracle. Five producer/checker/oracle timing trials per scenario. Optional exact Batch B evidence tests historical selection on the new projection; require unmatched-class hold. No silent fallback, no training on target cases, no general speedup claim.

```sh
python -B examples/system_investigation.py
python -B tools/run_batch_d.py --cgre-zip /path/Mosaic_CGRE_0.3.0a1_Core_Source.zip --batch-b-evidence /path/Mosaic_ACLab_Batch_B_Evidence.zip --work ../aclab-d-build --output ../aclab-d-evidence --cc gcc
```

Repeat with `clang` and separate absent work/output locations outside source. Exact archive pins enforced. No network, effects, adversarial campaign or LLM calls. No site data, CP-SAT comparison, general stochastic scheduling, schedule lowering to CGRE/CEIR, receiver registration, Windows court or external acceptance asserted. Batch E consolidates A–D, compares competent scheduling baselines, preserves the model-run handoff, and qualifies real authored data only if supplied. Earlier results are inherited unless rerun. Deferred directions remain out of scope.
