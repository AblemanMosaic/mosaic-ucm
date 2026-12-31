> Historical SH1 design and results. SH2 successor implements the scoped native source-to-ELF compiler and fixed point; see `NATIVE-SELFHOST-COMPILER.md`.

# Self-hosting program — SH1 / 0.6.0a1

Standing INFORMATION_ONLY; authority_effect NONE; g0 CLOSED. Builder research candidate, not a native full compiler, canonical MCIR/CEIR, or release authorization. Preserve 0.5.0a1 and prior profiles intact. The Python implementation is still the stage-zero compiler.

## Three delivery turns (minimum meaningful integration boundaries)

| Turn | Work | Required evidence before claiming closure |
|---|---|---|
| SH1 (this) | Compiler-capable computational profile, memory arenas, structured operations, native x86 lowering; native lexical/structural frontend, symbol interning, label resolution | Actual native programs with no runtime/compiler dependencies except Linux; independent outputs, typed refusal semantics, pinned governance projection, exact predecessor parity |
| SH2 | Native semantic frontend, type checking, module/symbol resolution, typed canonical serialization, native IR lowering, stack/register allocation, general relocation and ELF construction; scale capacities and add module composition as required | Real high-level source bytes -> native executable using one native compiler or an explicitly composed native pipeline, with no Python or conventional compiler in that path; independent reference corpus and held-out programs. Native front-end source, not pre-resolved records |
| SH3 | Compile compiler's actual high-level source via SH2, execute second/third generations, compare entire executable bytes, fresh programs and refusals; diverse bootstrap, provenance, qualification, refactor and MosaiCOS handoff | Stage 1 emits stage 2 from high-level source; stage 2 emits stage 3; same source/configuration yields reproducible compiler artifacts. Run generations on host; compile previously unseen programs; inspect for embedded output/templates, unresolved dependencies, and effect authority. Separate independent admission; hold any incomplete gate |

The SH2/SH3 gates are research objectives, not guaranteed completions. Full self-hosting of the entire existing research ecosystem (UCM, UGK, CGRE, Z3, optional LLVM/MLIR) or MosaiCOS is a separate later objective; no narrowing of scope may be passed off as complete closure of those systems. First close an explicitly scoped native compiler profile and maintain interoperability/rollback.

## New HLIR-SH1 profile

`mcct.hlir.selfhost.arena.v1` is a local experimental extension, not a new canonical representation standard. The earlier pure scalar and structured HLIR implementations remain unchanged. Module syntax is S-expressions, ASCII, comments `;` through newline. An example:

```lisp
(module byte_mix
 (entry main) (fuel 200000) (effects bounded_stream) (input 512) (output 512)
 (fn mix (params (x u8) (i u64)) (locals (v u8)) (returns u8)
   (block (assign v (cast u8 i)) (return (bxor (add x (u8 17)) v))))
 (fn main (params) (locals (i u64)) (returns u64)
  (block (while 512 (lt i (len input)) (block
    (put output byte i (call mix (get input byte i) i))
    (assign i (add i (u64 1))))) (return i))))
```

Grammar: module header as above, then zero or more `(arena NAME CAP (record (FIELD TYPE) ...))` before functions; at least one function. `input` and `output` are reserved byte regions. Functions declared in dependency order; call earlier functions only. Entry takes no arguments and returns u64 output length. Every function has an explicit final return; early returns permitted. Parameters and locals are scalar; all locals and scratch/output cells initialized to zero, bool false. No implicit conversions. Arithmetic is modular u8/u32/u64; `eq` permits same-type scalars; `lt` unsigned only. `and/or` are eager Boolean operations, `band/bor/bxor` bitwise numeric. `not` Boolean and `bnot` numeric; casts between numeric types truncate or zero-extend. Operators and call arguments evaluate left to right; `put` bounds checks the index before evaluating the stored expression. `if` selects one statement block. `while LIMIT CONDITION BLOCK` checks condition each iteration, refuses if still true after LIMIT body iterations. Shared fuel counts one per statement plus one per while condition evaluation (including final false); not machine cycles. `require` raises assertion refusal. `get REGION FIELD INDEX` and `put` require u64 index; input is immutable and bounded by actual logical length, scratch and output by declared capacity. `len input` is dynamic; `cap REGION` is capacity. Return of entry larger than output capacity refuses.

Records are named arena layouts, not arbitrary pointers, references between unrelated objects, or heap allocations. Represent links by typed integer indices with explicit guards. The reference model uses independently allocated rows; direct x86 stores each cell in an aligned 64-bit stack slot with checked region address calculation. Calls are actual relative CALL/RET with per-function frames and private convention (r12 arena base, r13 input length, r14 shared fuel). No recursive calls, dynamic calls, general module linking, arbitrary host addresses or syscalls. Bounds: 131072 source bytes, 40000 tokens, 80 nesting levels, 20000 AST nodes, 48 functions, six parameters and 64 locals/function; 65536 cells/region, 131072 cells overall (1 MiB), up to 5M fuel, conservative call stack ≤256 KiB plus arena and entry raw buffer. The backend can refuse additional stack-budget conditions. The native executable requires sufficient process stack. These are builder-selected experimental limits; a compiler-sized module may exceed scanner limits. SH2 must address source/arena scaling and module linking, not ignore them.

