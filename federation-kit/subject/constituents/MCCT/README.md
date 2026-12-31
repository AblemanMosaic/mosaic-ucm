# Mosaic Constitutional Computing Toolchain — 0.11.0a1 (Substrate self-hosting SS3 R001)

**Builder candidate / INFORMATION_ONLY / authority_effect NONE / g0 CLOSED.** This is a consolidated source tree, not a GCC fork release, not a generally verified compiler, and not canonical MCIR or CEIR admission. Source and historical evidence are distributed separately. The exact A–J archives are preserved in the history package; they are not needed for ordinary direct compilation. No dependency downloads or installations are performed automatically.

## New: integrated native substrate SS3

Seven native HLIR tools now participate in a host-coordinated closed graph-to-I64 fixture pipeline with concrete outcome-gated RSC, actual UGK r178 conformance-fixture checkpoints, and a separately domain-bound native evidence fold. Original validation, orchestration and authority remain external. Start with `docs/LOCAL-INTEGRATION.md`, `docs/SUBSTRATE3-INTEGRATION.md`, `spec/substrate3-abi.json` and `spec/substrate3-local-receiver.json`. Local WSL qualification, full substrate self-hosting, canonical MCIR/CEIR, live effects and active replacement remain held.

## Prior: substrate self-hosting SS2

Four new HLIR-native tools implement bounded canonical serialization, exact Native Core I64 lowering, RSC configuration predicates/selection, and matched CGRE graph rewriting. Original source validators and governance remain external; Tessera hard-obligation membership and trace masks are projected without claiming a preservation proof. Shared canonical serialization does not merge semantic identities. See `docs/SUBSTRATE2-MODELING.md` and `spec/substrate2-abi.json`. All ordinary native tool emission uses the existing compact self-hosted compiler.

## Prior: substrate self-hosting SS1

The self-hosted arena compiler now generates standalone SHA-256 and a bounded HLIR realization of the pinned UCM Native Core I64 projection executor. Native tools consume actual bytes and canonical `.ucln` source projections, with outer/code/body commitments and checked signed arithmetic. Shared hashing does not replace upstream canonicalization, identity, authority, or signatures. `spec/substrate1-abi.json` describes the native receiver ABI; `docs/SUBSTRATE-SELFHOSTING.md` records source binding, three-turn program, replay and explicit holds. No canonical MCIR/CEIR admission or full UCL-SH migration.

## New: diverse self-hosting and scoped compiler improvement (SH3 of three)

Four native compiler variants reproduce themselves from actual HLIR. The baseline and compact variants additionally converge from separately lowered GCC- and Clang-built C witness seeds. The compact realization uses shorter x86-64 immediates when a value fits in u32; both exact-prefix cache variants remain research alternatives. The actual UCM size selector chooses COMPACT for the local campaign, not production admission. The ordinary native path still uses no conventional toolchain after the initial seed. The C witness is optional qualification only. See `docs/SH3-QUALIFICATION.md`, `docs/SH3-INDEPENDENT-REVIEW.md`, and `docs/MOSAiCOS-RECEIVER.md`.

```sh
python -B VERIFY.py
python -B tools/mcct.py sh3-seed --variant compact --out ../seed
```

This emits a seed only. The historical baseline is retained exactly. No whole-MCCT or MosaiCOS self-hosting, independent admission, general MCIR/CEIR, live UGK, licensing or public release is asserted. Historical source and evidence remain separate.

## New: actual source-to-ELF self-hosting (SH2 of three)

The scoped native arena compiler is itself authored in `fixtures/selfhost2/native_compiler.hlir`. It accepts actual source text, parses and checks it, selects and encodes x86-64 instructions, allocates stack slots, resolves calls and branches and emits a complete static ELF. The Python seed generates the first native compiler; that compiler produces a distinct stage 2 from the same high-level source, then stages 2–4 reproduce the same entire ELF. It also emits a normalized typed syntax/binding witness on `(inspect <module>)` requests. This is a builder-observed **scoped native self-hosting fixed point**, not self-hosting of the full MCCT ecosystem, UCM/UGK or MosaiCOS, universal correctness or canonical MCIR/CEIR. Read `docs/NATIVE-SELFHOST-COMPILER.md` and `spec/selfhost2-abi.json`.

```sh
python -B VERIFY.py
python -B tools/mcct.py sh2-seed --out ../seed
```

The command only constructs a seed. The operator document explains actual authorized local native bootstrap and replay without Python or conventional compiler tools in the native path. SH3 has now delivered builder diversity/optimization evidence; external qualification remains held. Keep recovered evidence/history private.

