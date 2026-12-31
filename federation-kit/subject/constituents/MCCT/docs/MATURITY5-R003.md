# Maturity Turn 5 R003 — Direct AArch64 and RV64IM kernels

Standing INFORMATION_ONLY, authority effect NONE, g0 CLOSED; live effect grants 0. Turn 4 independent acceptance remains HELD. This is a bounded portable realization candidate, not full general-region compiler portability, target loader qualification or release admission.

## Computational contract

The R001 C-lifting subset and R002 output ABI are retained. Both targets use an explicit `mcct_eval(const uint64_t *args, uint64_t count, uint64_t *output)` function returning a 32-bit status. Count comparison uses all 64 bits, before checking either buffer. Null input is allowed at zero arity; null output is refused. Status 0 commits one u64; statuses 1 (SHIFT_RANGE), 2 (ARITY), 3 (NULL_BUFFER) and new status 4 (REQUIRE) leave output unchanged. Caller supplies valid aligned storage; general pointer validity is not established. Unlike R002, status 4 provides a pure HLIR `require` refusal in the additional HLIR-only profile.

The new Python-hosted lowerer consumes original source checked by the independent general-region HLIR v2 oracle under the exact R001 fixed kernel configuration. It uses a shared scalar-expression lowering plan and two directly implemented instruction encoders. Helpers may have scalar u64/bool arguments and results; checked, acyclic calls can cross modules and are inlined with evaluated arguments in order. The kernel must return u64 and have 0–4 u64 parameters. The existing `lifted.main` wrapper is only for the source oracle; wrapper I/O is not compiled. Bounds: eight inlining levels, 8192 expanded expression nodes, 254 static stack slots, 2032 frame bytes, fewer than 65536 emitted bytes. These are compilation/resource holds, not a general runtime fuel-accounting proof. The exact fixed source configuration includes sufficient fuel for the bounded scalar subset; no general arbitrary-resource contract is asserted.

No general records, dynamic references, recursion, loops, heap or effect providers are lowered. The new two-module fixture uses pure imported Boolean and scalar functions plus an explicit `require`. No language semantics are changed, and the local target profiles are not canonical MCIR/CEIR admission. Neither backend is self-hosted yet.

## Native realization and witnessing

AArch64 uses AAPCS64 x0/x1/x2 for arguments and w0 for status; RV64IM uses LP64 soft-float a0/a1/a2 and a0 for status. Stack pointer is 16-byte aligned. No actual helper calls are emitted; volatile integer registers and bounded stack slots implement the scalar closure. No floating/vector instructions are emitted. RISC-V deliberately disables compressed instructions and uses an inverted short conditional branch over a long JAL to avoid a distant B-immediate constraint. AArch64 uses conditional branches and B. Both targets explicitly compare the shift count with 64 instead of accepting the target's masked shift semantics. Raw instruction encodings and relocations of internal control flow are produced directly; the object has no external relocations.

The direct ELF64 ET_REL has `.text`, a single global `mcct_eval`, string tables and non-executable stack note. The ELF machine IDs are 183 and 243; RV64 flags 0 denote the soft-float LP64 choice. The emitted assembly listing is a secondary projection of the *same* lowering plan; Clang's integrated assembler provides exact byte encoding correspondence, not an independent semantic lowering. Independent local instruction-byte models consume emitted bytes only, decoding registers, arithmetic, memory, conditional flow and return. They enforce a bounded initialized stack, immutable input, exactly one successful output store, no refusal output stores, stack restoration and preservation of modeled nonvolatile integer registers. They do not model an entire ISA, CPU, vector register file or OS. They are not actual hardware or external-emulator observations.

A freestanding conventional target receiver is compiled with cross Clang and lld, linking the **direct** object. It uses Linux read/write/exit, no libc or dynamic loader, and a fixed six-word request / three-word response. The linked `mcct_eval` code is read back exactly. The receiver checks buffer canaries and input immutability; actual register-canary execution is not provided. It is a qualification artifact, not a direct MCCT ELF executable constructor or full native runtime. Actual Windows loader execution from R002 remains held.

The fixed campaign compares the 233 C cases from R001, 16 additional HLIR cases, 79 inherited ABI controls, 5 additional ABI controls for the two-module case and 17 high-count controls. Clang AST expectations and the independent source interpreter agree for inherited cases. The 16 C-to-HLIR SMT obligations are replayed; no formal machine-code equivalence proof is claimed. Conventional GCC/Clang host C execution is limited to the 206 defined C inputs; the 27 undefined inputs are witnessed by explicit HLIR refusals only. Source/correspondence/occurrence identities and raw host C observations are retained. No adversarial campaign was conducted.

## CLI and reproduction

Use a clean source export. Python 3.10+, Clang with AArch64 and RISC-V integrated assemblers, lld, GCC, llvm-objdump and libz3 for builder qualification. No private inputs. Output directory must be new and outside the source tree.

```sh
python -B VERIFY.py
python -B -m unittest discover -s tests -v
python -B tools/hlir-risc-kernel.py discover
python -B tools/hlir-risc-kernel.py build --target aarch64 --source fixtures/maturity5r1/guarded.c --out ../arm-kernel
python -B tools/hlir-risc-kernel.py build-hlir --target riscv64 --arity 2 --source fixtures/maturity5r3/scalar.hlir --source fixtures/maturity5r3/application.hlir --out ../rv-multi
python -B tools/hlir-risc-kernel.py qualify --out ../risc-evidence --z3-lib /lib/x86_64-linux-gnu/libz3.so.4 --authorize-fixture-execution
python -B tools/hlir-risc-kernel.py verify --evidence ../risc-evidence --z3-lib /lib/x86_64-linux-gnu/libz3.so.4
```

Passive verification checks the exact manifest, regenerates direct object/text/assembly bytes, rereads the archived assembler and receiver function bytes, replays the local byte models, checks fixed source and solver records and host C observations. It runs no archived binary; it does not authenticate historical builder occurrences. Qualification replays fresh conventional witnesses.

## Actual target receiver — NOT_RUN

On a 64-bit Linux AArch64 machine, with Python, target-capable Clang, lld and llvm-objdump installed:

```sh
python -B tools/hlir-risc-kernel.py target-qualify --target aarch64 --runner native --out ../arm-target-evidence --authorize-fixture-execution
```

On native RV64 Linux use `--target riscv64 --runner native`. On a host with qemu-user installed use `--runner qemu` and the matching target; the receiver refuses missing emulation and records the execution route distinctly. All executables are freshly generated and conventionally linked before executing the fixed fixture roster. The actual target procedure has not been executed here because neither matching hardware nor QEMU is available. This procedure checks the actual receiver, not independent admission, a universal ISA proof or a sandbox.

## Remaining roadmap

Turn 5 still requires expanded general-purpose target lowering (records, allocation, loops, native function ABI and linking, runtime effects), direct portable runtime/ELF or PE construction, compiler reconstruction on target, actual target evidence, broader C lifting and translation-validation coverage. The next substantial target is the general-profile runtime and lowering shared across the portable pathways, rather than indefinitely growing this pure scalar corpus. Preserve Turn 4 external holds and the existing Linux compiler fixed points. Turn 6 integrated substrate work is not yet complete or admitted.
