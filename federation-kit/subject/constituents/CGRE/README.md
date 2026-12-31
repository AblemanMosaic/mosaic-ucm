# Mosaic CGRE

**Constitutionally Governed Relational Engine** · `0.3.0a1` · unified development candidate

CGRE explores and conducts bounded relational computation under explicit constraints. Its central distinction is between the semantic identity of a computation, the physical realization of that computation, and the evidence that establishes their correspondence. A result, receipt, successful check or efficient realization does not confer authority.

This is the unified, source-only repository. It contains the Python reference, indexed Python alternatives, native C17 fixed-roster reachability and typed rewriting, the witnessed native engine and a separately implemented numerical checker. Use one `cgre` entry point, the Python SDK, or the documented raw native CLI/ABI. No historical ZIPs, build binaries, qualification logs, private runtimes or credentials are needed for ordinary core operation.

**Standing:** bounded development candidate, not an admitted production runtime, hardened sandbox, general theorem prover or independently accepted release. See [qualification](docs/QUALIFICATION.md), [release gates](docs/RELEASE_CHECKLIST.md) and [receiver handoff](docs/RECEIVER_HANDOFF.md).

## Quick start

Python 3.10+ and `jsonschema>=4.18,<5`. In a trusted source checkout (verify an exact exported snapshot before generating build files):

```sh
python -B VERIFY.py                   # use --git-checkout for a pristine Git clone
python -m pip install .               # use an operator-controlled environment; dependencies may need installation
cgre discover --json
cgre describe plan --json
cgre schema execute-request --json
cgre realizations
cgre net-analyze --input examples/chip-relaxed.net.json
python -B examples/agent_demo.py
python -B examples/checkpoint_demo.py
```

Without installing the package, set `PYTHONPATH` to the absolute `src` directory and use `python -B -m mosaic_cgre` instead of `cgre`. The Python reference does not require native binaries.

## Native build and use

On Linux, install or otherwise provision a C17 compiler (GCC/Clang), CMake 3.16+, pkg-config, json-c, GMP and OpenSSL Crypto development libraries. These are explicit dependencies, not bundled or automatically acquired by CGRE. Build out of tree:

```sh
cmake -S . -B ../cgre-build -DCMAKE_BUILD_TYPE=Release
cmake --build ../cgre-build --parallel
ctest --test-dir ../cgre-build --output-on-failure
ENGINE=../cgre-build/native/engine/cg4
CHECKER=../cgre-build/native/engine/cg5_numeric_check
cgre native discover
cgre native contract --contract cli
cgre native version --binary "$ENGINE" --binary-sha256 "$(sha256sum "$ENGINE" | cut -d ' ' -f1)"
python -B examples/native_demo.py --binary "$ENGINE" --checker "$CHECKER"
```

The example uses locally derived pins and demonstrates guarded planning, full versus specialized execution, complete occurrence equality with Python, independent numerical checking, composite replay and persisted checkpoint continuation. Real use needs independently supplied expected identities and an operator-selected trusted binary. Native outputs are raw versioned records, unlike the reference response envelope. Exit 0 is transport success, not necessarily a goal reached, mathematical claim established, or authority granted. Read [native guide](docs/NATIVE_API.md) before invoking the process interface.

The CMake switches `CGRE_BUILD_ENGINE`, `CGRE_BUILD_PACKED`, `CGRE_BUILD_REL` independently control the three native components. `-DCGRE_BUILD_ENGINE=OFF` avoids GMP/json-c/OpenSSL requirements when only the legacy typed ABI and packed reachability are needed. Native Windows qualification remains open; WSL is a Linux profile. Python-only installation does not build or bundle native binaries.

## Computational scope

| Capability | Realizations / limits |
|---|---|
| Typed relational transformation | Python reference; bounded native C17; positive ordered injective matches, atomic rewrites, graph typing and dangling-edge checks |
| Reflective computation | Active rule changes within a fixed ceiling; external revision proposals never self-authorize |
| Numerical computation | Exact Q(√2), rational interval certificates, sign guards; binary64 diagnostics and physical evidence holds in the reference; native exact/interval subset only |
| Search and topology | Deterministic bounded pathway discovery and labeled transition graphs; guard and counter invariants; incomplete exploration never proves global unreachability |
| Optimization | Indexed matching, fixed-roster reachability, snapshot previews, exact identity-rule specialization and prepared repeated searches; logical budgets conserved |
| Witnessing and verification | Canonical receipt chains, symbolic replay, separate native positive numerical checking; held receipts establish no positive numerical fact |
| Continuity | Semantic checkpoint preparation and verified resume; separate local POSIX content-addressed store, not native memory-image persistence |
| Application compilers | Bounded single-firing Petri nets, weighted chip-firing, numerical route and reflective-policy scenarios |
| Receiver interfaces | Explicit scoped exchange, semantic projection, structural binding, candidate CEIR and situational selection; no production authorization |

## Architecture and contracts