## Inherited: compiler-capable HLIR arena profile (SH1 of three)

A separate `mcct.hlir.selfhost.arena.v1` profile supports typed u8/u32/u64/bool, bounded mutable record arenas, variable-length stream buffers, real acyclic function calls, conditionals, checked indexed loads/stores, explicit loops and global fuel. Its Python stage-zero compiler emits actual standalone x86-64 ELF directly; no external tools in emission, no Python/libc runtime in the emitted executables. Native HLIR components perform lexical/structural source scanning (including their own source), syntax-tree serialization, symbol interning and two-pass label resolution. At SH1 the general typed frontend and source-to-executable lowering remained Python; SH2 adds the native compiler described above. See `docs/SELFHOSTING.md` and `spec/selfhost-abi.json`. Actual UCM/Tessera obligation projection is available, new-profile UCL lowering and canonical MCIR/CEIR admission are held.

```sh
python -B tools/mcct.py sh1-parse --source fixtures/selfhost/syntax_scan.hlir
python -B tools/mcct.py sh1-emit --source fixtures/selfhost/syntax_scan.hlir --out ../scanner
```

## New: bounded native compiler bootstrap (Turn 4 of four)

Two standalone Linux x86-64 tools are emitted directly from HLIR computational kernels with explicit native runtime envelopes: a closed 26-operation RV64 instruction encoder and a compiler for a finite two-input u32 chain language. The encoder consumes resolved instruction records generated by the Python bootstrap; actual x86 native execution re-emits its own RV64 instruction region, which then reproduces the same bytes in the local RV64 model. The chain compiler selects instructions for up to four binary operations, emitting seven instruction words per program. Both run without Python, libc or conventional compiler tools after generation. Neither is a native general HLIR parser, full compiler self-host, canonical CEIR nor a live UGK grant. See `docs/BOOTSTRAP.md` and `docs/INDEPENDENT-REVIEW.md`.

```sh
python -B tools/mcct.py bootstrap-emit --kind encoder --out ../encoder
python -B tools/mcct.py bootstrap-plan --source fixtures/bootstrap/rv64_encoder.hlir --out ../seed
python -B tools/mcct.py bootstrap-emit --kind chain --out ../chain
python -B tools/mcct.py bootstrap-pack --kind chain --records fixtures/bootstrap/chain-example.json --out ../requests
```

The four-turn planned program has delivered bounded research implementations; independent review, full native compiler bootstrap and production/publication gates remain open. The source archive is a review candidate, not a release. Do not publish private history.

## Inherited: portable direct realization and a native application (Turn 3 of four)

Structured HLIR emits x86-64 SysV and AArch64 AAPCS64 ELF objects without invoking external compilation tools, reusing the inherited RV64-shaped local execution plan. Actual x86-64 code executes on Linux in a separate local worker. AArch64 is decoded and executed only in a local byte model; external LLVM encoding and linker witnesses do not prove target execution. The direct Linux x86-64 ELF uppercase application operates on stdin/stdout with a 4096-byte input ceiling, has no dynamic runtime dependency, and runs without Python or libc after emission. The compiler itself still uses Python. The actual historical CGSOS K34 uppercase component is the migration subject, with exact source, prior artifact and postcondition bound in private evidence. This is a non-activating migration candidate; file API replacement and external authorization remain held. See `docs/PORTABLE-APPLICATIONS.md`.

```sh
python -B tools/mcct.py hlir2-compile-portable --source fixtures/hlir2/line_count.hlir --target x86_64_sysv --out ../native
python -B tools/mcct.py hlir2-compile-portable --source fixtures/hlir2/line_count.hlir --target aarch64_aapcs64 --out ../arm
python -B tools/mcct.py hlir2-emit-upper-app --out ../upper-app
```

## Inherited direct structured realization (Turn 2 of four)

Structured HLIR now emits RV32I, RV64I, RV32IM and RV64IM+Zbb relocatable objects, and fixed-input Linux-user executable ELF fixtures, directly from typed computational semantics without GCC, LLVM, assembler or linker. Functions are statically inlined; bounded aligned stack word slots implement value ownership. Refusals publish no output. Actual UGK r178 public-fixture execution mediates immutable read/result publication test checkpoints; real stream grants remain held. The native Jnana readiness evaluator blocks admission. Only local byte-model execution is established for RISC-V. See `docs/NATIVE-STRUCTURED.md`.

```sh
python -B tools/mcct.py hlir2-compile-direct --source fixtures/hlir2/line_count.hlir --target rv32i_ilp32 --values fixtures/hlir2/line-count-values.json --out ../direct
python -B tools/mcct.py hlir2-emit-executable --source fixtures/hlir2/line_count.hlir --target rv64im_zbb_lp64 --values fixtures/hlir2/line-count-values.json --out ../fixture
```