The generated ELF has one RX load segment, non-executable stack declaration, no dynamic loader. The hand-encoded native envelope reads fd0 up to capacity+1, unpacks bytes, calls the HLIR entry, stages complete output and writes fd1 after success. Exit statuses in `spec/selfhost-abi.json`. No output on computational refusal; OS output error can leave a prefix. No live UGK grant, filesystem/path API, host memory protection beyond Linux process boundary, external ISA proof, or universal compiler correctness. Actual native x86-64 execution, not just a local instruction model. New mutable profile is not yet mapped to UCL VM or admitted CEIR; actual AMCAS/RSC/Tessera projection compiles obligations and tests configuration constraints only.

## Native compiler components

* `syntax_scan.hlir`: genuine lexical scanner and structural S-expression frontend; consumes source text, not precomputed instruction records. Output is a flat, lossless syntax tree for accepted atoms/list structure (discarded whitespace/comments): little-endian u32 node count, then preorder records `(kind,parent,atom_length)` followed by atom bytes. List kind 1 with length 0; atom kind 2. Parent IDs one-based, root parent zero. Source positions are retained transiently in arena, omitted from output. Maximum 16 KiB input, 4096 nodes, 80 levels, 64 KiB output; resource refusal possible. Syntax identity only, not type checking or MCIR.
* `intern_atoms.hlir`: consumes scanner output, checks record bounds and parent precedence/kind, interns exact atom strings in first-occurrence order via a typed symbol arena. Output node count, symbol ID per node (0 list), distinct atom count, all u32le. It does not independently prove entire tree grammar, type or source identity. The reference uses a dictionary, the native algorithm compares lengths and bytes.
* `resolve_labels.hlir`: two-pass label placement and relative jump fixup on typed u32le record pairs. Kind 0 label (ID <256), kind 1 literal byte (≤255), kind 2 x86 `jmp rel32` to label. Max 1024 records, output ≤5120 bytes; duplicate/missing labels refuse. It emits raw bytes, not an admitted executable or arbitrary assembly/compiler.
* `byte_mix.hlir` and `semantic_controls.hlir`: typed stream transform and ordinary outcome controls, including guard order, six-argument call order, u64 arithmetic, bounds, loop and global fuel, assertion, output length and staged refusal.

These algorithms themselves are expressed in HLIR and can be run as directly generated ELF tools. The scanner parses its own source, and the interner consumes that actual emitted tree; this is **not self-compilation**. The native tools are generated from HLIR by the Python bootstrap. No native typed frontend or complete native source-to-ELF compiler exists yet. The new grammar is an explicitly closed profile, not a complete replacement for inherited research features.

## Operator interface

```sh
python -B VERIFY.py
python -B tools/mcct.py discover
python -B tools/mcct.py sh1-parse --source fixtures/selfhost/syntax_scan.hlir
python -B tools/mcct.py sh1-run --source fixtures/selfhost/syntax_scan.hlir --input fixtures/selfhost/syntax_scan.hlir
python -B tools/mcct.py sh1-emit --source fixtures/selfhost/syntax_scan.hlir --out ../scanner
python -B tools/mcct.py sh1-emit --source fixtures/selfhost/intern_atoms.hlir --out ../interner
```

Emission alone does not authorize execution. After separate authorization for locally generated reviewed fixture bytes, Linux x86-64 can execute these with `chmod u+x ../scanner/entry.elf ../interner/entry.elf` and `../scanner/entry.elf < fixtures/selfhost/syntax_scan.hlir | ../interner/entry.elf > ../symbols.bin`. In CLI/API mode `sh1-run` uses the Python reference, not native execution. `sh1-compose --source ... --private "$PRIVATE" --work ../ucm-work` binds actual UCM and emits contract evidence. No auto-installation. Do not run archived binaries merely because archived.

Replay in an authorized scratch directory from sealed source: `python -B tools/replay-selfhost.py --private "$PRIVATE" --work ../sh1-work --out ../sh1-evidence`; requires Linux x86-64, Python stdlib, objdump for external decode, exact Batch A private archive for UCM/Jnana. `python -B tools/verify-selfhost-evidence.py ../sh1-evidence` passively regenerates and checks artifacts and corpus; no archived binary execution. `python -B tools/selfhost-parent-parity.py --parent-history "$HISTORY05" --out ../parent-parity.json` verifies inherited structured and bootstrap objects against pinned evidence. `tools/parity.py` verifies the original Batch J scalar corpus. MCRM observes a serialized transcript of raw binary stdout hashes and actual exit codes; adapter output is not the original target stdout. Independent human review remains held. No adversarial campaign.
