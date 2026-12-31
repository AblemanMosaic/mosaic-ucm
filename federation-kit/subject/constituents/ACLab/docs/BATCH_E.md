# Batch E — integrated comparative qualification

Version 0.5.0a1 retains all A–D operational profiles and the exact CGRE/Atlas pins. It adds three operations, without changing the frozen CGRE engine or admitting new optimization policy. The qualification uses synthetic inputs, no real effects, and no external model calls.

## Structural invalidation recognition

For a revision, take the symmetric difference of old and new edges and collect their outgoing origins. Traverse reverse **old** edges from that set. Its visited vertices are exactly the old-ancestor affected roster used by the existing selective reachability observation contract. If an old path changes or a new path becomes possible, the first changed edge on that path starts at an origin reachable from the query vertex in the old graph; consequently a vertex outside the roster need not be recomputed. This is conservative: affected rows need not change. Include initial preparation in row counts. `invalidation-profile` returns the exact affected roster and predicted selective/full physical row counts, not timing preferences or cached reachability results. Compare all rosters with full BFS observations and all four realizations. The paired chain/isolated fixture fixes 96 vertices and one changed outgoing origin in both revisions: variation in old ancestor exposure, not edit count, explains the difference in predicted work. This does not establish that exposure alone selects the fastest realization. Timing depends on costs of graph validation, traversal, closure representation, conversion, checking and reuse. No v3 policy is fitted to target data.

## Conventional scheduling comparator

`system-milp` uses optional SciPy/HiGHS `milp`, with a time-indexed binary start variable per legal start, one-hot constraints, finish-to-start inequalities, per-slot resource capacities, and a bounded integer makespan variable. Solve lexicographic phases: makespan, variable cost (fixed cost is constant), then each start in canonical task order. Fix each integer objective before proceeding. Check read-back integrality and directly evaluate each candidate. A solver result is a numerical solver's report, **not** an exact independent optimality certificate; the finite exhaustive oracle remains the decisive comparator. Explicit timeout/solver holds are not infeasibility. The baseline uses a separate solver time limit (10 seconds per phase) rather than the ACLab producer's probe budget; it can solve a case held by the producer without changing that case's original certificate. Record the status, candidate, phase results, cost of execution, and oracle result separately. No silent fallback.

## Integrated review

`integrated-review` receives an ordered same-roster scenario family, externally expected scenario roots and a pinned LLVM source text. Only a supported, single `review_mask` pure two-argument byte function is accepted. The intended specification for every pair of bytes is `(a & 1) & (b & 1)`. Independently compare all 65,536 source input tuples against that specification, construct the ACLab rewrite, then check the transformed candidate against the source for all tuples. This interpreter path does not compile or load arbitrary submitted LLVM. In the qualification runner only the fixed authored helper is compiled by Clang at O0, ACLab-transformed O0 and Clang O2; all three implementations' outputs are compared with the intended truth table.

For each scenario:
1. Independently check the schedule certificate, gate derivation and full dependency observations; retain incomplete search and gate states.
2. Check a path or closed cut for the fixed first/last task query. Both are evidence about the graph; a path is not necessarily required for review. Check the structural invalidation profile against the full observations.
3. Pass one bit for an established finite optimum and one bit for **exclusive** signed gate support to the validated helper. Neither conflict nor an incomplete gate becomes a positive bit.
4. Construct a signed-Horn review problem from these checked observations. Positive review requires all five premises. Infeasibility or explicit exclusive gate refutation derives negative review; conflicts and unknowns do not become negative facts by default. The original gate certificate preserves any conflicting evidence. Verify the proof and closure independently. `MODEL_REVIEW_CANDIDATE_ONLY` means the declared finite model supports consideration, not that the actual proposed action or hypothetical dependency edit is permissible. Otherwise report `HELD`.

The integrated workflow itself is Python composition; the E court separately lowers, executes and replays the 16 review proofs with the pinned standalone native CGRE engine and checks their finite valuation oracles. Native graph dependency work is checked by all four arms. MILP and LLVM transformation are not CGRE scheduling or a general canonical CEIR lowering.

## Reproduce

Install qualification dependencies in a controlled Python environment (no automatic downloads in runners); Python 3.10+, CMake, C17 toolchain, Clang 17-compatible LLVM, GMP, OpenSSL, json-c; SciPy >=1.11,<2. Run `python -B VERIFY.py` before building; use distinct absent work/output paths outside the source. E alone requires only the pinned CGRE source archive, not an old ACLab evidence archive. The A–B courts separately require the exact Atlas E archive. The D historical-policy check is optional and requires the original Batch B evidence archive. All dependencies and observed environments are explicit.

```sh
python -B examples/integrated_review.py
python -B tools/run_batch_e.py --cgre-zip /path/Mosaic_CGRE_0.3.0a1_Core_Source.zip --work ../e-gcc-work --output ../e-gcc-evidence --cc gcc
```

Repeat for `clang` with distinct locations. Compare `semantic.json` (not timed reports, compiler identities or absolute LLVM source filenames). The full A–D scripts remain available. Model experiments are a separate local-operator action; no synthetic control counts as an LLM trial. Evidence and receiver proposals belong outside the source tree. See `RECEIVER_HANDOFF.md` for open jurisdictions and `contracts/research-program.json` for deferred tracks.

`tools/run_all_courts.py` is a sequential A–E wrapper; supply `--cgre-zip`, `--atlas-zip`, optional `--batch-b-evidence`, `--work`, `--output` and `--cc`. It retains stage logs and exit codes. No network acquisition or automatic LLM execution.
