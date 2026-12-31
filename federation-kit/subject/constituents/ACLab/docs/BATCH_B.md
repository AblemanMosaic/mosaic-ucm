# Batch B — cumulative optimization and compiler realization

## Scope and hypotheses

The frozen CGRE and Atlas E pins are unchanged. Batch A operations and graph semantics remain available. This research adds a prepared applicability profile, actual compiler IR projection, and a separate verified byte-function transformation. The latter is **not** implemented by CGRE rewriting or admitted as canonical CEIR. It is a bounded companion experiment. No source or real-world effects are automatically authorized.

1. Reusing a prepared recognition context should reduce the overhead of repeated realization selection. It must not cache outcomes, trust mutable input, or erase a change of problem/policy identity.
2. A policy fitted on actual compiler branch-graph projections should select useful realizations on previously unmeasured synthetic system dependencies. Report both unfavorable transfers and unmatched cells.
3. A strictly bounded LLVM transformation should retain every defined return value and preserve the module shell. Compare with original Clang `-O0` IR and normal `-O2` (not a deliberately poor compiler baseline).

## Protocol

Predeclared fixture roster and all timing loops in `src/mosaic_aclab/batch_b.py`. Four generated C functions' revision sequences (24 or 32 authored labels, local/broad second-successor edits, 7 snapshots each) compile via Clang -O0. Parse actual intraprocedural `br` and `ret` terminators, preserve explicit block labels, reject unsupported control constructs and roster changes. Provenance binds each C source, LLVM text and projection. This is possible control flow, not dynamic execution, and not industrial software. The C branch functions are never executed. Target 11 independently generated dependency graph fixtures: six matched cells, five intended held (unchanged, intermediate, different size/horizon); actual outcomes determine the denominator. No target measurement in training. Four original realization arms, five cyclically interleaved trials per arm/fixture, complete BFS observation equality. Recognition timings use 31 fresh samples/101 warm samples; 5 repeats of horizons 1,4,16,64, including preparation. All target timings and negative/held observations retained. No claim of statistically significant speedup or causal transfer beyond this experiment. Recognition-only reuse repeats on the exact same immutable problem and policy; a new graph or policy requires fresh preparation.

## Byte-function IR profile

Clang-generated textual LLVM, 1–2 `i8 noundef zeroext` arguments, `zeroext i8` return, single `entry` block. Only aligned local i8 allocas, initialized local loads/stores, `zext i8 -> i32`, `trunc i32 -> i8`, add/sub/mul/xor/and/or i8/i32, and return. No calls, pointers escaping, branches, volatile accesses, shifts, division, general SSA, memory or interprocedural claims. SSA and widths validated; i8 modulo projection is algebraically valid for supported operations on defined operands. Candidate rewrites the body to i8 operations, promotes local slots and cancels simple identities. Original function headers and all outside-body text remain identical. Candidate is unverified until separate exhaustive checker passes. Independent concrete checker executes both parsed bodies for every input (256 or 65,536), checks signed/unsigned no-wrap flags and rejects poison. It shares the restricted parser; not independent LLVM implementation or external formal verification. It checks only pure function bodies within the exact defined input scope, not arbitrary module initialization, target ABI correctness, LLVM full semantics, or arbitrary untrusted source. Do not compile/load arbitrary user-provided modules. The fixed authored C fixtures are compiled and their three native binaries exhaustively compared with separately authored Python source-intent oracles. Hash full truth tables. FFI sweep timings include Python dispatch, not reliable machine-cycle measurements. Total validation cost is explicit; no net compiler speed claim if validation dominates.

## Machine operations

* `inspect-v2`: graph revision input, typed feature bands and exact problem root.
* `select-repeat`: `{problem,expected_problem_root,policy,expected_policy_root,count}`; 1..256 fresh choices after one local preparation. Holds remain explicit. `prepare_problem` and `prepare_policy` / `select_prepared` SDK for local reuse; objects not deserializable as trusted authority, no public new C ABI.
* `cfg-project`: `{id,function,modules}` LLVM strings; projection and provenance. No compiler subprocess in this operation.
* `llvm-rewrite`: `{source}` LLVM text; unverified candidate.
* `llvm-verify`: `{source,candidate}`; exhaustive return-value and definedness correspondence within profile or refusal. No external compiler process in this operation.

`select` remains the Batch A v1 operation. v2 policy is not interchangeable with v1. Typed motif mapping in `contracts/motif-applicability.json`; lookup authored against actual pinned Atlas entries. No automatic successor registry, no authority. No native CEIR extension, new SemCrys, UGK, CMBA, THR, MCRM, CCP or Pippi receiver acceptance. All original UCM holds persist. Deferred directions 2,4,6 remain deferred.
