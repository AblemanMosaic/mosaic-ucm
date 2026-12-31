# Maturity Turn 3 — general HLIR starter R001

Standing INFORMATION_ONLY; authority effect NONE; g0 CLOSED. A **local proposed profile**, not canonical MCIR/CEIR, not independent admission, not a complete Turn 3. The inherited four-turn program in MATURITY-PROGRAM.md is historical; this is the later six-turn maturity program. Preserve the Turn 2 source and source-bound evidence for historical replay. No modifications to previous compiler/parser/runtime implementations.

## Source and resource contract

Profile `mcct.hlir.general.region.v1`. One ASCII S-expression module per file; semicolon comments. Source <=65536 bytes, <=16000 tokens, <=48 nested lists. Identifiers `[a-z][a-z0-9_]{0,31}`; `true` and `false` reserved as local names. A module has the following exact shape:

```
(module client (effects input)
 (imports (import lib f (params u64 ref) (returns u64) (effects none)))
 (exports main)
 (fn main (params) (returns u64)
  (body (let a (alloc (u64 3)) (call lib f (u64 7) a)))))
```

Types are `u64`, `bool`, and opaque `ref` (a handle to a mutable u64 array, not an integer or hardware pointer). No casts, null, pointer arithmetic, deallocation, reference storage in heap cells, records, strings, signed numbers, FFI or other effects. Parameters and returns may be refs. All references live for exactly one request; aliases share the same allocation. `alloc` accepts zero; all cells are initially zero; allocation is charged against both heap-cell and allocation-count limits. No recycling. Heap mutations are internal and unobservable except through computation, with no output committed on refusal. Boolean representation is 0 or 1. Equality is same-type equality, including ref identity. Functions may recursively call themselves or other declared functions (including cross-module cycles). All module-local functions are declared before checking bodies. Import signatures include the declaring module's effect class, which is a conservative upper bound; `none` cannot import `input`. Cross-module references must be explicitly imported and exported; no wildcard or implicit library lookup. Module-local calls explicitly use their own module name.

Expression rules: `(u64 N)` is an unsigned decimal literal without leading zeros; `true`, `false`, local variables; `(let name value body)` binds once; `(if condition yes no)` evaluates only the selected branch; `(require condition value)` refuses REQUIRE on false; `(fold index accumulator count initial body)` evaluates count, checks loop limit, then initial and body once per index 0..count-1. Accumulator type is fixed. No local shadowing. `(call module fn args...)` evaluates operands left-to-right before entering the callee. `(add|sub|mul|band|bor|bxor|shl|lshr|lt x y)` on u64; add/sub/mul modulo 2^64, shift >=64 refuses SHIFT_RANGE. `(eq x y)` same type; `(and x y)`, `(or x y)` short-circuit, `(not x)`. `(alloc n)`, `(length ref)`, `(load ref i)`, `(store ref i v)` returns v; all operands evaluated left-to-right *before* bounds check. `(input_len)`, `(input_byte i)` require input effect; request bytes are immutable and indexing outside request refuses INPUT_BOUNDS. No OS-level I/O primitives. External wrapper supplies bounded request bytes and receives one JSON outcome; this is not a UGK grant. Entry must be exported, take no parameters and return u64.

Every entered expression charges one fuel unit before operands. A function call (including entry) charges one call depth until return; its call expression separately charges fuel. On allocation first check cells, then allocation count. Loop check occurs before initial accumulator. Resource exhaustion yields RESOURCE_HELD with FUEL, CALL_DEPTH, HEAP_CELLS, ALLOCATIONS or LOOP_LIMIT, not language refusal or universal failure. Oversized input gives INPUT_REFUSED/INPUT_LIMIT before any execution. Host failure is not semantic correspondence. The runtime is not a process sandbox. Runtime budget config is explicit and bound into image identity. Limits in ABI.

## Compilation and evidence

`compile` produces a checked, source-bound JSON object; `link` rebuilds each object from its source and checks the complete signature/visibility roster, validates entry and budget, sorts by module name and emits a domain-separated linked identity. Objects are **local typed IR objects**, not standalone native relocatables. After linking, C lowering emits one translation unit per module plus runtime and header; GCC and Clang separately compile to actual native objects and link executables. This is transitional hosted lowering, not direct ISA emission or expanded self-hosting. All scalar representations in the generated C ABI are uint64_t, with ref opacity and bool discipline enforced by the checked source and closed executable, not an external ABI safety guarantee. No external calls allowed in HLIR. The tree witness shares the checked frontend/IR, but has a separately implemented evaluator, heap and control flow. Independent parser/type judgments and independent direct backend remain required. Do not treat toolchain diversity as frontend independence. Existing Turn 1 independent semantics remain unchanged for the old profiles.

