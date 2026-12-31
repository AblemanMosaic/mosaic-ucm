# CGR-IR, cognitive ABI and CLI — v0.1 wire contract

Normative Draft 2020-12 schemas are in `src/mosaic_cgre/contracts`; `catalog.json` declares operation inputs, results, arguments and standing. Use `discover`, `describe OP`, `schema NAME` (not the catalogue). `mosaic_cgre.api.invoke` shares CLI dispatch and standing classification. All reference catalogue operations return one response envelope except human CLI help; reserved operations return HELD before reading input. Discoverability is not native availability.

CLI exit codes: 0 PASS (the scoped operation succeeded), 2 REFUSED (malformed or invalid input), 3 HELD (unavailable, unresolved, incomplete, or unbound). Inspect inner results: verified held occurrences remain held, a successful negative search is bounded, a diagnostic is not proof. `authority_effect` is always NONE. CLI JSON is explicit UTF-8 with a 4 MiB read cap; duplicate keys, floating JSON numbers, NaN/Infinity, unknown fields and bad references are refused. The API accepts trusted Python JSON values. Neither transport is a hardened sandbox.

Canonical encoding: compact sorted JSON by Python string order, ASCII escapes, no floats, no trailing newline; SHA-256 of these bytes, not RFC 8785/JCS or semantic equivalence. Byte-based artifact hashes are separate. Ordered set arrays are lexicographic; legacy counter rule names and numerical policy identifiers remain stable. `compile` preserves the source as JSON plus distinct commitments and obligations. `verify-projection` recomputes using the same implementation. Externally supplied pins are separate from self-declared roots.

## IR distinctions

- Semantic IR: model identity, vocabulary, rules, initial graph, active rules, ceiling, edits, expressions, policies and limits.
- Authoring projection: `execution-ir` is the legacy non-executable wire name and standing LOWERED_NOT_EXECUTABLE. No implicit promotion.
- Executable IR: `lower` explicitly binds projection, guard overlay and compiled instructions; UCM_UNBOUND remains held.
- Planning IR: proposal bound to the model root, with goal type and rule sequence. `check-plan` checks declared goal, ceiling and length, not match feasibility. `plan`/`opt-plan` emits explicit matches; the executor rechecks admission.
- Occurrence: request, before/after configurations, journal, guards, termination and commitments. `replay`/`verify` separately check it. Evidence IR records scoped local evidence; no external admission.

## Native ABI

`native/include/cgrk_rel.h` defines the implemented bounded C17 candidate-rewrite ABI v1. It has version query, typed caller-owned structures, stable status codes, no pointers in IR, no external effects, no native guard or authority admission. Host layout is a C ABI, not a wire format. The unimplemented historical JSON transport draft is in the separate lineage archive. The packed ABI and witnessed process interface are documented in [the native API](../docs/NATIVE_API.md). See `NATIVE_AND_OPTIMIZATION.md`.

## Stability

The release candidate does not change v0.1 schema IDs or existing recorded computational identities. Future incompatible wire changes require an explicitly versioned migration. `tools/regenerate_contracts.py --check` independently reruns the generators and compares bytes. See the agent quickstart and capability catalogue for executable examples.

## Unified native process supplement

The installed `cgre native` and `mosaic_cgre.native_runtime.invoke` expose the independently versioned native process contract (`native_contracts/cli.json`), realization registry (`realizations.json`) and independent-check/store sidecars (`r5-operations.json`). They validate source inputs at the trusted authoring boundary and require operator-supplied binary SHA and expected subject roots. Raw native output and exit semantics differ from the reference envelope; see the native API. Native ordinal inspection does not become canonical CEIR. Explicit realization selection only; no automatic fallback or authority effect.
