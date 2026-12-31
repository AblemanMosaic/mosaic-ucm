# Turn 2 — structured direct realization

Standing INFORMATION_ONLY; authority effect NONE. This is a local computational and execution-facing profile, not canonical MCIR/CEIR, not a production operating system runtime, and not an external admission. Inherited HLIR grammar and word-buffer ABI are unchanged.

## Direct lowering

`mosaic_mcct.hlir2.native.lower.compile_hlir2(raw,target)` returns code bytes, ELF ET_REL bytes, ABI, a local execution-facing instruction/region IR, and receipt. The stack layout uses 4-byte word slots for scalar values and flattened vectors (not the host's native storage sizes), frame aligned to 16 bytes and bounded to 2032 bytes, code capped at 131072 bytes. It rejects resource exhaustion rather than silently spilling outside the profile. Callees are statically inlined after typed acyclic parsing; no recursive or general machine-call ABI claim. Lazy branches, dynamic checked indexes, loop counters, vector value copy, function contracts and explicit status codes preserve the parent profile. Input length and range checks precede dependent accesses; no output store until all computation and postconditions complete. Caller supplies valid aligned disjoint input and output buffers, valid stack and return address. There is no memory protection or capability enforcement on real hardware merely from this ABI.

All four target profiles are emitted directly. The I-only profiles use the inherited register-only shift-add/restoring division algorithms, the IM profiles use M instructions. Zbb is an available but unused extension in the named RV64 profile. `lwu` is used on RV64 for unsigned word values. The separate decoder/interpreter consumes actual bytes and checks aligned regions, initialized reads, input immutability, stack restoration, callee-save registers and result publication. It shares the earlier arithmetic decoder and is local, not an independent ISA oracle. External LLVM disassembly, reassembly and LLD link are witnesses only; emission has no external tool dependency.

## Direct fixture executable

`build_fixture` adds a small fixture envelope and emits ELF ET_EXEC directly: an RX load segment and GNU_STACK RW header. Input words are embedded, no path or stdin dependency. The envelope calls the directly compiled entry via JAL; writes one little-endian record consisting of 32-bit status and output words to stdout using Linux-user RISC-V write; exits 0 on full write, 1 on short/failing write. On refusal output words remain 0xdeadbeef. No general linker, executable loader, relocations, dynamic dependencies, system calls, process lifecycle or OS security qualification claimed. `execute_fixture` parses the ELF load segment and executes the bytes using a model with a limited simulated stdout and exit service; no real system calls. External execution requires authorized operator environment and exact target/emulator validation. Example optional operator command (NOT_RUN here): `qemu-riscv32 fixture.elf > result.bin`; compare exact bytes to receipt `witness.stdout_hex`. Use only your own freshly built and verified fixture; no automatic execution.

## UGK fixture mediation and MCIR/CEIR boundaries

`request_plan` defines a fixture byte and output budget, read scope limited to immutable supplied bytes and write scope limited to returning immutable JSON. Up to 8 input bytes, up to 64 output bytes. It is not a real file/stream grant. The pinned UGK r178 source is extracted with exact archive and invariant pin; worker uses UGK's own public conformance fixture and documented example procedure in a separate scratch directory. Native `test_checkpoint` is an explicitly test-only op, with `EffectAtomicity.PURE` and a gate checked through native capability attenuation. Each callback verifies the preceding native `gate_admit` receipt. Read and publish return bytes, never mutate a live stream. Scope/budget refusals have no callback for the refused operation; denied publication returns no bytes. Native receipt chain is verified. The unfounded deployment independently refuses a proposed (unregistered) real operation before its callback. No production authority, no active external grant, no real OS I/O mediation, no production registration. Native receipt timestamps and roots are run-specific; deterministic summary contains counts and dispositions only. Do not include fixture state or private keys in the evidence archive.

Actual UCM AMCAS compiles a separate native realization contract; configuration checks and Tessera obligation projection do not discharge proof obligations. The parent ten AMCAS modules are replayed exactly. Native Jnana readiness evaluation and gap certificate retain blocked admission; verified Stage L authority, ingested Tier4/5 witness, actual target run and bridge/court handoff remain absent. Local execution IR cannot be called canonical CEIR. The exact original MCIR-core/Jnana general lowering sources have not been recovered in this session; no parallel canonical implementation is introduced.

## Replay and API

Run from extracted core, with all outputs outside the sealed tree:

```sh
python -B VERIFY.py
python -B -m unittest discover -s tests -v
python -B tools/mcct.py hlir2-compile-direct --source fixtures/hlir2/line_count.hlir --target rv32i_ilp32 --values fixtures/hlir2/line-count-values.json --out ../direct
python -B tools/mcct.py hlir2-emit-executable --source fixtures/hlir2/line_count.hlir --target rv64im_zbb_lp64 --values fixtures/hlir2/line-count-values.json --out ../fixture
python -B tools/mcct.py hlir2-effect-plan --data-hex 610a62 --byte-limit 8 --output-limit 64 --capability read --capability write
python -B tools/replay-native-structured.py --private "$PRIVATE" --parent-history "$PARENT_HISTORY" --work ../t2-work --out ../t2-evidence
python -B tools/verify-native-structured.py ../t2-evidence
```

`PRIVATE` is the exact original Batch A private inputs ZIP inside the nested history. `PARENT_HISTORY` is the exact 0.2.0a1 history ZIP. No automatic installation. Replay requires actual UCM/Jnana/UGK pinned dependencies, readelf/LLVM disassembler/Clang/LLD for witnesses. Ordinary direct emission and modeled execution require only Python stdlib. Exact source/evidence replay is bounded; independent review and physical qualification remain held. No adversarial campaign.
