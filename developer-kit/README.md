# MSS and UCM v0.3 developer kit R014

For the AArch64 compiler and canonical storage integration, run [Build ARM Storage](BUILD-ARM-STORAGE.cmd). [Namespace, R065 and SemCrys rehearsal](ARM-STORAGE.md)

For the BCM2711 AArch64 recovery profile, run [Build AArch64](BUILD-AARCH64.cmd) and [Rehearse AArch64](REHEARSE-AARCH64.cmd). [Boot, device and recovery profile](AARCH64.md)

For the freestanding x86-64 profile, run [Build Freestanding](BUILD-FREESTANDING.cmd) then [Rehearse Freestanding](REHEARSE-FREESTANDING.cmd). The build produces a bootable EFI and disk from source. The QEMU guest installs its own memory and descriptor tables and uses direct serial and ATA access. [Boot and native runtime boundary](FREESTANDING.md) · [Scalar WASM source profile](scalar-wasm/README.md)

Extract into a fresh Windows x64 directory. Double-click [Build Native](BUILD-NATIVE.cmd). The offline build uses the carried Mosaic bootstrap, Windows CMD, Windows PowerShell, and file and hash utilities. The owner JSON importer, constructor, evaluator, source partitioner, renderer, compiler, and produced programs are Mosaic-built. Windows PowerShell transports byte buffers to and from those programs. The owner JSON path has no Python dependency.

## Native construction

- **MoMeCom.** The native importer parses the editable owner JSON, checks the compiler rule roster, and produces typed source decks and execution order. The selector looks up rules and macros, binds the typed laws, and emits fresh MMC025C v2 plans. The bootstrap evaluator reconstructs generation one, which reconstructs generation two. Both source and executable identities match the retained reference. The kit carries the evaluator's lexical complement. [JSON importer](constructor/owner-json.hlir) · [Owner model](authoring/owner/seed/vm-constitution-v1.json)
- **Mosaic Compiler.** The new evaluator executes native-lowered plans for all 73 historical compiler rules and the module declarations in both owner styles. It reproduces both exact R025 Linux ELF outputs. The Win64 compiler is reconstructed from its editable successor HLIR, compiles itself byte for byte, and then rebuilds the importer and the rest of the kit. [Editable compiler architecture](authoring/owner/corpus/compiler-architecture-v10.json)
- **Large modules.** The native partitioner groups complete sibling subtrees into bounded pieces. The constructor evaluates and renders each group. The host rejoins the rendered groups with their delimiter and whitespace framing. The build verifies the complete source before compiling it. The large path covers the Win64 app compiler, Calculator, SemCrys, MFS publisher, journal reader and appender, witness tool, signature verifier, and the four toolchain stages. [Native partitioner](constructor/partition-source.hlir)
- **MSS source roster.** R007 extends R006's 31-unit grouped roster to 46. The added units cover Universal UI and Source Installer policies, the R079 network kernels, Polyglot's native frontends, and four native WebAssembly compiler stages. The MCCT path accepts individual modules and linked projects through the rebuilt frontend and linker. [Expanded roster](profiles/MSS-SOURCE-ROSTER.json) · [Bounded roster](profiles/GECK-ROSTER.json)

## Rehearse after building

| Entry point | Evidence |
| --- | --- |
| [Rehearse recipe change](REHEARSE-RECIPE.cmd) | Imports a changed owner architecture JSON, regenerates a distinct compiler, and compiles a vertical-tab source that the original compiler refuses. The resulting ELF matches the original compiler's output from the ordinary-whitespace source. |
| [Rehearse extensions](REHEARSE-EXTENSIONS.cmd) | Exercises installer and network gate cases, runs a fresh Calima program through Polyglot, MoMeCom and Mosaic Compiler, and reassembles five policy WASM binaries from retained assembly plans. Checks malformed owner JSON refusals. |
| [Rehearse MSS sources](REHEARSE-MSS-SOURCES.cmd) | Runs Resource, CogK, kernel tag operations, and CARA fixtures. The built SemCrys SPV2 packer produces the exact owner fixture archive. The rebuilt verifier and restorer consume that newly produced archive and recover the exact source and digest. |
| [Rehearse substrate](REHEARSE-SUBSTRATE.cmd) | Runs 13 cases across CH014, MCPas, KIR, CogK, and the framed kernel preflight. |
| [Rehearse journal](REHEARSE-JOURNAL.cmd) | Builds and recovers the paired journal, state, and signed historical fixture witness with the generated MFS decision. Requires duplicate terminal refusal on recovery. |
| [Rehearse MFS source edit](REHEARSE-EDIT.cmd) | Run after Rehearse journal. An alternate editable MFS law returns `UNKNOWN_IO` for the absence observation and preserves the recovered-head verdict. |

## Build your source

The bounded [GECK build](GECK-BUILD.cmd) accepts an HLIR or MCCT input and a fresh output path. For a larger HLIR module, run the following command after building the kit.

```powershell
powershell.exe -NoProfile -File .\Construct-Native.ps1 -Mode Source -InputSource .\source\calculator.hlir -OutputDirectory .\native-out\calculator-edit -Evaluator .\native-out\constructor\vm-2.exe -Compiler .\native-out\Mosaic-Win64-App-Compiler.exe
```

Use the root Win64 compiler for SH2 bounded-stream programs and the app compiler for Win64 applications. Both paths retain source, plans, evaluator results, generated products, and terminal records. The partitioner accepts one ASCII rooted module with up to 1 MiB of input and 131,072 tokens. Each selected plan uses the original evaluator's limits.

The [owner JSON](authoring/owner/corpus/compiler-architecture-v10.json) is the editable input. R007 writes indexed decks and rule-order files under `native-out/constructor/owner-inputs` during the build. To try a separate owner variant after building, run `Construct-Native.ps1 -Mode Owner -OutputDirectory .\native-out\my-owner -Architecture .\my-architecture.json`, then pass that output directory as `-DeckDirectory` to Compiler mode. The importer accepts the bounded owner JSON profile with ASCII strings, integers, arrays, objects, booleans, and null. It rejects duplicate keys, invalid integer widths, and trailing data. The fixture uses a separate work directory.

## Release boundary

R014 is local build and execution evidence. Full closure still requires remaining owner-native subsystem implementations and target bindings, authenticated current-use UCM/P/PPI execution, Software Center signing, and independent QEMU, browser, and Pi qualification. The WASM rehearsal establishes native assembly correspondence from retained plans. The full source-to-WASM route still requires native lexical and typed-tape construction for the applicable profiles. Polyglot's frontend and lab modules build from SH2. Their upstream `.mos` lowering and GUI build remain separate. The source probes and historical signatures carry no new authority. [Release profile](PROFILE.json) · [Held interfaces](profiles/REMAINING-MSS.md)
