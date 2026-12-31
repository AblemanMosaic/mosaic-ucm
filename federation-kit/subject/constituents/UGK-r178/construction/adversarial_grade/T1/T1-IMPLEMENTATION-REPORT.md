# UGK r173-derived Turn 1 — Foundational Adversarial-Grade Hardening

## Disposition

`TURN 1 COMPLETE / UNMINTED SUCCESSOR CANDIDATE / CLAIM NOT_ESTABLISHED`

Turn 1 realizes the C0-authorized foundational hardening lane without minting r174 or UGK v0.2.0. The r173 constitutional frame is stationary: `invariants.py`, schema and LEGEND are not changed. Existing r173 conformance remains the inherited baseline; Turn-1 courts are additive construction evidence until a successor release is separately authorized.

## Material finding closed

r173 committed `crypto_profile` into `manifest_hash` in memory but `DeploymentManifest.to_dict()` omitted the field. Therefore `write_charter_artifacts()` could persist a manifest that no longer contained the committed declaration, and a subsequent load defaulted back to reference. Turn 1 repairs the serialization path while preserving the absent-profile legacy shape. The existing `crypto_profile_gate` now proves present-profile write/load/hash round-trip.

## Foundational realizations

- `ugk/assurance/crypto_provider.py`: observes the actual current signer identity and exact r173 reference-backend source digest; detects same-name substitution; refuses hardened/external declarations while UGK signing call sites still use the reference backend.
- `ugk/assurance/canonical_input.py`: strict JSON ingress refusing duplicate keys, NFC-colliding keys, non-UTF-8/BOM, floats/non-finite values, oversized JSON integers and invalid Unicode before CK canonicalization.
- `ugk/assurance/authority_origin.py`: explicit anti-laundering helper for user, engine, environment and copied-evidence context origins; detects/strips top-level governance-looking routing keys without recursively destroying domain data.
- `tools/adversarial/turn1_foundational_court.py`: crypto, canonicalization and authority-poisoning courts, including a behavioral kernel probe proving poison values inside ordinary parameters cannot synthesize body authority/warrant/intent.
- `tools/adversarial/model_realization_sync.py` + `PROTECTED-SURFACE-REGISTRY.json`: machine-verifiable bidirectional C0-model ↔ realization mapping with exact protected-surface hashes.

## Evidence disposition

- C0 inherited self-check: PASS.
- Turn-1 focused court: PASS.
- Model-realization sync: PASS.
- Canonical determinism stress: PASS across eight PYTHONHASHSEED lanes on CPython 3.13.5; one vector digest.
- Canonical UGK `verify_release.py`: 121/121 PASS.
- Adversarial-grade claim: **NOT_ESTABLISHED** because hardened/external signer integration, environment evidence, exhaustive execution-bypass closure, release-enforced synchronization, independent adversarial court and cross-interpreter recurrence remain open.

## Frame / release boundary

This is not a release mint. `RELEASE.txt` intentionally remains the r173 baseline record. Turn 1 changes two inherited realization/verification files (`ugk/charter.py`, `ugk/conformance/crypto_profile_gate.py`) and adds the assurance/construction/tooling surfaces listed above. No law/schema/legend move is required because the persistence repair and reference-capability truth boundary realize the already-declared CRYPTO-S-01 claim rather than enlarging it.
