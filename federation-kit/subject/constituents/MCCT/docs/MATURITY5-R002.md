# Maturity Turn 5 R002 — Direct Windows pure-kernel realization

Standing `INFORMATION_ONLY`, authority effect `NONE`, g0 `CLOSED`, live effect grants 0. Turn 4 independent acceptance remains HELD. The original six-turn roadmap controls. This is a bounded builder-host portable realization candidate, not an accepted Windows runtime or full-profile self-hosting implementation.

## Computational scope

The source domain remains the R001 pure C ULL64 subset. `mcct_win5.emit.build` lifts it to the existing checked HLIR v2, then `lower` checks the source with the independent oracle and translates the pure `lifted.fkernel` closure. The wrapper's input effects are not lowered into Windows code. Calls to acyclic helpers are inlined with evaluated arguments and lexical bindings preserved. Arithmetic is modular U64; shifts compare the count with 64 before using the x64 shift instruction, so x86 masking cannot erase the refusal. Short-circuit control flow and unused local initializers are preserved. The output store is reached only after success. The compiler is a new Python-hosted local target realization, not an HLIR-authored Windows compiler or canonical MCIR admission. Bounds: at most eight inlining levels, 8192 expanded expression nodes, 510 stack slots, at most 4088 bytes stack adjustment, fewer than 65536 emitted code bytes. Resource holds are distinct from source rejection and shift refusal. No heap, arbitrary pointers, OS calls, runtime calls, general recursion or general effects are provided. All source semantics are inherited unchanged.

## ABI and object formats

```
uint32_t mcct_eval(const uint64_t *args, uint64_t count, uint64_t *output);
```

Windows x64: args in RCX, count RDX, output R8, return status EAX. Caller supplies ordinary x64 shadow space and alignment. On the correct count, valid readable aligned `count * 8` bytes and writable aligned output of 8 bytes are required; null args are allowed at zero arity. Null output is refused. Arbitrary pointer validity and aliasing with internal runtime storage are not established. Count mismatch is checked before either pointer. Status 0 commits exactly one u64; 1 shift range, 2 arity, 3 null buffer leave output unchanged. This ABI is deliberately not the legacy C `kernel` signature or the Linux stdin/stdout ABI. The translated pure kernel, not the wrapper, is the common computational subject.

The emitted function uses only volatile registers and has no calls. A 7-byte prologue subtracts the stack frame; a single matching epilogue restores it. The stack is aligned during computation, and the frame is bounded below one 4 KiB page. A single `RUNTIME_FUNCTION` and `UNWIND_INFO` v1 record (UWOP_ALLOC_LARGE form 0) describe the prologue. Actual exception unwinding is not established. The direct COFF contains `.text`, `.pdata`, `.xdata`, one external `mcct_eval` symbol and three AMD64 ADDR32NB relocations for the runtime function. The direct PE contains `.text` RX, `.rdata`, `.pdata`, `.xdata` read-only; no imports, no DllMain, no writable executable section, zero timestamp. It is a fixed preferred-base DLL (0x180000000), no dynamic base flag and relocations stripped; no independent rebasing/ASLR claim. A loader mapping conflict is an environmental hold. The lld-linked COFF witness is not the direct PE and can have different layout and flags. The native function contains no absolute addresses or OS effects. No external compiler, assembler or linker is required to emit either direct artifact.

## Qualification

The fixed R001 16-kernel roster provides 233 input cases. Fresh Clang typed AST and the independent HLIR interpreter establish expected outcomes; the 16 R001 SMT queries are replayed, not expanded into a machine-code proof. Conventional GCC and Clang O2 C witnesses run only on the 206 classified defined inputs; the 27 undefined inputs are not executed through C. The distinct target ABI adds 79 fixed controls for count precedence, null pointers and the zero-arity boundary. The source and target wrapper meanings remain separate.

Fresh direct PE and COFF artifacts are independently structurally parsed. lld-link links the direct COFF to another PE, whose exported code and relocated unwind bytes must match exactly. LLVM objdump decodes structures, symbols, relocations, code and unwind records. On Linux x86-64 the direct and linked executable byte ranges are extracted from their export/runtime-function metadata and mapped RW then RX in a fresh witness process. GCC and Clang `ms_abi` callers execute the direct PE bytes; an assembly caller checks 8 nonvolatile GPRs and XMM6–15 (all 128 bits) on both direct and linked PE code. Input and output canaries and returned status are checked on every case. These are actual x64 instruction executions and Windows calling convention observations, **not Windows loader or exception-unwind executions**. Raw process stdout/stderr/status, tool identities, source hashes, subject/correspondence/occurrence roots and exact evidence inventory are retained. This is not a security sandbox or arbitrary-code execution service. No adversarial campaign was conducted.

## Reproduction

Use a clean Git export. Linux x86-64, Python 3.10+, GCC, Clang, libz3, lld-link and llvm-objdump for full qualification. No private inputs. Output must be outside the source tree.

```
python -B VERIFY.py
python -B -m unittest discover -s tests -v
python -B tools/hlir-windows-kernel.py discover
python -B tools/hlir-windows-kernel.py build --source fixtures/maturity5r1/helpers.c --out ../helpers-pe
python -B tools/hlir-windows-kernel.py qualify --out ../win-evidence --z3-lib /lib/x86_64-linux-gnu/libz3.so.4 --authorize-fixture-execution
python -B tools/hlir-windows-kernel.py verify --evidence ../win-evidence --z3-lib /lib/x86_64-linux-gnu/libz3.so.4
```

Passive verification regenerates both direct representations and checks linked PE structure, replays the R001 solver and independent expectations, checks recorded results/raw observations, roots and inventory. It executes no archived binary and does not independently authenticate builder occurrences. Conventional tools and witnesses remain external dependencies for qualification only.

### Native Windows receiver (NOT_RUN on Linux)

From a clean export on actual 64-bit Windows Python (not WSL):

```
py -3 -B VERIFY.py
py -3 -B tools/hlir-windows-kernel.py windows-qualify --out ../win-target-evidence --authorize-fixture-execution
```

This target-only command builds each fixed fixture DLL afresh in an isolated child process, uses ctypes WinDLL to load it, checks the exported address and loaded code/unwind bytes, calls RtlLookupFunctionEntry and compares all inputs and ABI controls against the independent HLIR source interpreter. It does not execute archived DLLs or conventional C, and needs no GCC/Clang on Windows. It records Windows environment and outcomes, holds loader failure, and does not silently substitute another image. No claim of actual execution of this procedure on Windows, dynamic rebasing, real exception unwinding or nonvolatile-register canary execution on Windows is made. A separate reviewer should return the resulting evidence and independently assess the target, tool and fixture scope.

## Continuation

1. Direct expanded-profile ARM and RISC-V realization with independent ISA and actual target witnesses; do not treat cross-target conventional objects as MCCT support.
2. Windows portable runtime effects, loader/rebasing, calling convention for general records/references, memory/resource semantics, direct native compiler and runtime reconstruction. General compiler self-hosting remains Linux-only.
3. Broader C semantic recovery, signedness/promotions, loops, pointer/lifetime obligations and translation validation. Independent Turn 4 and Turn 5 gates remain held; no canonical admission or release authorization.
