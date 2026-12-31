# Mosaic Applied Computation Lab (ACLab)

**0.5.0a1 — Batch E, consolidated research release candidate**. A research companion to the pinned Mosaic CGRE 0.3.0a1 and Computational Optimization Atlas E, not a successor engine or production optimizer. The name is provisional. Four active research directions: cumulative optimization, deterministic agent reasoning, compiler optimization, executable systems engineering. Algorithm discovery, mathematical laboratory and heterogeneous computing remain deferred (see [program](contracts/research-program.json)).

## Batch A vertical slice (retained)

The lab represents a bounded, explicit finite directed graph over a fixed labeled vertex roster and a sequence of edge-set replacements. A compiler-CFG projection expresses possible control-flow arcs; a dependency projection expresses prerequisite-to-dependent arcs. Reachability is reflexive. The observable service is **every reachability row and exact old-ancestor invalidation roster at each revision**. Physical rows recomputed are separate cost observations. In Batch A, no compiler code is removed; no actual system is reconfigured. A missing path is a claim only about the declared graph, never the real world or a dynamic execution not represented by the graph.

Four realizations: complete independent Python BFS; frozen CGRE Python `Reachability`; frozen packed C17 ABI full and selective strategies. The experiment checks each complete result against BFS and the public CGRE patch operation for every target revision. Five interleaved timed trials per arm. Selection is trained on four synthetic compiler fixtures and frozen before running five structurally different dependency fixtures; one target class is intentionally unmatched. Atlas records are pinned research hints, not authorized rules. Negative transfer is retained. The learner is deliberately a tiny feature-table baseline, not generalized discovery.

## Batch B — actual compiler IR and prepared applicability

Batch B extends the original lab without modifying the pinned CGRE. It builds real Clang-generated LLVM branch graphs for source-domain training and checks a separate pure byte-function transformation against all possible inputs and normal Clang `-O2`. New operations: `inspect-v2`, `select-repeat`, `cfg-project`, `llvm-rewrite`, `llvm-verify`. Rewrites are **candidates** until separately checked. The prepared SDK retains canonical immutable input and exact policy identity; it does not cache computational results. See [Batch B contract and protocol](docs/BATCH_B.md) and [motif applicability](contracts/motif-applicability.json). Use Clang 17-compatible textual LLVM on Linux, with GCC/Clang for the pinned reachability library. Reproduce Batch B separately from Batch A:

```sh
python -B tools/run_batch_b.py --cgre-zip /path/Mosaic_CGRE_0.3.0a1_Core_Source.zip --atlas-zip /path/Mosaic_Semantic_Computational_Optimization_Atlas_E_R001.zip --work ../aclab-b-build --output ../aclab-b-results --cc gcc
```

The compiler experiment is finite and narrowly scoped. It is not a replacement for LLVM, canonical CEIR or production code qualification. All timing and build artifacts remain separate from source. See the evidence package for observed results, not this README.

## Batch C — deterministic agent reasoning

Signed Horn inference adds explicit conjunctive rules, positive/negative derivability, conflict, missing support, and scan-budget holds. `reason-solve` constructs a proof ledger; `reason-verify` independently checks derivations, closed-set completeness and exact scan accounting. `reason-session` binds a finite query roster and command budget. `reason-compile`, `reason-execute` and `reason-plan` use actual CGRE standalone graph rewrites, with independent explicit proof correspondence and native replay when a pinned engine is supplied. This is not automatic natural-language formalization or a general theorem prover. The 36 synthetic cases use an exhaustive finite oracle. Model-comparison tooling supports a separate operator-run local Ollama experiment (direct, ordinary tool, checked tool); dry-run and scripted controls are never model performance claims.

```sh
python -B examples/signed_reasoning.py
python -B tools/run_batch_c.py --cgre-zip /path/Mosaic_CGRE_0.3.0a1_Core_Source.zip --work ../aclab-c-build --output ../aclab-c-evidence --cc gcc
python -B tools/run_reason_models.py --model qwen3-coder:30b --output ../aclab-c-dry --dry-run
```

See [Batch C specification and experiment](docs/BATCH_C.md), [protocol](contracts/reasoning-protocol.json) and reasoning schemas. The real-model comparison is not established by the host court. The Python signed-Horn service itself runs without the CGRE build.

## Batch D — executable systems engineering

