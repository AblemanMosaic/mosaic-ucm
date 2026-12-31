# Maturity Turn 5 R008 — portable compiler reconstruction

Standing INFORMATION_ONLY; authority effect NONE; g0 CLOSED; Turn 4 independent disposition HELD. No live effect grants, adversarial campaign, publication or foreign object admission.

R007 supplied the five-stage compiler. R008 adds a fixed, source-bound shell rebuild driver and a faster bounded instruction-model loop for compiler-sized investigations. The C model consumes instructions decoded from the actual ELF bytes by the unchanged R004 decoder. It does not consume compiler IR or emitted metadata, execute guest code natively, or model a general Linux loader. GCC and Clang compile the same C interpreter; they are not independent ISA implementations. The C loop's trace, memory, call stack, stream accounting, outcome and step counts are compared with the original Python model on the ordinary inherited application roster. The expanded ceiling is a qualification-only model resource envelope, not a change to HLIR fuel or memory semantics. The library and OpenSSL are not part of the ordinary native rebuild.

The exact twelve source modules, five entry identities and six runtime resource limits are pinned in `spec/maturity5r8-stages.tsv` and compared against existing source contracts. Native shell transport assembles the R003 object frame and target magic/limits; computational transformations occur solely in the five stages. Shell `printf`, `wc`, `cat`, `mkdir`, `chmod`, `dirname`, `basename`, `od`, `uname` and ordinary filesystem operations remain declared dependencies. Seed custody and authorization are external; the e_machine check is a format check, not admission. Output is isolated in a fresh directory, outside source and seed. A failed command leaves incomplete output and is not a valid successor.

## Builder reproduction

Linux x86-64, Python 3.10+, GCC, Clang, OpenSSL development headers/libcrypto. Use a clean Git export. Output outside source. Do not run archived native binaries. All builder executions use freshly constructed reviewed fixture programs.

```sh
python -B VERIFY.py
python -B -m unittest discover -s tests -v
python -B tools/hlir-portable-reconstruct.py discover
python -B tools/hlir-portable-reconstruct.py qualify --out ../r008-evidence --authorize-fixture-execution
python -B tools/hlir-portable-reconstruct.py verify --evidence ../r008-evidence
```

The campaign creates a fresh x86-64 five-stage seed with the existing native compiler. It executes the shell-only cross generation for each target, checks source-bound object/link identities and action/plan/ELF correspondence, then compares the accelerated and original models. Each target generation runs every source through that target's preceding compiler image in the model; actual outputs flow through the next stage. Exact equality is measured against the first cross generation, not against the different historical R004 lowering. A step hold is distinct from refusal, disagreement or environment failure. The evidence records each modeled operation's input and output identities, trace and resource accounting. Passive verification recomputes source and wire bindings, rebuilds the model libraries and replays model executions; it does not rerun archived native executables. Fresh builder occurrence and passive replay are not independent acceptance.

## Actual target occurrence (not available on the builder)

On a supported Linux AArch64 or RV64IM environment, or Linux with an installed `qemu-aarch64`/`qemu-riscv64` user emulator:

```sh
python -B tools/hlir-portable-reconstruct.py target-qualify --target aarch64 --runner native --out ../arm-rebuild-evidence --authorize-fixture-execution
```

Use `--target riscv64` for a RISC-V host; `--runner qemu` for emulation. The receiver emits a fresh five-stage seed using the historical hosted direct emitter, performs G1/G2/G3 shell rebuilds and compares successive compiler bytes, checks source and wire correspondence, then compiles and executes a small source specimen. This is a proposed target qualification, not builder evidence of target loading. Its exact predecessor-seed route differs from the builder's x86-native cross-generation route. Independent target review should inspect the seed, exact source and platform, not import a PASS from the builder. Target qualification does not require GCC/Clang or libcrypto because it does not invoke the C model.

The ordinary native rebuild can be invoked directly with reviewed fresh seeds:

```sh
sh tools/hlir-portable-rebuild.sh --authorize-fixture-execution aarch64 aarch64 native ../seed ../g1
sh tools/hlir-portable-rebuild.sh --authorize-fixture-execution aarch64 aarch64 native ../g1 ../g2
```

Use the exact catalog, verified seed custody and independently assessed environment. Compare all five outputs, not just the finalizer.

## Turn 5 scope and retained gates

- Linux x86-64: earlier native compiler reconstruction and diverse seed evidence; independent Turn 4 acceptance still held.
- Linux ARM/RISC-V: direct general-region emission and complete five-stage native compiler implementation; R008 investigates recursive model reconstruction. Physical and QEMU qualification remain external to the builder.
- Windows: R002's pure-kernel PE/COFF route and Windows calling convention host witnesses; Windows loader receiver still not run here, full general-purpose runtime and self-hosting remain held.
- Legacy lifting: R001 pure unsigned C subset, definedness and symbolic translation checks; signed arithmetic, pointer/lifetime recovery, memory, effects and broad translation validation remain held.
- General streaming I/O, foreign object trust, MCIR admission, live UGK mediation, native substrate migration and production adoption remain open. No automatic authority or deployment from any reconstruction result. Turn 6 research can only proceed with these holds explicit; independent review gates cannot be discharged by the builder.
