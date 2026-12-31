# Turn 4 R005 — source-diverse bootstrap and bounded trust-root evidence

Standing INFORMATION_ONLY; authority effect NONE; g0 CLOSED; zero live effect grants. This is B7 builder qualification of the exact R004 general-region v2 compiler closure on Linux x86-64. R004 compiler source, runtime template, language semantics, limits and fixed-point bytes remain unchanged. No independent admission is implied.

## Source-diverse seed

`mcct_boot4r5/seed.py` translates raw source checked by the independently implemented `mcct_general2.source_oracle` directly to C11. It does not import the hosted compiler frontend, checked IR, old C lowering, machine encoder or native runtime implementation. Expression sequencing, resource charges, calls, loops, records and staged byte output are explicit in the lowering. The runtime uses separately allocated zero-initialized heap blocks, opaque numeric handles, explicit budgets and C stdio instead of the native mapping/stack layout. The six initial C executables (three stages for each of GCC and Clang) are hosted seeds, not the self-hosted compiler. The two C routes share this source oracle and lowering; they are not mutually independent implementations. A fresh isolated Python process records the project import inventory for each build.

Three seed routes (original direct, new source-GCC, new source-Clang) must emit the same three exact R004 fixed-point binaries, including matching intermediate objects, frames, linked images and backend requests. The source-GCC G1 rebuilds into G2, and G2 into G3, through the unchanged shell byte transport. All five reconstructions are checked against the R004 pins and source-derived hosted witnesses; no seed hash alone establishes validity. G3 compiles the full inherited 31-program roster. Each case is freshly executed against its expected result through G3-produced native code and through an alternative source-to-C GCC application witness. With the optional exact private supplementary pin, the roster has 188 cases, three private; otherwise 185. No private input bytes or receipt bodies enter Git or evidence. The record contains only input lengths/digests and observed outcomes/digests.

## Runtime template provenance and structural audit

The inherited authoring generator must reproduce all five HLIR files and `runtime-template.json` exactly in a separate output directory. GNU objdump independently decodes both raw runtime templates; decoded instruction bytes must cover the entire template exactly. The two templates (848 and 944 bytes) have 18 decoded syscall sites each: one each for read, write, mmap and 15 exit sites. This is a linear decode and immediate-selector observation, not a control-flow proof, complete effect analysis, memory-safety proof or sandbox. The fresh ELF shape is checked for the exact x86-64 ELF header, RX load segment, non-executable RW stack declaration, and absence of dynamic/interpreter headers; a separate layout calculation patches the template's dynamic fields and compares the exact runtime bytes in every generated executable. Entry relocation is checked for range and full bytes are also compared with the source-derived hosted reference. Reserved mapping size is not measured resident memory. Both final native pathways still use the inherited runtime template embedded in the compiler source. Template regeneration is provenance evidence, not a second independent native runtime.

## Minimal declared reconstruction closure

- Exact three admitted initial seed executable artifacts (or freshly constructed seeds subject to separate execution authorization); ten exact HLIR module files and the source-embedded runtime template.
- The unchanged `tools/hlir-native-rebuild.sh` opaque byte transport; POSIX shell, built-in printf and arithmetic, dirname, basename, mkdir, wc, cat, chmod, filesystem and Linux x86-64 execution environment. No Python, C compiler, assembler or linker is invoked by the ordinary native rebuild. Sufficient host resources are required.
- Seed authoring and qualification remain hosted: Python, source oracle, GCC/Clang and respective conventional environments, hosted direct emitter/reference, GNU objdump, and additional verification/packaging utilities. Exact observed top-level tool identities and source inventory are recorded separately. The transitive OS, libc, loader, compiler-toolchain, firmware and hardware trust closure is not established by those hashes.

The native compiler accepts the bounded, known checked pipeline. Arbitrary externally supplied object or linked-image admission remains held. No change to the R004 aggregate-input envelope, earlier depth/resource holds or other profile restrictions.

## Local replay (Linux x86-64 / WSL2)

From a clean Git export, output directories must be new and outside the source:

```sh
python -B VERIFY.py
python -B -m unittest discover -s tests -v
python -B tools/hlir-trust-root.py discover
python -B tools/hlir-trust-root.py build-source-seed --compiler gcc --out ../source-seed
sh tools/hlir-native-rebuild.sh --authorize-fixture-execution ../source-seed ../g1
sh tools/hlir-native-rebuild.sh --authorize-fixture-execution ../g1 ../g2
python -B tools/hlir-trust-root.py qualify --out ../trust-evidence --authorize-fixture-execution
python -B tools/hlir-trust-root.py verify --evidence ../trust-evidence
```

To reproduce the full private-roster run, append `--supplementary /private/supplementary-r001.zip` to both qualify and verify, using the exact R004 pinned archive. Only explicitly authorized fresh fixture executions, never archived binaries, should be run. The passive receiver regenerates source-derived expectations and C text, checks exact manifests and evidence identities, decodes recorded disassembly coverage, and compares all native generation/intermediate and program bytes. It does not reproduce conventional binary builds or establish historical occurrence authenticity. Host seed binary bytes, tool identities and command receipts are occurrence evidence, not portable fixed-point requirements.

## Independent disposition handoff

The reviewer should independently bind the exact source Git revision and manifest; inspect the source oracle, alternative C lowering and runtime, source compiler modules, historical runtime template and generator; choose trusted conventional compiler/toolchain provenance and host; freshly build seeds; reproduce all three stages with the reviewed toolchain; assess the retained holds and trust assumptions; and return an explicit reviewed disposition bound to the source, evidence and jurisdiction. Do not execute packaged historical evidence binaries or accept a builder-produced import roster as an independent attestation. Use private custody for the optional journal input and its evidence. A mismatch is a hold rather than a vote. No adversarial campaign is requested or performed in this revision.

The builder gate may record PASS_BOUNDED_NATIVE_RECONSTRUCTION, but organizationally independent trusted parent assessment, independent local acceptance, foreign-object semantic admission, independent native runtime and canonical representation admission are held or not established. DDC-style convergence is now stronger because the alternative seed separates frontend and runtime implementation, but this is not a Wheeler trusting-trust proof. Both seeds share the source/specification, original native runtime template as subject input, Python host, OS/hardware and builder custody. External disposition is required for Turn 5 admission; do not mark the full-profile trust-root maturity milestone unconditionally complete. Next research after that gate is the declared legacy lifting/portable realization program; preserve the Linux fixed points as witnesses.
