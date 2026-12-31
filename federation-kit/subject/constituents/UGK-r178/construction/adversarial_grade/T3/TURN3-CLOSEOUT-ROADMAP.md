# Roadmap after Turn 3

Current assurance claim: **NOT_ESTABLISHED**.

## External closure prerequisites before a v0.2.0 adversarial-grade mint

1. Run `tools/adversarial/RUN_SECOND_INTERPRETER_REPLAY.sh` with CPython 3.12 on an independent host against the **exact emitted Turn 3 archive** and finalize the matrix with the builder CPython 3.13 lane.
2. Supply independently produced environment evidence for all required dimensions, signed by a verifier key explicitly admitted for that deployment. Builder-authored fixture evidence has zero production standing.
3. Integrate and verify an actual hardened/external signing provider and key-custody boundary if the release is intended to claim adversarial-grade crypto. The current reference signer cannot satisfy that requirement.

## Turn 4 — release closure / mint

Turn 4 is a release court, not permission to paper over missing evidence. It may mint v0.2.0 only if the Governor explicitly authorizes the mint and the required adversarial-grade predicates are actually established. Otherwise it must emit a bounded successor or refuse the adversarial-grade release claim.
