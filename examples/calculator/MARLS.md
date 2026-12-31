# Mosaic Application Receiving and Loading Standard | MARLS-01


**First user outcome** — Select Calculator in Mission Control or Headless and see exactly which package was received, what evidence supports it, which operation is available and what still prevents it from running. The same offer must remain inspectable when a loader is missing.

## 1. Send one operation for one edition

Use offer.json as a complete wire example. Supply the offer as UTF-8 JSON without BOM, up to 65,536 bytes. Hash the original bytes with SHA-256, including whitespace. Changing them produces a different offer. Reject unknown keys, duplicate keys, unknown versions and malformed input. No commands, paths, credentials or approvals.

| Required field | Meaning |
|---|---|
| schema | mosaic.receiving.offer.v1 |
| application, component, edition | Stable application ID, bounded component and immutable edition label |
| profile, abi, operation | Platform profile, calling convention or contract ID, and one offered action |
| requested, dependencies | Unique ID arrays, each 0–64. Explicitly list effects and service dependencies. Empty means none declared. |
| artifacts | Map of 1–64 distinct role IDs to lowercase 64-hex SHA-256. Require product. Include every required sidecar, source, model, tests, build and recovery evidence available. |

IDs match [A-Za-z0-9][A-Za-z0-9_.-]{0,127}. A dependency ID must resolve to the exact implementation and edition in the receiver's trusted inventory before use. If extra platform information is needed, bind its reviewed record under an artifact role such as boundary or manifest. Treat all sender declarations as claims. Keep user data and settings outside the package.

## 2. Receive without execution

1. Lint untrusted input. SHAPE_ONLY means syntactically usable. Do not import package code, follow paths supplied in a package, extract archives or invoke installers.
2. Independently resolve the offer and role digests from approved custody. Reject missing, substituted or conflicting bytes. A receiver must preserve both editions on an identity collision and hold selection for resolution. The local pilot uses a fixed catalog as a stand-in for approved custody. Its SHA-256 is 26bc5ca062484f6f310d2e046e920721af6044a217bc1fc9496e24c1496987ca.
3. Return mosaic.receiving.observation.v1 with the offer, offer and catalog digests, subject, receipt, classification, observed_effects, allowed_effects, loading, dispatches and next_action. BYTES_MATCH covers byte equality only. Null means unknown. Empty lists mean verified empty sets. Refusals return REFUSED with a reason and HOLD. No receipt here constitutes admission.
4. Runtime joins the observation by offer digest to independent class, standing, provider and authority records. Include the relevant evidence revision, time, session, provider generation and gaps. Invalidate dependent conclusions on change. Desktop and Headless must agree at the same revision.

## 3. Class and evidence

Apply the existing classification policy and mosaicos.application-class-projection.v1 per edition and component. Keep the current supported class, target, evidence references, verification limits, disputed claims and next missing fact visible. The receiving checker itself reports UNASSESSED_BY_INTAKE.

- Class 4, Binary Only, requires an identified binary with no established corresponding source in the reviewed inventory.
- Class 3, Source Available, requires verified source correspondence.
- Class 2, Constitutionally Modeled, adds an applicable AMCAS constitution and validated CCO coverage of the subject, relations and realization.
- Class 1, Constitutionally Generative, adds a represented Hypercompiler realization, identified compiler inputs, successful reconstruction and independent correspondence to these bytes or the declared scope. Record law, model, residuals, generator, toolchain, target, reconstruction output and independent oracle with limits. Account for handwritten glue and external dependencies.

Missing or contradictory identity gives Unassessed. Preserve supported lower evidence when a higher claim fails. A successful build, a matching test corpus or a native executable alone cannot promote an application. Class confers no rights.

## 4. Resolve a loader by profile

| Profile | Owner and required checks |
|---|---|
| win64.process | Runtime executor checks architecture, exact image and sidecars, operation-specific arguments, state paths, containment, time, memory, disk, concurrency, effect and recovery limits. |
| win64.plugin | Selected compatible host checks architecture, ABI, exports, imports, callbacks, lifetime and isolation. A DLL may execute during loading. Hold before mapping if any check is missing. |
| android.package | Home resolves Android package, version, signer lineage, splits, profile and exported activity through platform services. Installation remains a distinct platform action. |
| wasm.module | A selected host verifies module format, features, import and export types, permitted capabilities, memory, fuel or time and interruption. Hold before instantiation, including start functions. |

Resolve from trusted service state. Never fall back to a different profile because a file opens. Distinguish NO_HANDLER, INCOMPATIBLE_ABI, MISSING_DEPENDENCY, STALE_EDITION, AUTHORITY_UNKNOWN and DENIED. Keep ordinary lower-class software eligible for review and independently permitted operations.

## 5. Loading and recovery contract for Runtime

Use the existing P/PPI request and UCM executor. The following fields map onto existing records. Do not create parallel admission or spending ledgers.

- **Plan** binds request ID, intent digest, offer digest, exact resolved dependency set, operation, input digest, target instance, expected revision, session, provider generation, requested effects, limits and rollback target. The broker supplies actor identity. Show witnessed and currently allowed effects separately. Planning is inert.
- **Admit and use** requires the current service decision reference, jurisdiction, scope, validity, revocation and remaining budget. Enforce at the executor. Verify the same immutable bytes through actual use, including sidecars and loader. Recheck selections and instance identity. Missing guarantees hold execution. Persist the existing one-use reservation before launch where required.
- **Observe** links the request to actual host identity, generation, process birth or backend equivalent, effect, output digests, terminal, receipt and independent observations when available. Approval alone never implies launch.
- **Recover** reads the original request ID and digest. Same request returns the existing state. Changed intent conflicts. An uncertain effect remains held without redispatch or release. Reconcile through the owner journal. Undo requires separate applicable authority and restores a known compatible selection without erasing history or refunding usage.

## Replay from Chads

    python -B MARLS-01/receive.py inspect calculator
    python -B MARLS-01/receive.py inspect game
    python -B MARLS-01/check.py
    cmd /d /c "python -B MARLS-01/receive.py lint < MARLS-01\examples\home.json"

Use the last command with your own offer for shape checking. Keep the original byte stream. Inspect accepts only calculator, game, steward, home and wasm. Results record cold-repeat equality and refusal controls. Response hashes exclude the final line ending. Missing local files or drift should fail. Never update the catalog to bypass a mismatch.

The reference implementation ends after offline receipt. It does not authenticate publishers, validate platform binaries, attest reconstruction, verify installed state, acquire permissions or implement the live loader. Runtime's first integration test is agreement on Calculator with loading held until the current executor can independently justify a different result.