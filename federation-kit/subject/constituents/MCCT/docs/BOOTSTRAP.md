# Turn 4 — Native compiler slices and a bounded bootstrap fixed point

Standing INFORMATION_ONLY; authority effect NONE; g0 CLOSED. MCCT 0.5.0a1 is a research candidate for independent review. No full self-hosting, canonical MCIR/CEIR admission, deployment or release authority is claimed.

## Native instruction encoder

`fixtures/bootstrap/rv64_encoder.hlir` describes a pure word-buffer computation. Its closed registry of 26 operation IDs selects opcode/funct fields for R/I/shift/S/B/U/J formats. Each record is exactly five little-endian u32 words: operation ID, rd, rs1, rs2, immediate field. Signed immediates are represented as bounded two's complement fields. Unused fields must be zero, registers below 32, immediate field widths checked, and branch/jump displacements four-byte aligned. The encoder permits general encodings in its finite instruction subset; not every legal encoding is a safe executable function. It has no raw machine-word pass-through, syscall instruction, relocation, label resolution, arbitrary assembler syntax, register allocation or executable admission. The registry is a declared local RV64IM subset (the inherited target permits Zbb but none is used). `spec/bootstrap-opcodes.json` is its machine-readable lookup registry; source and registry correspondence is checked with a separate bit-string reference and external assembly, not a formal ISA proof.

The host Python bootstrap lowers this HLIR to both native x86-64 and RV64. A hand-encoded x86 Linux stream envelope produces an actual ET_EXEC containing the HLIR-generated encoder. Input and output are disjoint, output staged until every record has been validated, maximum 2,048 records (40,960 input bytes). Exit 0 success, 2 input limit, 3 I/O error, 4 invalid semantic record, 5 truncated record. Invalid/truncated/oversized input produces no output. A later write failure may leave partial output. No dynamic dependencies, external compiler, Python runtime or C runtime in the generated application's execution. The application uses fd0 read, fd1 write, exit; it is not live UGK mediation. It emits raw words; it does not authorize execution or install an artifact.

Bootstrap stages:

- Stage 0: Python bootstrap produces RV64 encoder code AND resolved instruction-plan records from HLIR; a separate byte decoder must give the same records.
- Stage 1: actual x86 native encoder consumes these resolved records and emits the RV64 encoder's instruction region, not a copy of its preexisting bytes. Exact comparison with stage 0 is required.
- Stage 2: the bytes emitted by stage 1 are decoded and executed in the local RV64 machine model using the same input records. Require byte-identical reproduced region. This is a fixed point for resolved instruction encoding only, not an independent RISC-V hardware execution or a full HLIR self-compile. The stage 0 parser, typed lowering, register assignment, labels, ELF envelope and initial native tool generation remain Python.
- Cross-module extension: native encoder and regenerated modeled encoder re-emit all ten structured HLIR modules, ASCII upper, and the chain compiler. External disassembly, exact assembly and relocatable linking check the resulting regions. These are encoding witnesses, not target execution proof.

## Native semantic chain compiler

`fixtures/bootstrap/chain_compiler.hlir` compiles a closed semantic record language, not arbitrary text or HLIR. Input words: `[count, op0, op1, op2, op3]`, count 0..4; used slots 1..6, unused slots 0. Start accumulator x, apply each operation with the original second input y modulo 2^32. 1 add, 2 subtract, 3 AND, 4 OR, 5 XOR, 6 multiply. The HLIR uses a finite instruction selection table, four slots (unused slots emit identity addi), then RV64 u32 result normalization and return. Output is seven 32-bit little-endian words (28 bytes), a leaf function using the inherited pure-u32 ABI. This uses a fixed register assignment and preencoded instruction templates, not a general native register allocator or instruction optimizer. No division, arbitrary expressions, branches, effects, memory or external calls in this semantic language. Both the actual native x86 tool and its regenerated RV64 modeled realization compile all 1,555 valid records. The emitted functions are exercised in the older pure-u32 byte interpreter with separate modular arithmetic expectations. Exhausting program shapes does not exhaust u32 input assignments.

## Operator usage

Python 3.10+ bootstrap from the core. The following emits reviewed bytes, not execution authority. Outputs must be new directories outside source. The native app only runs on Linux x86-64. Use reviewed locally generated code and a scratch environment. Do not execute arbitrary archived binaries.

```sh
python -B VERIFY.py
python -B tools/mcct.py bootstrap-emit --kind encoder --out ../encoder
python -B tools/mcct.py bootstrap-plan --source fixtures/bootstrap/rv64_encoder.hlir --out ../seed
python -B tools/mcct.py bootstrap-emit --kind chain --out ../chain
python -B tools/mcct.py bootstrap-pack --kind chain --records fixtures/bootstrap/chain-example.json --out ../requests
```

After separate authorization for local scratch execution, `chmod u+x ../encoder/compiler.elf ../chain/compiler.elf`; `../encoder/compiler.elf < ../seed/records.bin > ../regenerated.text.bin`; `../chain/compiler.elf < ../requests/records.bin > ../chains.text.bin`. The latter contains three consecutive 28-byte function regions. `bootstrap-plan` is still the Python path: it emits resolved records plus expected code hash, not a native high-level frontend. Core tools do not chmod or execute their emitted binaries automatically.

## Replay

`PRIVATE` is the exact Batch A private input archive in the nested history; `HISTORY04` is the exact 0.4.0a1 evidence and history archive. Use `python -B tools/replay-bootstrap.py --private "$PRIVATE" --parent-history "$HISTORY04" --work ../turn4-work --out ../turn4-evidence` in an authorized Linux x86-64 scratch environment. It executes only freshly generated native tools, requires local LLVM/Clang and readelf/LLD for external witnesses, and binds pinned UCM/Jnana sources for actual UCL/AMCAS/Tessera/MCRM. `python -B tools/verify-bootstrap-evidence.py ../turn4-evidence` is a passive byte/record checker, not independent human qualification or a fresh native execution. The core inherits all prior A–K and maturity features. Historical artifacts are private and preserved exactly. No adversarial campaign.
