# UGK adversarial-grade Turn 3 implementation report

Status: **Turn 3 successor candidate, unminted**. Adversarial-grade claim: **NOT_ESTABLISHED**.

## 1. ESA / ESR semantic namespace closure

The prior CGP use of ESA for "Evidence Specification Architecture" collided with the broader and already-present UGK/SRSA use of ESA for **Epistemic Situational Awareness**. Turn 3 reserves ESA for the epistemic property and renames the registry to **ESR — Evidence Specification Registry**.

Canonical runtime registry identity is now `ugk.cgp.esr` / `CGP-ESR-*`. Historical `ugk.cgp.esa`, `CGP-ESA-*`, and bare historical capability IDs resolve deterministically to ESR but do not form a second canonical namespace. `ugk.core.esa`, `ESA-S-01`, `esa_selfcheck_gate`, and the SRSA ESA axis remain epistemic and retain identity.

## 2. External environment evidence anti-laundering

Turn 2 distinguished `observed` from `verified_external` but did not require the latter to prove an external verifier origin. Turn 3 closes that gap:

- `verified_external` records require a valid detached Ed25519 attestation over the exact evidence body;
- the verifier public key is inside the signed body;
- a valid signature alone has no assurance standing;
- `assess_environment_bundle()` counts an external dimension only when the verifier public key is in an explicit admitted/trusted verifier set;
- stale subject binding, record tamper, signature tamper, and copied evidence refuse.

No production verifier key is embedded in this candidate. Fixture keys in the court prove semantics only and have **zero production standing**.

## 3. Attack court

The Turn 3 court composes and adversarially probes:

- signer substitution / declared-capability downgrade resistance;
- strict canonical-input ambiguity refusal;
- authority/context anti-laundering;
- ESA/ESR namespace collision and historical alias resolution;
- environment-evidence label/signature/trust laundering;
- shipped-Python effect routing plus synthetic adapter bypass injection;
- protected-surface, evidence-verifier, and release-sync tamper;
- deterministic tree-custody mismatch detection;
- recurrence-vector determinism readiness.

## 4. Cross-interpreter recurrence

A bounded exact-archive recurrence harness is included. Lane receipts bind their deterministic vector to the SHA-256 of the emitted archive. The matrix requires the builder **CPython 3.13/Linux** lane plus an independently executed **CPython 3.12** lane over the exact same archive bytes. The second lane is host-portable (Windows/Linux/macOS where the archive can run); its purpose is independent interpreter recurrence, and its host identity is recorded in the lane receipt. The present builder has only CPython 3.13.5, so Turn 3 can emit one exact-archive lane and a portable replay kit for CPython 3.12, but may not claim the matrix complete.

Earlier CGSOS EPUB-R1A 3.12 evidence is methodology prior art only and is explicitly non-substitutable for UGK bytes.

## 5. Claim ceiling

Turn 3 does not establish:

- adversarial-grade signer/key-custody capability (runtime signer remains the r173 reference backend);
- independently admitted environment-verifier evidence for this deployment;
- the required CPython 3.12 exact-archive recurrence lane;
- OS/CPython/opaque `effect()` internals already classified outside UGK's closure.

Therefore the aggregate adversarial-grade disposition remains **NOT_ESTABLISHED**.