## Structured HLIR (inherited Turn 1 of four)

The consolidated parent compiler remains intact. The new `mcct.hlir.structured.pure.v1` profile provides typed scalars/vectors, functions, lexical binding, conditional and bounded iteration, explicit function contracts, value-based memory and deterministic refusal propagation. It compiles through pinned UCL-SH and direct LLVM IR (native x86-64, Wasm, cross-target object observation). Its direct native backend is now implemented in Turn 2; canonical MCIR/CEIR admission remains held. This is a bounded foundation, not arbitrary application compilation or self-hosting.

```sh
python -B tools/mcct.py hlir2-run --source fixtures/hlir2/line_count.hlir --values fixtures/hlir2/line-count-values.json
python -B tools/mcct.py hlir2-emit-llvm --source fixtures/hlir2/line_count.hlir --out ../new-llvm
```

See `docs/STRUCTURED-HLIR.md`, `docs/MATURITY-PROGRAM.md`, and `spec/structured-abi.json`. The separate evidence/history archive retains the exact predecessor core and complete predecessor history. Prior sections describe the inherited pure-u32 profile; their gates remain held.

## Quick start (Python 3.10+)

Run from the extracted source root using `python -B` (avoids bytecode in the immutable inventory).

```sh
python -B VERIFY.py
python -B -m unittest discover -s tests -v
python -B -m mosaic_mcct discover
python -B tools/mcct.py parse --source fixtures/workloads/djb2.hlir
python -B tools/mcct.py compile --source fixtures/workloads/djb2.hlir \
    --target rv32i_ilp32 --variant COMPACT --out ../example-output
```

`entry.o` is an ELF ET_REL native object; `entry.text.bin` is the direct instruction region; receipt binds their identities. The default backend variant is BASELINE. Direct lowering needs only Python stdlib; no compiler, assembler, linker, UCM archive or historical packet is needed for the emission route. Input semantics remain pure u32, at most two inputs and 24 nodes; u64 return envelope stores value or the first undefined-operation reason. See `spec/abi.json`.

## Optional governed discovery and realization

Extract the separate evidence/history archive. `PRIVATE` below is its `history/MCCT-BATCH-A-R001-PRIVATE-INPUTS.zip`. Do not publish this private dependency archive. The loader checks that archive's exact hash and each selected dependency's manifest before importing modules; this establishes bytes, not authority. UCM r036, CGRE 0.3.0a1 and Jnana Stage D M6 are retained as external source dependencies, not vendored into the core. `Z3` denotes a local libz3 shared library. CMake and a C17 toolchain are required for CGRE native engine build.

```sh
python -B tools/mcct.py optimize --source fixtures/workloads/djb2.hlir \
  --target rv32i_ilp32 --policy WORK --training fixtures/workloads/training.json \
  --private "$PRIVATE" --z3 "$Z3" --work ../work-opt --out ../result-opt
python -B tools/mcct.py optimize-gcc --source fixtures/hlir/carry_add_original.hlir \
  --training fixtures/workloads/training.json --private "$PRIVATE" --z3 "$Z3" \
  --work ../work-gcc --out ../result-gcc --profile O2
```

`optimize` applies a bounded CGRE proposal catalogue plus signed-digit multiplication proposals; it requires actual reference/native CGRE agreement, encoded UNSAT and bounded byte execution before UCM RSC chooses an exact object. `optimize-gcc` uses the same proof gate with a local strict static-size objective (not the RISC-V-specific native RSC contract); it compiles via GCC's experimental `-fgimple` pathway. No patched GCC executable is delivered. Conventional C programs cannot be silently routed through these optimizers. `compile-conventional` supports installed GCC GIMPLE, Clang LLVM and Clang/wasm-ld routes. `emit` supports direct LLVM, GIMPLE, actual MLIR transformations (JAX/JAXLIB optional, local restricted translation), and pinned UCL source projection. `prove` and `lift` retain conditional solver claims. See `docs/OPERATOR.md`.

## Current campaign

```sh
python -B tools/replay.py --private "$PRIVATE" --z3 "$Z3" --work ../k-work --out ../k-evidence
python -B tools/verify_evidence.py ../k-evidence --z3 "$Z3"
python -B tools/parity.py --parent-evidence "$HISTORY/MCCT-BATCH-J-R001-CLEAN-REPLAY.zip" --out ../parity.json
```

