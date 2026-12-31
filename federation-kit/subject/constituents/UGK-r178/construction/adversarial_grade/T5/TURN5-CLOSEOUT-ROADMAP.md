# Turn 5 closeout / Turn 6 release-closure roadmap

Turn 5 realizes the two authority foundations left open by the Turn 4 release court:

1. **Hardened signer routing.** Production signing paths now route through `ugk.crypto`.
   The optional `cryptography.ed25519` deployment profile binds exact provider version and
   implementation fingerprint and refuses mismatch/unavailability without reference fallback.
2. **Governed verifier admission.** Independent environment-verifier standing is derived from
   content-addressed admission records committed inside `DeploymentManifest.manifest_hash`.
   Caller-supplied trust sets remain compatibility/test inputs with zero final-mint standing.

The aggregate adversarial-grade claim remains `NOT_ESTABLISHED`. Changing realization bytes in
Turn 5 invalidates the previously closed Turn-3 cross-interpreter recurrence evidence by design.

## Turn 6

Turn 6 is the final evidence/mint court:

- package the exact Turn-5 bytes and bind all evidence to that archive SHA-256;
- obtain independent signed evidence for process isolation, signer key custody, filesystem
  boundary, runtime identity, and network boundary from a verifier admitted through the
  deployment manifest;
- rerun the exact archive under CPython 3.12 and CPython 3.13 and require identical recurrence
  probe digests;
- rerun the full adversarial, synchronization, release-certification, and archive-custody battery;
- intersect the complete C0 invariant set, not merely the five-field runtime summary;
- mint v0.2.0 / successor release only if every required predicate is established **and** an
  explicit Governor mint authorization is present. Otherwise refuse the mint and retain the
  bounded verified candidate.