```text
Model / explicit standalone candidate
    -> Semantic IR -> non-executable authoring projection -> Executable IR
    -> proposed plan, search and ordered matches
    -> chosen reference or native computational realization
    -> atomic rewrite, ceiling, invariant, guard and budget checks
    -> occurrence + numerical receipts -> replay and independent checks
    -> optional checkpoint / external evidence and receiver admission
```

`execution-ir` is the historical wire identifier for the non-executable authoring projection; `executable-ir` is the distinct lowered subject. Release version `0.3.0a1` does not alter established v0.1 wire identities. CGRE is the engine, CGRC the discipline, CGRK the minimal relational kernel. PEIR is Procedural Execution IR, CEIR Computer Execution IR, PhysEIR the physical realization umbrella; the general rewrite receiver extension is not ratified.

- [Constitution](constitution/CGRE.md), [runtime](specifications/RUNTIME.md), [machine contract](specifications/MACHINE_CONTRACT.md) and [native engine contract](native/engine/CONTRACT.md)
- [Source map](docs/ARCHITECTURE.md), [terminology](docs/TERMINOLOGY.md), [applications](applications/README.md), [research](research/README.md)
- Reference cognitive ABI: `src/mosaic_cgre/contracts/catalog.json` and its 68 JSON schemas; `cgre describe` and `cgre schema` are the installed discovery surface.
- Native process ABI: `cgre native contract --contract cli`; sidecars: `--contract r5-operations`; realization roster/facade operations: `cgre realizations`.
- Native C ABIs: `native/include/cgrk_rel.h` (typed candidate rewrite), `native/reachability/include/cgrk_packed.h` (fixed-vertex closure), and internal bounded `native/engine/vendor/r2/cgrk_graph.h`. The witnessed engine does not yet offer a new public status-returning in-process ABI.

## For agents and SDK clients

Read [AGENTS.md](AGENTS.md), [agent quickstart](docs/AGENT_QUICKSTART.md), the [CGRE skill](skills/cgre/SKILL.md), [workflow reference](skills/cgre/references/WORKFLOWS.md) and [native API](docs/NATIVE_API.md). The SDK preserves reference and native transport distinctions:

```python
from mosaic_cgre.api import invoke
from mosaic_cgre.native_runtime import invoke as native
print(invoke('describe', name='plan'))  # reference operation envelope
print(native('discover'))              # realization registry; no binaries required
# native('plan', request, binary=engine, binary_sha256=external_binary_pin,
#        pins=[expected_executable_root, expected_request_root])
```

Choose realizations explicitly. `cgre plan` and `cgre opt-plan` use Python; `cgre native plan` and `plan-specialized` use the pinned native process. Never silently switch after a held or failed operation. Local RSC experiments have shown situation-dependent trade-offs; externally pinned selection evidence can be replayed through the optional integration tools. Automatic general optimization admission is not implemented.

## Research extension and external receivers

M1–M6 exact research-stage archives are **not** installed with the core. For original cross-domain experiments (including the fixed CPU rendering target), extract the separate lineage ZIP and explicitly set `CGRE_STAGE_DIR` to its `research-stages` directory. `cgre optimize discover` and `plan`/`lower`/`direct` local representations work without those archives; actual stage execution requires the exact pinned archives. Missing archives are held, never fetched implicitly. See [optimization guide](docs/OPTIMIZATION_INTEGRATION.md).

UCM/AMCAS, UCL/Tessera, RSC, SemCrys, CMBA, THR, MCRM, UGK, CCP, Pippi, MEC, CGSOS and related external systems have individually scoped adapters and reproduction procedures. Supply external runtime archives separately under their own terms. The pinned UCM compiler's `PURE_ELIGIBILITY` reachability profile does not admit the proposed `CGRE_BOUNDED_REWRITE` operation. [Integration profiles](docs/INTEGRATION_PROFILES.md) identify boundaries; local fixture checks, structural bindings and conservation maps do not establish current-use authority.

## Source and evidence separation

The separate lineage package retains the exact original reference and R1–R5 source/evidence archives, M1–M6 stage inputs, recorded lab viewer and the consolidation qualification report. Core `tests/fixtures/` are deterministic expected-output test data, not qualified operational evidence. No build logs, compiled artifacts, archive history or runtime kits are shipped in the core. `SHA256SUMS` and `VERIFY.py` establish source-byte integrity only, not provenance or approval. The source ZIP is the candidate repository; the Python wheel, if built, is just the Python distribution and does not replace the repository.

## Reproduce and contribute

```sh
python -B tools/regenerate_contracts.py --check
python -B -m unittest discover -s tests -v
python -B examples/run_reference.py --output ../reference-results
python -B examples/application_lab.py --output ../application-results
python -B tools/math_court.py --output ../math-court.json
```

Read [qualification](docs/QUALIFICATION.md), [contributing](CONTRIBUTING.md) and [security](SECURITY.md). Keep new measurements outside source. No benchmark is a universal speedup claim. External qualification, static assurance, registered custody, actual crash recovery and Windows native acceptance remain open. No publication or tag is authorized by this source preparation.

**License:** [Apache-2.0](LICENSE); [NOTICE](NOTICE). External dependencies retain their own terms. Research manuscripts remain exploratory, not independently reviewed mathematical results.
