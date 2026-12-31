# Maturity Turn 5 R004 — General-region direct portable realization

Standing INFORMATION_ONLY; authority effect NONE; g0 CLOSED; live effect grants 0. Independent Turn 4 trust-root disposition remains HELD. No adversarial campaign. This revision advances Turn 5; it does not claim completion of the six-turn roadmap.

## Source and realization

The original general-region HLIR v2 checked source and resource contract are unchanged. `mcct_portable5/emit.py` implements direct Linux AArch64 and RV64IM lowering, separate static frames, actual function calls (not the R003 scalar inliner), cross-module symbols, internal relocations, typed records, references, allocation, loop and recursion accounting, arithmetic, explicit refusal and staged byte output. It consumes the inherited source-validated linked image, not arbitrary wire objects. This is a Python-hosted implementation, not a new admitted canonical IR. It preserves the R003 scalar targets and the x86-64 native compiler fixed points.

Each function receives a private argument-block pointer in x0/a0, not the general external platform function ABI; evaluated arguments are stored contiguously in the caller's frame. Calls preserve the return link, use aligned per-function frames, and charge active call depth. Function, loop, fuel and allocation accounting retains the earlier computational judgments. Branches use direct internal resolution (AArch64 long B/BL; RV64 AUIPC/JALR). No external assembler or linker is required to emit the entire ELF. The accompanying assembly listing is a witness projection from the same lowering plan, not an independent semantic compiler.

The ELF is little-endian static ET_EXEC, machine 183 or 243, with a fixed-address executable segment at 0x400000, entry offset 65536, and a zero-filled read/write region at 0x4000000. The 64 KiB load alignment and non-executable stack declaration are structural design choices; the Linux loader and actual page mapping assumptions are unqualified on the target. The runtime uses Linux read/write/exit (63/64/93), a pre-sized zero-filled data region with its own stack, typed allocation metadata, and staged output. No C runtime, dynamic loader, external assembler or external linker is necessary for emission. Input is buffered up to the declared limit; true streaming, interruption handling and OS effect governance remain outside this closure. Semantic refusal occurs before the first output write; environmental write failure may follow partial publication. This is not a security sandbox.

## Qualification and distinctions

The independent source oracle and checked-IR evaluator are checked against the fixed 71-case synthetic roster; fresh historical x86-64 direct executables are separate execution witnesses. 31 program groups are directly emitted for each target, including the three native compiler stages. Each emitted instruction sequence is compared with a fresh Clang cross-assembler `.text` readback (no text relocations), and the local byte model executes the actual emitted bytes using an explicitly bounded process model. The model shares inherited scalar instruction decoders, adds actual calls, byte memory and three modeled system calls, checks mapped range, alignment and call/return correspondence, and models fragmented I/O. It is not a full ISA simulator, Linux loader, memory-isolation proof or external emulator.

The ordinary model roster deliberately omits large cases requiring a wider execution envelope. The model step limit is 3,000,000, I/O chunks 17 bytes. `MODEL_HELD / STEP_LIMIT` is distinct from HLIR `RESOURCE_HELD`, source refusal and computational disagreement. A larger 378-byte object-builder specimen is retained at the same ceiling on both targets. No private journal input is included.

For each modeled target, the complete object/link/backend pipeline is exercised on a small HLIR source returning 42. Objects, frame, linked bytes, backend request and resulting x86-64 ELF must correspond to the existing reference. The generated x86 executable is freshly run on the actual x86 host. **This is modeled execution of a portable cross-compiler, not ARM or RISC-V self-hosting.** All three stage sources can be emitted for both targets; neither target has reconstructed a compiler for its own ISA. The backend written in HLIR still emits x86-64. Independent target-native lowering and self-hosting remain outstanding. No QEMU or physical target execution is asserted.

## Reproduction

Use a clean Git export; keep outputs outside it. Python 3.10+ and Clang with AArch64/RISC-V integrated assemblers for the builder qualification; x86-64 Linux for actual host witness execution. No private inputs. The explicit fixture authorization only applies to fresh scratch artifacts.

```sh
python -B VERIFY.py
python -B -m unittest discover -s tests -v
python -B tools/hlir-portable-general.py discover
python -B tools/hlir-portable-general.py build-stage --target aarch64 --stage object --out ../arm-object
python -B tools/hlir-portable-general.py build-stage --target riscv64 --stage backend --out ../rv-backend
python -B tools/hlir-portable-general.py qualify --out ../portable-evidence --authorize-fixture-execution
python -B tools/hlir-portable-general.py verify --evidence ../portable-evidence
```

`build` takes repeatable `--source` paths and `--config` JSON with the inherited linked configuration. `build-stage` takes `object`, `link` or `backend`. Both emit only. Qualification may take substantial CPU work because it models byte instructions one at a time. Passive verification regenerates direct artifacts, replays source/IR and model outcomes, checks stored assembler bytes, compares reconstructed x86 ELF bytes and checks the evidence inventory. It never runs archived executables; stored native witness outcomes remain occurrence records, not new native execution evidence.

## Target receiver (NOT_RUN)

```sh
python -B tools/hlir-portable-general.py target-qualify --target aarch64 --runner native --out ../arm-evidence --authorize-fixture-execution
```

Use `--target riscv64` on RV64 Linux, or `--runner qemu` with matching qemu-user. The receiver refuses a missing target/runner, freshly emits the direct Linux ELF applications, executes the full inherited synthetic application roster and attempts x86 compiler reconstruction through each target's three executable stages. It records whether native hardware or QEMU is used. Neither route is executed in this builder campaign. Successful cross-compilation does not establish target-native self-hosting, independent acceptance or live effect authority. The target loader, runtime boundary and resource envelope still require direct observation. Retain the actual Windows receiver from R002 as a separate target obligation.

## Recovery and next gate

The previous turn was interrupted after the draft campaign, before sealing source. Preserve its original evidence manifest, summary and environment separately; its recorded source-manifest pin was still R003. Do not rewrite those records or treat them as a sealed R004 occurrence. The final campaign is a fresh run from the exact Git export, with its own source manifest. The recovery register identifies the preserved draft artifacts and source bytes observed at recovery. The 13 new ordinary unit controls cover resource/semantic distinctions, private argument frames, staged output and direct ELF generation. No predecessor payload changes beyond the source inventory are required.

Next: move the alternative target emitters into HLIR or an explicitly shared portable lowering substrate, produce target-native backend outputs, and qualify native reconstruction under actual target execution. Retain independent Turn 4 acceptance, native Windows loader, broader legacy lifting, translation validation and Turn 6 integration as separate open gates. Avoid accumulating scalar experiments in lieu of target-native compiler reconstruction.