The journal fixture splits previous linkage functionality into `bytes` library and `journal` client. Allocated arrays hold prior and current computed digests, with mutation through imported reference-taking functions. It consumes the same count/sequence/root/predecessor wire as T2. It validates the row sequence, equality of recorded and recomputed roots and predecessor linkage; result is u64 count (the legacy adapter normalizes 8 little-endian bytes). Failure order is defined for this new profile; inherited wire comparison is only success/value or ordinary REQUIRE refusal; not full refusal or fuel identity. This **does not** parse JSON, produce canonical JSON, compute SHA in general HLIR, verify signatures, reconcile permit namespaces or remove the hosted typed projection. The pinned supplementary archive is optionally read in memory, with 138 event-body roots recomputed using the existing separate T2 serializer. No raw receipt bytes or wire persisted in source/evidence; derived input hashes are private evidence. The historical fixed compiler is freshly regenerated, checked against its exact pin, and its newly emitted legacy receiver used for additional witness; no archived ELF execution. No live access.

## Operations

Run from clean source export with Python 3.10+; native builder qualification Linux x86-64, GCC and Clang. All output must be fresh paths outside source. `VERIFY.py` before any work.

```
python -B VERIFY.py
python -B -m unittest discover -s tests -v
python -B tools/hlir-general.py discover
python -B tools/hlir-general.py compile --source fixtures/maturity3/bytes.hlir --out ../bytes.object.json
python -B tools/hlir-general.py compile --source fixtures/maturity3/journal.hlir --out ../journal.object.json
python -B tools/hlir-general.py link --object ../bytes.object.json --object ../journal.object.json --config fixtures/maturity3/journal-config.json --out ../journal.image.json
python -B tools/hlir-general.py evaluate --image ../journal.image.json --input /private/linkage-wire.bin
python -B tools/hlir-general.py emit --image ../journal.image.json --out ../generated-c
python -B tools/hlir-general.py build --image ../journal.image.json --compiler gcc --out ../native-build
python -B tools/hlir-general.py qualify --out ../t3-evidence --supplementary /private/supplementary-r001.zip --authorize-fixture-execution
python -B tools/hlir-general.py verify --evidence ../t3-evidence --supplementary /private/supplementary-r001.zip
```

Omit `--supplementary` on both qualify and verify for synthetic-only campaign. Verification without the private input on a recorded campaign checks stored records but does not recompute the private case. Passive verification replays tree results and lowering source binding, not actual retained native executions or authenticity. Qualification uses Turn 1 comparison contract; disagreements hold, no voting. Host-specific binaries and compiler identity remain in occurrence, not portable computational correspondence. No timing/performance claims. Evidence is source-manifest bound; use historical exports for historical campaigns.

## R002 continuation gates

1. Separately authored source semantics and parser/type judgments, independent refusal/fuel verification, typed record and byte/string representation, richer region lifetime design (avoid premature unrestricted pointers). Expand conventional witnesses and runtime controls through ordinary qualification.
2. Canonicalized object interfaces, explicit dependency/link identity and direct native lowering plan; native relocations/linker/runtime architecture with independent ISA witness. Compare C transitional vs direct emitter rather than silently replacing legacy fixed point.
3. Native JSON decoding, typed tree construction and canonicalization on a precisely shared UCL-OP domain. Reuse old native hash with explicit ABI until migrated and witnessed. Explicit distinction between UCM UCL-OP and MosaiCOS LF domain. Exact preimage preservation, streaming byte output, effect declarations/UGK fixture mediation with no live grants.
4. Full multi-module receipt shadow: compare original donors, existing T2 native split/fused receivers, new general implementation and independent semantics. Preserve historical private pins, explicit consumed-permit join hold, unreviewed r049 claim ceiling and trust-root holds. Investigate Ultra Legend/RSC/ACLab learning proposals; do not mutate authoritative Legend. Independent reviewer and host reproduction before progression to expanded self-hosting (maturity Turn 4).

### Builder corrections during R001

The zero-allocation configuration exposed two build-time diagnostics (unsigned comparison with zero, then an optimizer array-bounds warning for a one-element handle table). The final C runtime compares the monotonic count by equality, reserves a non-addressable padding element, marks termination `_Noreturn`, and checks `r <= ALLOCATIONS` as well as the allocated-count bound. No warning class was newly disabled to address either failure. Refusal normalization for the inherited linkage receiver requires its exact assertion status 10 and zero output; crashes or other statuses are not semantic REQUIRE. The ordinary selector-based control module compares wrapping arithmetic, short-circuiting, evaluation order, bounds, zero allocation, input bounds and reference identity across fresh GCC/Clang builds. No adversarial campaign.
