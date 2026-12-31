# Maturity Turn 5 R006 — Native portable machine-action encoding

Standing INFORMATION_ONLY; authority effect NONE; g0 CLOSED; no live effect grants; Turn 4 independent acceptance HELD. This is a further intermediate step, not Turn 5 closure. No adversarial campaign.

## Computational boundary

The R004 `Lower` traversal and runtime policy remain hosted. R006 introduces a symbolic machine-action recorder with the same method surface, but which never produces instruction words, assembly lines, byte offsets or relocation arithmetic. The hosted adapter still selects registers, assigns semantic stack slots, computes frame size, chooses operations and organizes functions/runtime. It emits a source-bound action tape, independent of actual instruction expansion. Action labels are action indices, not word coordinates. No arbitrary literal instruction-word action exists.

`fixtures/maturity5r6/pencode.hlir` is the native portable action encoder. It expands 16 operation families into AArch64 or RV64IM machine words, including multi-instruction constants, signed immediates, large-address and stack-slot expansion, aligned stack adjustments, binary operations, byte/word memory operations, conditional branch inversion and long transfers, the declared Linux syscall templates and returns. It records action-to-word coordinates, resolves branch/call destinations to word indices and emits the existing R005 MCCTPF01 plan. The R005 HLIR finalizer consumes the actual plan bytes and constructs the complete ELF. Both stages are compiled by the existing native x86-64 compiler. Both can run as separately realized AArch64/RV64IM programs in the local instruction models. No changes to prior HLIR semantics or source/runtime payloads.

The new Python `reference()` uses the unchanged historical encoder to expand the action tape, independently of the HLIR implementation. The ordinary source-bound roster also compares the action-derived plan to the original hosted source-to-plan route, and the final ELF to the original R004 direct emitter. These witnesses share the hosted computational traversal and target conventions; this is not independent source-level instruction selection or formal ISA equivalence.

## Wire contract

Little endian. 24-byte header: `MCCTPA01` (8 bytes), ELF machine u32 (183 or 243), nonzero action count u32, nonzero RW bytes u32 below 67108864, reserved zero u32. Followed by exactly count 12-byte actions: `kind:u8,d:u8,s:u8,t:u8,v:u64`. Register values must be at most 31. Unused fields are zero. Branch targets are action indices within the tape. Signed immediate fields use two's complement. Input at most 524288 bytes. The resulting word count must be at most 131072 and the complete output plan at most 524288 bytes. Semantic refusal never publishes a partial plan. Resource and transport refusal remain distinct.

| Kind | Meaning | Operands |
|---:|---|---|
| 1 | Constant | d, v |
| 2 | Add/sub immediate | d,s,v signed [-2048,2047] |
| 3 | Binary | d,s,t,v (0 add,1 sub,2 mul,3 and,4 or,5 xor,6 shl,7 lshr) |
| 4,5 | Word load/store | d,s,v (aligned offset 0..2040) |
| 6,7 | Expanded slot load/store | d,s,v (aligned offset up to 4194304) |
| 8 | Expanded address | d,s,v (unsigned offset below 67108864) |
| 9 | Stack adjust | v signed nonzero aligned 16, magnitude at most 4194304 |
| 10,11 | Byte load/store | d,s |
| 12 | Conditional transfer | d condition (0 eq,1 ne,2 ult,3 uge), s,t, v destination action |
| 13,14 | Jump/call | v destination action |
| 15 | Linux syscall template | v (63,64,93) |
| 16 | Return | all unused fields zero |

Large offsets preserve reserved scratch register restrictions of R004. These checks are not a full instruction safety policy, effect admission or arbitrary foreign-action verifier. Even a correctly formed action tape can describe code with unintended behavior; only reviewed source-bound tapes enter the qualified pipeline. The fixed wire-control packets are evaluated as data, never run as generated executables. Do not execute arbitrary inputs. No UGK or actual deployment is implied.

## Qualification and reproduction

Clean Git export, Linux x86-64, Python 3.10+, GCC and Clang with cross assemblers. New output paths outside source tree. The R005 evidence archive is optional, and required to replay an occurrence with its archive pin. Ordinary fixed roster: 68 application images (66 R005 images and 2 encoder images) and 19 wire controls. Each case runs the reconstructed encoder, historical direct x86-64 realization, GCC and Clang; each source-bound image feeds the actual reconstructed encoder plan through the reconstructed finalizer. The interpreter subset is all wire controls plus both targets of specimen and record_heap. Model subset is both host models on both specimen output targets and four small wire controls; only specimen images are executed in the target instruction models. Large encoder self-images are compared using actual x86-64 native encoders and finalizer, not reconstructed by target models. Cross-assembler byte readback covers both portable encoders and both portable finalizers. No actual ARM/RISC-V execution. Passive replay regenerates source-bound packets, plans and ELF bytes, checks native occurrence observations as recorded, and replays selected interpreters and models without executing archived binaries.

```sh
python -B VERIFY.py
python -B -m unittest discover -s tests -v
python -B tools/hlir-portable-encode.py discover
python -B tools/hlir-portable-encode.py actions --target aarch64 --source PATH.hlir --config CONFIG.json --out ../actions
python -B tools/hlir-portable-encode.py build-encoder --host x86_64 --out ../encoder
python -B tools/hlir-portable-finalize.py build-finalizer --host x86_64 --out ../finalizer
# Only for a reviewed source-bound fixture action tape:
../encoder/entry.elf < ../actions/actions.bin > ../plan.bin
../finalizer/entry.elf < ../plan.bin > ../image.elf
python -B tools/hlir-portable-encode.py qualify --out ../r006-evidence --predecessor /path/to/MCCT-MATURITY-T5-R005-EVIDENCE.zip --authorize-fixture-execution
python -B tools/hlir-portable-encode.py verify --evidence ../r006-evidence --predecessor /path/to/MCCT-MATURITY-T5-R005-EVIDENCE.zip
```

## Remaining engineering

Move semantic expression traversal, stack slot assignment, function prologue/epilogue generation and runtime action generation into HLIR from the native linked-object wire format. Introduce a target-selector into the native compilation chain, then reconstruct the complete compiler on actual alternative targets (and separately in sufficiently capable models). This revision removes the machine-action-to-instruction-plan dependency only. Actual target execution, independent trust-root admission, full Windows runtime and broader legacy migration remain outstanding. No claim of full-profile target-native self-hosting, universal equivalence or formal runtime correctness. The R004 model resource holds remain open.
