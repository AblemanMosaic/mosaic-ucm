# UGK — Universal Governance Kernel: Agent Cold-Boot Skill

This file is a **current governed pedagogical projection**, not constitutional authority. It tells an
agent how to enter a UGK tree without substituting remembered prose for the active law, receipt chain,
or evidence courts. Truth remains in the cited governed sources.

## Cold boot: reconstruct before acting

0. Run `python -m ugk.cli orient --format json` (optionally `--template chatgpt`). Treat it as a zero-authority navigation projection: it composes current identity/frame, publication-standing boundary, environment posture, evidence topology, reliance guidance and lawful next moves without creating deployment state or choosing for the operator.
   For release-lineage work, obey its `release_tooling` routes. On r178, `tools/grbsa/r178_successor_continuity_gate.py` and `r178_proof_b_receipt*.py` are current; the r177-only freeze/receipt tools are historical replay surfaces and must not be treated as the current release gate.
1. Run `./verify_release.sh` (or `python verify_release.py` where appropriate). Treat refusal or
   `NOT_ESTABLISHED` as typed outcomes, never as invitations to route around the verifier.
2. Run `python -m ugk.cli constitution --format json` and `python -m ugk.cli status`.
3. Inspect the current modeled surface instead of guessing from filenames. Start from the routes emitted by `ugk orient`; common anchors include:
   - `ugk explain Orientation`
   - `ugk explain subsystem:kernel`
   - `ugk explain subsystem:joint-admission`
   - `ugk explain subsystem:legitimacy`
   - `ugk explain subsystem:headless-runner`
   - `ugk explain subsystem:orchestration`
   - `ugk explain EnvironmentProfile`
   - `ugk explain VerificationBundle`
   - `ugk explain subsystem:scale`
   - `ugk explain capability:KCap-5`
4. Read the typed navigation surfaces:
   - `IMPLEMENTATION_CODEX.md` — source-cited subsystem concepts.
   - `GLOSSARY.md` — generated term lookup; navigation, not law.
   - `INVARIANT_TAXONOMY.md` — every active invariant and gate.
   - `docs/CAPABILITY_REGISTER.md` — generated current subsystem/capability projection.
   - `docs/index.md` / `docs/DOCUMENT_REGISTRY.json` — documents typed as current projection,
     historical provenance, roadmap/proposal, derived projection, doctrine, or reference.
   - `ugk/codex/CODEX.md` — generated constitutional codex projection; do not hand-edit.
5. For the direct governed execution path, see `examples/governed/a1_example.py`.
6. For the cryptographic/file trust boundary, read `INTEGRITY_BASIS.md`.

## The three questions UGK governs

- **What may happen?** Receipt-before-effect, authority, admissibility, typed outcomes, effect class.
- **What may be relied upon?** Evidence, semantic standing, ESA/SRSA and Joint Admission (JAS).
- **What may legitimize reflexive change?** Theta control domains, ASR, ASRClosure, governed liveness,
  amendment and Era/Refounding boundaries.

## Execution environment and Scale Architecture (COMP-S-01)

Before a long/decomposable court, derive the execution profile instead of relying on remembered host behavior:

```bash
ugk environment --template chatgpt --format json
# or session-local bootstrap:
UGK_ENVIRONMENT_TEMPLATE=chatgpt python tools/verify_deep.py
```

A template is a **hint, not a fact**. `OBSERVED` facts outrank `OPERATOR_DECLARED`, which outrank
`TEMPLATE_HINT`; unknowns stay explicit. EnvironmentProfile and OrchestrationPolicy have authority,
standing and semantic effect `NONE`. The ChatGPT template deliberately leaves exact outer timeout and caller/child process custody unestablished; it therefore derives a conservative one-attempt invocation quantum and isolated verification subject. It does not rely on accidental background-process survival. Profiles may change concurrency, checkpoint frequency, leaf budget or provider choice, but never PASS/FAIL truth conditions, dependencies, required evidence or constitutional authority. Resource exhaustion is `HOLD_RESOURCE_ENVELOPE`. Resume requires the same plan and subject.

`tools/verify_deep.py` is the maintained decomposed runner; `tools/verify_deep_bundle.py` is the pure bundle consumer.
The POSIX `verify_deep.sh` is only a convenience wrapper. Completed terminal leaf evidence may survive an
execution-window boundary and be resumed without reinterpretation.

