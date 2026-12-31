# SH2 / MCCT 0.7.0a1 — scoped native self-hosting compiler

Standing INFORMATION_ONLY; authority_effect NONE; g0 CLOSED. Builder research candidate. This turn exceeds its planned source-to-executable gate by establishing a scoped native bootstrap fixed point. It does not establish self-hosting of the entire MCCT research system, UCM, UGK, CGRE, Z3, MosaiCOS, arbitrary software, or any canonical MCIR/CEIR admission. Independent qualification remains the SH3 delivery boundary.

## Authoritative local source and bootstrap

`fixtures/selfhost2/native_compiler.hlir` is actual HLIR source of the native compiler. It implements lexical and syntactic analysis, exact-name resolution, type checking, typed-record layouts, stack-slot allocation, explicit iterative expression and block traversal, instruction selection and encoding, relative call/branch fixup, and ELF construction. It contains reusable machine instruction encoding rules and a bounded stream runtime envelope; it does not contain a precompiled copy of its own output. The optional `compiler.authoring` shorthand and `tools/sh2-authoring.py` merely render the HLIR text, and are not used in the native bootstrap or execution path. The shorthand is not Python execution semantics: its logical operations are eager, comparisons follow generated HLIR evaluation order, and its loops use the explicit shared ceiling. The `.hlir` file, not the shorthand, is the compilation input.

The original Python backend generates stage 1 from that source. Stage 1 compiles the same actual source text to a different native executable (stage 2), stage 2 compiles it to stage 3, and stage 3 to stage 4. Stages 2–4 reproduce complete ELF bytes exactly. Each native stage executes on Linux x86-64, with the executable search PATH set to a nonexistent directory. No assembler, linker, Python, libc or external compiler is invoked in the native path. The Python bootstrap is retained for seed regeneration, comparison, and recovery; the inherited research workbench and optional tools still use Python and external dependencies. A fixed point can preserve errors and does not itself prove compiler correctness or solve trusting trust.

## Supported source and resource bounds

The native compiler accepts a single module in the original SH1 mutable-arena grammar, plus an explicit `(profile sh2)` immediately after the module name to opt into expanded capacities. No old-profile capacity is silently changed. The new seed compiler itself uses the extended profile. Both use `u8`, `u32`, `u64`, `bool`; typed named arena records; local assignments; eager typed arithmetic/logic; explicit numeric casts; guarded memory; `if`, bounded `while`, early/final `return`, `require`, earlier-only function calls (up to six parameters); a no-argument u64 entry; bounded fd0/fd1 stream effects. No recursion, pointer arithmetic, arbitrary memory addresses, dynamic allocation, arbitrary host syscalls or modules linked across files. Code is directly emitted for Linux x86-64 ET_EXEC with fixed virtual load address, RX load segment and non-executable stack. It uses a private acyclic call convention and conservative local stack slots rather than a general register allocator. Resolved relative branch/call positions within one unit are not a general object relocation/linking implementation.

Native source input ceiling 65,536 bytes (including any request wrapper), fewer than 24,000 syntax nodes, at most 40,000 tokens, depth 80, 20,000 computational expression/statement nodes, output buffer 262,144 bytes. 127 region entries and 2,047 field entries are native table ceilings. Source names are case-sensitive ASCII identifiers up to 48 bytes; numeric atoms are canonical unsigned decimal (including overflow checks). Native parser/semantic-table ceilings can refuse a source the larger Python parser could accept. SH1 old-profile 65,536 cells per region, 131,072 total cells, 48 functions, 5M fuel, 256 KiB conservative call stack remain. Extended SH2 262,144 cells per region, 600,000 total cells, 96 functions, 150M fuel, 1 MiB conservative call stack; target entry-frame ceiling 5,100,000 bytes. At most 64 locals, 16 fields per arena, and six parameters. Native generated runtime requires sufficient Linux process stack (test host 8 MiB). The source compiler has finite scratch and emission buffers; exhaustion produces a nonzero refusal, not a guarantee of compiling every source accepted by stage zero. Bounds and fuel are declared research selections, not general constitutional authority.

