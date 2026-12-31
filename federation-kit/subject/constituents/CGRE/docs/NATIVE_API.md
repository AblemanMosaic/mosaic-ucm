# Native CLI, SDK and computational ABI

Use `cgre native discover` or `cgre realizations` for profiles, `cgre native contract --contract cli` for all raw operations and exact positional pins, `--contract r5-operations` for sidecars, `--contract architecture` for boundaries, `--contract receiver-target` for the non-admitted proposal. All are packaged JSON. `cgre discover`, `describe`, `schema` remain the independent reference cognitive ABI; its envelope is unchanged.

## Operation routing

| Operation | Input | Out-of-band pins (in order) |
|---|---|---|
| `version` | none | none |
| `plan`, `search`, `topology` (+ `-specialized`) | `search-request` | executable root, request root |
| `search-repeat`, `search-repeat-specialized` | `{request: search-request, repetitions: 1..16}` | executable root, **outer** request root |
| `execute`, `execute-specialized`, `lower-local` | `execute-request` | executable root, request root |
| `numeric` | `{document, request}` | request root (outer document/request record) |
| `replay`, `checkpoint-prepare` | `verify-request` | executable root, original execute request root, receipt head, occurrence root |
| `checkpoint-check` | `checkpoint-check-request` | checkpoint root |
| `checkpoint-resume` | `checkpoint-resume-request` | checkpoint root, resume request root |
| `numeric-check` | `{document,receipt}` | document root, numerical request root, receipt root; `--binary` names checker |
| `composite-verify` | `verify-request` | same as replay; additional `--checker`, `--checker-sha256` |
| `store-put` | checkpoint | checkpoint root; `--store` required |
| `store-get` | none | checkpoint root; `--store` required |
| `store-resume` | `checkpoint-resume-request` | checkpoint root, resume request root; `--store` required |

For every executing operation add `--binary /trusted/path --binary-sha256 EXTERNAL_SHA`. Use `--input FILE` or `--input -` (stdin) where input is required. The facade parses strict JSON and validates frozen authoring contracts before native execution; it emits canonical ASCII JSON plus newline. The raw C process accepts canonical ASCII only and trusts the authoring boundary. The Python SDK is `mosaic_cgre.native_runtime.invoke(operation, payload, binary=..., binary_sha256=..., pins=[...], checker=..., checker_sha256=..., store=...)`. All optional parameters are explicit. The facade requires a trusted binary pin even for version inspection. Raw binary pin checks do not prevent path replacement races; select stable operator-controlled locations.

For `numeric`, pin `digest({document,request})`; the independent checker instead takes the document, inner numerical request and receipt roots. `lower-local` is an inspection artifact, not canonical CEIR. `search` explores the declared bounded domain; `plan` stops at the first dequeued goal. A `HELD` event or incomplete search can serialize successfully (exit 0); read its operation-specific standing, cutoffs and termination. The native facade returns exit 2 and a transport-refusal record on failed validation or process failure. SDK exceptions mean no accepted result. Raw `cg4` uses exit 2 for typed host refusal; other nonzero exit is unsuccessful transport. Never retry unknown effects or silently fall back to another engine.

## Reproducible worked example

```sh
python -B examples/native_demo.py --binary ../cgre-build/native/engine/cg4 --checker ../cgre-build/native/engine/cg5_numeric_check
```

The example uses the reference compiler to construct the executable, then uses both SDKs and the CLI to compare exact bounded results. It includes a guarded occurrence, repeat search, symbolic replay, positive numerical check, composite verification, checkpoint prepare, resume and local store round trip. Demo-derived roots are not independent trust anchors. Preserve the actual input documents, explicit external expected roots and exact outputs; do not pass only a digest or a claimed standing.

## ABI and boundaries

`cgrk_rel` is the original typed candidate-rewrite shared library (ABI v1); `cgrk_packed` is a separate fixed-vertex closure library (ABI v1). Both expose caller-buffer/ownership contracts in their headers. The `cgpk` CLI consumes bounded decimal tokens and emits JSON lines. The R2 `cgrk_graph` static library is linked by `cg4`; its header is available but the full witnessed process engine has no new public in-process ABI. Fatal process refusals have not been restructured into recoverable status and allocator-safe ownership. Do not advertise `cg4` as a reentrant library. CMake builds each component as a separately named target; native source and wire identities are retained across package consolidation.

Native graph limits include 512 live nodes, 4096 edges, 16 rule slots, 64 rules, 128 types, 1024 scoped entity names, 512 states/steps, 100000 match-work units and 128 precision bits; see [engine contract](../native/engine/CONTRACT.md). Native supports exact field and certified interval requests, not reference binary64 diagnostics or physical witness strategies. Logical work limits do not bound CPU, memory, timing or hostile input. The separately linked numerical checker shares GMP/json-c/OpenSSL and canonical serialization; positive claims are algorithmically checked, while held claims do not independently prove their refusal reason. POSIX store is single-writer, existing-directory, trusted input; it uses file fsync, atomic no-overwrite hard link and directory fsync. Power-loss, concurrent-writer, Windows and production storage assurance remain unestablished.
