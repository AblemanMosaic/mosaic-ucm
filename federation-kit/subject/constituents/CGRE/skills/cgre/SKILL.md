---
name: cgre
description: Operate unified Mosaic CGRE 0.3.0a1 through its discoverable reference/native CLI, cognitive API, process ABI and versioned JSON IR to validate relational models, compile, plan, evaluate, execute, replay, analyze bounded nets or resume verified checkpoints. Use when working with CGRE requests or receipts; do not use it as an authority provider, general theorem prover, or effect executor.
---

# CGRE operator skill

## Orient

1. Confirm installation with `cgre discover --json`. Read `cgre describe OP --json` for the target operation. Resolve every named schema with `cgre schema NAME --json`. These are authoritative machine contracts for the installed version.
2. Establish the actual model, goal, resource limits and requested claim. If absent, ask for or construct an explicitly labeled standalone candidate; do not silently convert a native receiver subject. Preserve external pins and separate them from roots computed locally.
3. Pass explicit UTF-8 JSON files or `--input -` via stdin. Do not interpolate untrusted model strings into shell commands. Read exactly one JSON response. Exit 0 = PASS, 2 = REFUSED, 3 = HELD. Check the operation-specific inner result (including `complete`, `termination`, `standing`, or certificate standing), even on exit 0.

## Choose the realization and workflow

`cgre realizations` lists all profiles. Use `cgre native contract --contract cli` and `--contract r5-operations` for native pins and operation contracts. Native execution is explicit (not a fallback); operator supplies binary SHA and expected subject roots. Native returns raw canonical records, exit 0 means a serialized result, exit 2 is transport refusal. Native SDK `mosaic_cgre.native_runtime.invoke` raises on failed transport. Preserve and interpret inner holds. Reference envelope exit conventions above apply only to reference operations. See `docs/NATIVE_API.md`.


- **Relational computation:** `validate` → `compile` → `lower` with explicit guards → `plan` or `opt-plan` → `execute` with plan AND matches → `replay`/`verify` with exact request, occurrence and separately expected roots → `evidence`. `compile` is not executable lowering. `check-plan` checks only the proposal envelope and ceiling.
- **Topology:** `topology`/`opt-topology` explores the witnessed graph. Inspect cutoffs and held candidates. `reachability-patch` updates reachability only over a fixed roster with supplied edges; it does not prove those edges admitted.
- **Mathematics:** `evaluate` and `verify-numeric` use bound expression identities and explicit strategy/precision. EXACT and ENCLOSURE are distinct; DIAGNOSTIC_ONLY supports no exact decision; HELD is unresolved.
- **Bounded nets:** `net-compile`, `net-analyze`, `net-witness`; `app-run` executes named shipped fixtures. Compare complete reachable markings and labeled transitions with the integer oracle. The separate goal-marker rule is an observation, not a domain firing.
- **Continuity:** `checkpoint-prepare` from a verified occurrence, `checkpoint-check` against a separately pinned root, `checkpoint-resume` with explicit suffix actions. Preserve receipt prefix and already consumed logical work. A checkpoint does not contain current-use permission.
- **Adaptation:** `explain` previews; `propose` emits a held revision proposal. No operation applies a ceiling revision. Do not attempt production recovery, storage migration or external effects.
- **Optional integrations:** `receiver-*`, `binding-*`, `semantic-*` expose scoped exchange, structural binding and representation checks. Only the operator configures exact native dependencies. Native bindings are not certificates of truth; never bypass a HELD integration.

- **Native witnessed computation:** author using reference validate/compile/lower; run native plan/search/topology, execute, replay, `numeric-check` or `composite-verify`. Use specialized variants only under their declared profile; `search-repeat` shares preparation, not result cache. `checkpoint-prepare` / `checkpoint-resume` are semantic; `store-put/get/resume` use an existing operator-controlled POSIX directory with external pins.
- **Research optimization:** `cgre optimize discover`; local plan/lower/direct are fixed-profile; stage execution requires separately supplied `CGRE_STAGE_DIR`. Replay external RSC selection only with exact evidence and receiver pins. Do not mint successor knowledge automatically.

## Verify and report

Report model/executable roots, operation standing, termination, bounded coverage, receipt head and occurrence root if present; distinguish locally generated pins from external anchors. For numerical claims report certificate standing and precision. Preserve refusals and holds. Avoid unsupported statements about native authorization, performance, completeness, mathematical novelty or real-world safety.

For a fully runnable example and exact request composition, see [workflows](references/WORKFLOWS.md). For repository maintenance, consult `AGENTS.md`, `docs/QUALIFICATION.md`, and the current release checklist. No special connector, cloud access or hidden service is required for standalone operation.