Linux x86-64 observation host, GCC, Clang, Node, readelf, llvm-objdump, ld.lld, wasm-ld, CMake, Python and the native dependencies. QEMU is optional and only used if present. Work and output directories must be new and outside source. Fixture stream inputs and outputs are precomputed with the dual arithmetic oracle; native functions and the local interpreter execute each exact scalar input. Host stream orchestration is not a memory/effectful HLIR backend. Timing is host specific, not physical RISC-V cycles or energy. See evidence summary for actual dispositions.

## Release and licensing

Original authorial licensing for the MCCT workbench has not been ratified. The GCC plugin candidate's original COPYING is retained under `proposals/F/`; applicable GCC GPL obligations and other component licensing must be respected. No public release, dependency redistribution, native GCC patch/build, general effect support, independent ISA simulator conformance or independent CCP admission is claimed. Do not publish the private history archive. Batch L is independent qualification, licensing/public-source review and GitHub release preparation; see `docs/RELEASE-GATES.md`.

## Packaging R002 — full computational knowledge companions

This distribution additionally bundles the exact Computational Ultra Optimization Atlas E R001 (active v4 Legend, 803 typed records) and ACLab 0.5.0a1 source archives under `companions/archives/`. See `docs/RESEARCH-COMPANIONS.md` and `spec/research-companions-lock.json`. Run `python -B tools/research-companions.py verify` for companion integrity and `python -B tools/research-companions.py extract --out ../mcct-research-companions` to unpack them outside the sealed core. This is a packaging change, not a new native learning integration or release qualification. The original compiler, execution contracts and evidence remain unchanged; public redistribution remains held.

## Maturity Turn 1 — semantics and standing witnessing

This successor to the independently reproduced 0.11.0a1 R002 Git baseline proposes executable semantics for the scalar, structured and SH1/SH2 arena profiles. It adds a separately implemented parser/checker/interpreter, an explicit witness service, and SH3 evidence identity v2. No language expansion or changed native compiler source is implied. Start with `docs/HLIR-SEMANTICS.md`, `docs/WITNESS-SERVICE.md`, and `python -B tools/hlir-witness.py discover`. Work on clean Git exports for `VERIFY.py`. Atlas E and ACLab remain separately pinned research dependencies. Their historical bundled archive is not a publication license.

## Maturity Turn 2: recorded receipt shadow and computational learning

See `docs/MATURITY2-RECEIPT-SHADOW.md`, `spec/maturity2-abi.json` and `python -B tools/receipt-shadow.py discover`. Native fused commitment, SHA block-stream and journal-linkage receivers are scoped to the supplied recorded S4b workload and shared typed-tree domains. Exact external Atlas/ACLab/r049 inputs remain separately held. No live effects, signing or self-admission.

### Maturity Turn 3 R001 starter

See [general HLIR starter](docs/MATURITY3-GENERAL-HLIR.md) and `python -B tools/hlir-general.py discover`. This separate local profile introduces typed request-local region allocation, opaque references, recursion, explicit module imports/exports, checked object linking and transitional separate GCC/Clang compilation. It is not full Turn 3, canonical admission or direct self-hosted native lowering.

### Maturity Turn 3 R002
See [structured regions and raw receipt JSON](docs/MATURITY3-R002.md), `python -B tools/hlir-general-v2.py discover`. The separate v2 profile adds typed structural records, bounded while, staged byte output and independently implemented source parsing/checking/linking/execution, plus a four-module raw ASCII I64 JSON canonicalization and event-body projection receiver. Direct general native lowering and full receipt migration remain held.

### Maturity Turn 3 R003 and R004

See [direct general-region compilation](docs/MATURITY3-R003.md) and [whole-journal native computation](docs/MATURITY3-R004.md). `python -B tools/hlir-general-direct.py discover` exposes the direct ELF lane; `python -B tools/hlir-whole-journal.py discover` exposes the R004 bounded receiver and qualification contract. R004 adds an explicitly selected larger resource envelope, while retaining prior default limits, and verifies an entire recorded canonical LF journal in one native application. This is offline computational closure only; general compiler self-hosting, incremental streaming, actual UGK effects, independent review and activation remain held. Keep private inputs and evidence outside the source tree.

## Maturity Turn 4 R005 — bounded trust-root qualification

See `docs/MATURITY4-R005.md`, `spec/maturity4r5-abi.json` and `python -B tools/hlir-trust-root.py discover`. A separately implemented source-to-C seed with separate runtime, exact native fixed-point reconstruction, application correspondence and runtime-template provenance/structural observations strengthen the B7 builder evidence. Independent trusted-parent assessment and local acceptance remain held. No new language semantics, native runtime template, foreign-object admission, live effects or automatic Turn 5 admission.