Numeric computations preserve modular width, `udiv`/`urem` zero refusal, range-checked shifts, and explicit Boolean typing. Guard evaluation order is preserved. Input region is read-only and bounded by actual stream length; other regions by declared capacity. A computational failure produces no stdout; a later OS I/O failure can produce a partial prefix. Native compiler malformed/unsupported source generally returns status 10; an input ceiling refusal returns 2; memory/fuel/loop budget failures can have other inherited statuses. Neither emitted machine instructions nor a receipt grant effect or execution authority. Production UGK mediation, strong native isolation and live grants remain HELD.

## Native typed projection

A compiler request `(inspect <module>)` asks the same native tool to type-check and lower the module but publish its normalized typed syntax/binding projection rather than ELF. This request envelope is not a new HLIR module form. The projection begins with `MCCSH2T1`, u32le node count, then preorder records `<BHHBBHB` followed by atom bytes: kind (1 list/2 atom), relative one-based first-child and next-sibling IDs (0 absent), inferred scalar type (0 syntax-only/1 u8/2 u32/3 u64/4 bool), binding kind (0 none/1 local slot/2 region/3 field/4 function), resolved index (0 none), atom byte count. Local variable slots are function-relative; regions, fields and functions follow declaration order. Annotation is present on expression roots and assignment/put statement roots. The Python reference separately constructs this projection from the parsed, typed IR. Whitespace/comments are omitted. It is a local deterministic syntax and binding witness, not a complete typed execution IR or an authoritative MCIR_ID. The direct native compiler lowers from this internal source/tree/symbol state without publishing canonical CEIR.

## Operator procedure (Linux x86-64)

Verify core inventory first. Use fresh working directory outside the immutable source tree. Initial emission:

```sh
python -B VERIFY.py
python -B tools/mcct.py sh2-seed --out ../seed
```

The seed command only creates bytes. After separate operator authorization for these locally emitted, reviewed fixtures, build native generations:

```sh
chmod u+x ../seed/compiler.elf
../seed/compiler.elf < fixtures/selfhost2/native_compiler.hlir > ../stage2.elf
chmod u+x ../stage2.elf
../stage2.elf < fixtures/selfhost2/native_compiler.hlir > ../stage3.elf
chmod u+x ../stage3.elf
../stage3.elf < fixtures/selfhost2/native_compiler.hlir > ../stage4.elf
cmp ../stage2.elf ../stage3.elf && cmp ../stage3.elf ../stage4.elf
```

The native compiler executable's ABI is stdin HLIR source, stdout complete ELF, exit status. No Python is necessary in this native compilation path. Do not run arbitrary archived binaries. On reviewed local fixture source, compile and exercise a new application:

```sh
../stage3.elf < fixtures/selfhost/byte_mix.hlir > ../mix.elf
chmod u+x ../mix.elf
printf abc | ../mix.elf
```

For typed projection, wrap the source in `(inspect ... )` and feed it to the same compiler; `sh2-reference-trace --source ... --out ...` emits the separately implemented Python reference projection. Native output is deliberately binary and agent-operable. Use explicit exit-status handling and temporary output files; an I/O error can publish a partial file. The recipe is not production deployment authorization.

## Qualification and lineage

`tools/replay-sh2.py --private "$PRIVATE" --work ../sh2-work --out ../sh2-evidence` runs the complete ordinary campaign against locally generated artifacts. `$PRIVATE` is the exact original Batch A private input archive, not the history ZIP as a whole. Pinned UCM and Jnana source checks, actual AMCAS/RSC/Tessera projection, and actual MCRM adapter comparisons are included. No adversarial campaign. `tools/verify-sh2-evidence.py ../sh2-evidence` checks exact artifact and case records without executing archived binaries. The initial and final replay summaries, typed records, source, raw inputs/outputs and refusals are retained in the separate history archive. `tools/sh2-parent-parity.py` checks all five prior arena executables against 0.6.0a1 evidence; the older scalar, structured and bootstrap parity tools remain available.

SH3 should independently review the full compiler, run diverse bootstrap qualification, pursue compiler self-improvement under evidence, finalize publication/license boundaries and prepare non-activating MosaiCOS integration. Do not collapse the scoped native fixed point into whole-MCCT or system-level self-hosting, a proof, independent admission, arbitrary application support, canonical MCIR/CEIR, external RISC-V/ARM execution, or a live capability grant.