A useful route when a term is unfamiliar is always `ugk explain <term>`. Existing concept examples
include `effect-atomicity`, `ck-canon-float-ban`, and `rho-integration-posture`; current subsystem and
capability routes are model-derived rather than memorized here.

## Projection discipline (PED-S-02 / JAS-S-05)

README, SKILL, `ugk orient`, `ugk explain`, ESA/SRSA, the capability map, domain/pattern projections and the docs
index may **teach or describe** the system. They do not grant authority, create standing, or become a
parallel truth store. `ugk.projections` is constitutionally removable: core execution must remain valid
without it.

`scale` is deliberately **DORMANT_OPT_IN**. Its presence in the distribution is not activation. Its
internal scheduler evidence is not the canonical UGK authority chain. Any future activation must cross
a separately governed boundary back into ordinary UGK admission/receipts.

HeadlessRunner is an `ACTIVE_REFERENCE_INSTRUMENT`: use it to run scenarios, gates, sweeps and obtain
evidence, but never treat “the runner reported X” as authority by itself. CTR exposes coverage;
coverage visibility does not satisfy the covered obligation. ESR declares capabilities; registry
membership does not prove current deployment standing.

## Joint-admission and legitimacy boundaries

- GSOL/GOORRT semantic findings have zero direct admission/activation authority.
- ESA/SRSA are derived, defeasible projections. A lit axis/capability is **discoverable != authorized**.
- JAS product-law coverage is bounded to the declared/marked operation profile; do not globalize it to
  every legacy `execute()` path.
- For protected ASR classes, the existence of one independent sufficient route does not cleanse a
  simultaneous subject-controlled sufficient route.
- If exact ASR is required and infeasible, preserve `NOT_ESTABLISHED`; never replace it with a bounded
  pass.
- Refounding is not an `amendment_kind`; it is a separate record/ceremony exposing an Era boundary.

## Founding and fail-closed semantics

- `GOVERNOR_KEY_UNSET` means unfounded. Tier-2 application operations refuse with
  `GovernanceNotFounded`; that refusal is governance working.
- Founding is a Governor act: `ugk charter --pubkey <ed25519-hex>`. Never invent a key, hand-write
  genesis, copy another deployment's genesis, or use `--force` without explicit authority.
- Tier-1 universal/read surfaces may remain available under the sentinel where law permits them.

## Receipt discipline (NBER-1)

- Receipts are written **before effects**. Never reorder or “reconcile later”.
- Mutations flow through governed paths; do not directly mutate stores to bypass `kernel.execute()`.
- The canonical UGK receipt chain is the authoritative transition lineage. Do not create a parallel
  epistemic, legitimacy, scheduler or pedagogical ledger and silently give it equivalent standing.

## Observability is read-only

`ugk orient`, `ugk verify`, `ugk status`, `ugk posture`, `ugk health`, `ugk constitution`, `ugk explain`, and `ugk environment` are
observation/projection surfaces. `ugk orient` is specifically descriptive navigation: it does not plan, admit evidence, establish publication standing, or create a parallel state store. If observation mutates non-fixture state, report a defect.

## Conformance fixture

The dev fixture keypair in `ugk/conformance/_fixture.py` is deliberately public and attests nothing.
On an unfounded source tree the conformance suite may found an ephemeral fixture deployment and must
restore `genesis/` afterward. Residue is a defect.

## Grundnorm / constitutional-change discipline

Core protected files are not casual edit surfaces. A change moving `invariants_pin`, `LEGEND_HASH`,
`schema_pin`, or amendment head requires the corresponding governed constitutional path, evidence,
continuity proof and release synchronization. `ugk/ops.py` remains the deployer application-op surface.

## What not to do

- Never ship/commit `genesis/*PRIVKEY*` or `*.hex` private material.
- Never claim gate counts, invariant counts, release identity, publication standing or subsystem status from memory. Internal release identity is not external mint/publication standing; consult exact-byte provenance.
- Never treat a generated projection as authority because it is convenient or human-readable.
- Never treat refusal as a bug to route around.
- Never promote dormant/optional machinery merely because it is packaged or explainable.
