# Unified source map — 0.3.0a1

| Folder | Responsibility |
|---|---|
| `src/mosaic_cgre` | Model validation, compiler, Python reference and indexed realization, runtime, replay, SDK/CLI, checkpoint, domain applications and receiver adapters |
| `src/mosaic_cgre/contracts` | Established v0.1 JSON schemas and reference cognitive ABI catalogue |
| `src/mosaic_cgre/native_contracts` | Native process contract, sidecar contract, realization registry, architecture and proposed receiver target |
| `src/mosaic_cgre/native_runtime.py`, `native_cli.py`, `native_verify.py`, `native_storage.py` | Installed native process facade, independent-check composition and local store |
| `native/include`, `native/src`, `native/tests` | Original typed rewrite ABI and C17 unit test |
| `native/reachability` | Packed fixed-roster native closure library and CLI |
| `native/engine/vendor/r2` | Exact native structural graph implementation linked by witnessed engine |
| `native/engine/src`, `include` | Native local lowering, exact/interval arithmetic, guards/counter invariants, explicit actions, search, replay, receipt and independent numerical checking |
| `native/engine/tools` | Operator-only external corpus qualification, original protocol scripts, receiver proposal, integration and selection replay |
| `constitution`, `specifications` | Normative bounded semantic contract; native supplement in `native/engine/CONTRACT.md` |
| `integrations` | Explicit optional external receiver workers and dependency pins |
| `examples`, `applications` | Runnable examples, domain compilers and viewer generation guidance |
| `tests/fixtures` | Deterministic synthetic expected outputs used by tests, not operational evidence |
| `tools`, `benchmarks` | Schema generation, fixture reproduction, qualification and timing tools |
| `skills/cgre`, `research` | Agent procedure and exploratory literature |

Root `CMakeLists.txt` builds the independently versioned native targets; Python packaging installs the SDK and machine contracts only. Select realization explicitly using the shared entry point. The legacy wire identifiers, graph and numerical engine bytes remain stable. The native authoring facade calls the reference model validators, not Python transition execution. The separate M-stage archives are opt-in research dependencies; they are not active source or installed package data. Prior integration and qualification evidence is kept outside the repository. CGRE is the computational realization, not the authoritative constitutional receiver.
