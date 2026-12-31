# Turn 5 — Hardened Signer and Governed Verifier-Admission Realization

Status: **implementation candidate; adversarial-grade aggregate claim NOT ESTABLISHED**.
Baseline: exact Turn-4 carry-forward / Turn-3 bytes (`538d53b32bbb2edbb6e7069318fad9b17d6678b876739504ec679d9943c307c7`).

## 1. Hardened provider routing

`ugk.crypto` is now the production Ed25519 provider facade. The historical bundled
`ugk.vendor.ed25519` remains the zero-dependency reference default. A deployment can instead
commit an exact `cryptography.ed25519` hardened profile containing provider version and a
fingerprint derived from the Ed25519 wrapper, compiled native binding and OpenSSL version.
Provider mismatch, absence or unsupported capability refuses; there is no implicit downgrade to
reference signing.

Production signing surfaces in authority graph, freshness, Governor, policy, CSH and CLI key
paths now resolve through the facade. Conformance/vector fixtures may still directly exercise
the reference implementation as a known test primitive.

The focused court proves an active hardened deployment can sign and verify while the reference
`sign()` function is deliberately disabled, and proves a fingerprint substitution refuses.
The builder observation is `cryptography 46.0.4` over OpenSSL 3.5.5. This establishes the routed
hardened-provider realization, **not** key custody or host confinement.

## 2. Governed environment-verifier admission

Turn 3 required a detached verifier signature but still let assessment callers supply a trusted
key set. Turn 4 correctly ruled that this was insufficient for final mint authority.

Turn 5 adds content-addressed environment-verifier admission records and commits them inside the
`DeploymentManifest` when present. They therefore change and are protected by `manifest_hash`,
survive charter persistence, and are carried by the existing deployment identity machinery.
Environment assessment can now derive trusted verifier keys from a hash-valid manifest.

The historical `trusted_verifier_pubkeys=` argument is retained for fixture compatibility, but
its result has `governed_verifier_admission=false`, a zero-mint standing marker, and can never
set `adversarial_grade_eligible=true`.

## 3. Operator surface

`ugk charter` gains:

- `--crypto-provider reference|hardened`
- `--crypto-key-id ID`
- repeatable `--environment-verifier ID=PUBKEY`

The hardened option refuses if the optional native provider cannot be exactly bound.

## 4. Constitutional/frame posture

This turn realizes existing C0 adversarial-profile obligations without modifying
`ugk/invariants.py`, receipt schema, LEGEND or the amendment ledger. It is therefore treated as
frame-stationary construction-lane realization. `RELEASE.txt` remains the r173/v0.1.0 baseline;
no r174 or v0.2.0 mint is claimed.

## 5. Remaining boundary

The Turn-3 recurrence proof is stale for these new bytes. Turn 6 must bind independent production
environment evidence and CPython 3.12/3.13 recurrence to the **exact emitted Turn-5 archive**.
Only then may the final mint court consider an adversarial-grade release claim.