Bounded integer-slot scheduling separates physical feasibility, optimization and evidentiary support. `system-solve` conducts exact bounded search; `system-verify` checks feasibility and independently enumerates the finite domain for complete claims. `system-investigate` compares pinned scenarios and projects dependencies; `system-impact` checks paths/cuts. Budget holds never establish optimality or infeasibility. Signed gate support is separate from scheduling and grants no authority, including for hypothetical dependency removal. All fixtures are synthetic, with abstract cost/time units. Native CGRE conducts dependencies and gates, not scheduling. See [Batch D contract](docs/BATCH_D.md), [system protocol](contracts/system-protocol.json), and scenario/certificate schemas. Run `python -B examples/system_investigation.py` for the Python-only example; `tools/run_batch_d.py` reproduces the pinned native court. The optional exact Batch B policy is held for unmatched classes.

## Batch E — integrated comparative qualification

Three new operations: `invalidation-profile` computes the exact old-ancestor invalidation roster without materializing full closure; `system-milp` supplies a conventional time-indexed SciPy/HiGHS scheduling baseline; `integrated-review` composes checked schedules, dependency witnesses, independently validated byte-function translation and signed review reasoning. Its review candidate grants no authority, and a solver result does not upgrade a held scheduling certificate. The optional `qualification` extra provides SciPy and jsonschema; the ordinary Python service needs no SciPy. See [Batch E specification](docs/BATCH_E.md), [machine protocol](contracts/integrated-protocol.json), and [receiver handoff](docs/RECEIVER_HANDOFF.md).

```sh
python -B examples/integrated_review.py
python -B tools/run_batch_e.py --cgre-zip /path/Mosaic_CGRE_0.3.0a1_Core_Source.zip --work ../e-gcc-work --output ../e-gcc-evidence --cc gcc
```

Repeat with `clang` and distinct work/output locations. The earlier A–D experiments are independently reproducible with their existing scripts. See the separate evidence archive for actual results and limitations. No actual model trials or real site data are supplied by this release. The original three deferred tracks remain in the program register.

## Run

Python 3.10+, with `jsonschema>=4.18,<5` installed for the schema checks and actual CGRE API. Linux CMake, GCC or Clang. No network acquisition or implicit fallback. Verify both source archives and build out of tree:

```sh
python -B VERIFY.py
export PYTHONPATH="$PWD/src"
python -B -m mosaic_aclab discover
python -B -m unittest discover -s tests -v
python -B examples/agent_reasoning.py
python -B tools/run_experiment.py --cgre-zip /path/Mosaic_CGRE_0.3.0a1_Core_Source.zip --atlas-zip /path/Mosaic_Semantic_Computational_Optimization_Atlas_E_R001.zip --work ../aclab-build --output ../aclab-results --cc gcc
```

Work and output must be absent paths outside source; exact input hashes in `src/mosaic_aclab/pins.json`. A–B use the Linux packed-library build; C uses the full pinned CGRE build (C17, CMake, GMP, OpenSSL, json-c). Python BFS and query witnesses work without CGRE; CGRE Python arm requires the frozen Python source on `PYTHONPATH`; native arms need an explicit operator-trusted shared library and expected SHA-256. The full experiment verifies exact archives, inventories, and builds the pinned source. No arbitrary code or untrusted libraries should be loaded. The direct SDK assumes trusted in-process input and is not a security sandbox.

## Agent interface

`python -B -m mosaic_aclab discover` lists all 28 operations. SDK: `from mosaic_aclab.cli import invoke`. JSON CLI `--input FILE` (or stdin), explicit `--arm`, `--library`, `--library-sha256` for native arms. `inspect`, `run`, `verify`, `query`, `verify-query`, `select` return structured records; explicit refusal exit 2, held selections can be successful transport exit 0. No result authorizes action. See [AGENTS.md](AGENTS.md), [skill](skills/aclab/SKILL.md), [contract](docs/CONTRACT.md), [experiment design](docs/EXPERIMENT.md), and [roadmap](docs/ROADMAP.md). Python package install optional via `pip install .` in controlled environment.

Source contains only implementation, contracts, fixtures/generators, tests and documentation. Measurements, actual build logs, frozen policy, and replay records belong in a separate evidence archive. `VERIFY.py` checks exact source integrity only. No UCM/UGK/CMBA/THR/SemCrys receiver integration or current-use authority is claimed for Batches A–E. No upstream CGRE or Atlas files changed. Apache-2.0.
