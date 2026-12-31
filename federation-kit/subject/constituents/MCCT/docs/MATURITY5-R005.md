# Maturity Turn 5 R005 — Native portable image finalization

Standing INFORMATION_ONLY; authority effect NONE; g0 CLOSED; no live effect grants; Turn 4 independent acceptance HELD. R005 is an intermediate step toward target-native compiler reconstruction, not Turn 5 closure.

## Responsibility separation

The inherited R004 frontend, typed representation, source-to-instruction selection and target runtime lowering remain in Python. `mcct_portable5.emit.lower_plan` exposes the existing pre-relocation word stream and fixup locations without performing relocation or ELF construction. The existing `build` still invokes the unchanged historical finalization algorithm; its output is compared against R005. `mcct_portable6.plan.lower` transports the source-derived words and resolved source/target word coordinates. It does not create a new canonical IR or admit foreign code.

`fixtures/maturity5r5/pelf.hlir` is the new HLIR-authored finalizer. It validates the bounded plan envelope, validates relocation templates and nonoverlapping sorted fixup spans, applies target-specific relocation arithmetic and constructs the complete little-endian static ELF64 executable with the historical R004 layout. It returns staged bytes or explicit refusal; no partial output on semantic refusal. The existing x86-64 compiler can compile it through its own object/link/backend chain. It can itself be realized as an AArch64 or RV64IM executable by the established portable backends. The target selector describes the OUTPUT machine, independently of the host machine running the finalizer. This permits native image finalization and cross-finalization, including reconstruction of the finalizer's own image from a supplied hosted plan. It does not establish target-native source-to-executable compilation or target-native self-hosting.

## Plan wire format

All numbers are unsigned little endian. 24-byte header: ASCII `MCCTPF01` (8 bytes); ELF machine (u32, 183 or 243); instruction word count (u32); relocation count (u32); zero-fill RW segment bytes (u32). Immediately followed by 32-bit machine words and then relocation records `(source_word_index:u32, target_word_index:u32)`; exact length required. Input at most 524288 bytes, nonzero word count at most 131072, nonzero RW data bytes below 67108864. Relocations sorted by source coordinate, disjoint and in bounds. ARM requires B/BL immediate-zero templates, signed relative word displacement fits 26 bits by construction. RV requires AUIPC x31 followed by JALR x0 or x1 through x31, both immediate-zero. Relocation uses relative byte delta, rounded high 20 bits, low 12 bits. The packet size bound ensures range sufficiency. The native implementation uses modular u64 arithmetic and masks; the separate Python reference uses signed differences and divmod. ELF layout matches R004: 64 KiB entry offset, RX base 0x400000, zero-filled RW at 0x4000000, non-executable stack declaration. Buffering and resource limits are explicit; no OS effect provider beyond the established bounded input/output runtime.

This format does NOT establish that arbitrary instruction words are safe or source-correspondent, that all needed fixups were supplied, or that arbitrary external data is authorized for execution. Only source-bound plans from the inherited checked emitter are intended to enter the qualified path. Ordinary wire refusal controls are never executed as generated programs. No new adversarial campaign. No security sandbox. No native loader behavior is implied by modeled execution.

## Reproduction

Clean Git export, Linux x86-64, Python 3.10+, GCC, Clang with integrated AArch64/RV assemblers. Outputs must be outside the source tree. Predecessor evidence is optional for new occurrence qualification; supply the exact sealed R004 archive if reproducing a comparison which included it.

```sh
python -B VERIFY.py
python -B -m unittest discover -s tests -v
python -B tools/hlir-portable-finalize.py discover
python -B tools/hlir-portable-finalize.py build-finalizer --host x86_64 --out ../finalizer
python -B tools/hlir-portable-finalize.py build-finalizer --host aarch64 --out ../arm-finalizer
python -B tools/hlir-portable-finalize.py plan --target riscv64 --source PATH.hlir --config CONFIG.json --out ../plan
# Only for a freshly produced, reviewed fixture plan:
../finalizer/entry.elf < ../plan/plan.bin > ../generated.elf
python -B tools/hlir-portable-finalize.py qualify --out ../r005-evidence --predecessor /path/to/MCCT-MATURITY-T5-R004-EVIDENCE.zip --authorize-fixture-execution
python -B tools/hlir-portable-finalize.py verify --evidence ../r005-evidence --predecessor /path/to/MCCT-MATURITY-T5-R004-EVIDENCE.zip
```

The fixed roster includes all 62 inherited R004 application/stage images, both specimen outputs, both finalizer images and 17 wire boundary controls. Fresh compiler reconstruction, direct x86-64, GCC and Clang finalizer execution are separate native lanes. Independent source and checked-IR interpreter evaluations and a signed Python reference compare complete output bytes. A fixed modeled subset runs both portable finalizer realizations on both output targets, including self-image reconstruction and framing/relocation refusal controls. The actual target execution count is zero. Source and IR execution witnesses share the same finalizer source and semantic assumptions; GCC/Clang direct realizations share the checked frontend; the separate reference and R004 finalizer add implementation diversity. Passive verification regenerates native stage and finalizer artifacts, re-evaluates the interpreter and modeled observations, checks assembler readback and compares the recorded native outcomes; it does not replay native occurrence execution or execute archived binaries.

## Retained obligations

Full instruction selection, function lowering, runtime instruction generation and source-to-plan lowering must migrate into HLIR or an explicitly qualified shared substrate. R005 removes the finalization dependency only. Native target loader/physical execution and independent trust-root disposition remain held. The R004 larger compiler model resource holds are not discharged. Full Windows runtime, broader legacy migration and Turn 6 integration remain separate. Do not count modeled finalizer reconstruction as self-hosting of the complete compiler.
