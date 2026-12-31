# Turn 7 / r175 Corrective Constitutional Release

This lane corrects release-procedure synchronization defects found by independent review of r174/v0.2.0. It is frame-stationary: constitutional law, receipt schema, LEGEND, invariant registry, amendment ledger, and generated constitutional CODEX remain unchanged.

## Load-bearing corrections

- Removed the stray top-level `--check/` directory and made `codex_gen.py --check` a real read-only operation with fail-closed argparse handling.
- Replaced release hygiene denylisting with a closed-world top-level allowlist enforced before and after packaging.
- Exact-bound `RELEASE.txt` to the sole runnable mint tool, the mint-provenance emitter, and release-tree policy by SHA-256.
- Canonical mint stages sealed bytes privately, runs archive hygiene/admissibility, emits deterministic external exact-byte provenance, then atomically publishes archive and receipt filenames.
- Incorporated the previously external Turn-4 refusal evidence with an explicit historical-disposition record that denies retroactive embedding.
- Removed stale hard-coded gate counts from declared live docs and added a gate preventing recurrence.
- Corrected v0.2.x shim lifecycle wording, shipped the full Apache-2.0 license, marked the r134 G6 roadmap historical, suppressed raw BrokenPipe tracebacks, isolated/cleaned CLI smoke state, and bound runtime identity into release-verifier logs.

## Claim

r175 preserves the r174 adversarial-profile subject separation. These corrections strengthen release custody and publication synchronization; they do not globalize deployment standing.
## Closeout defects caught by the r175 suite

- `genesis_path_gate` previously removed the caller's `UGK_GENESIS_DIR` from the shared batch environment while testing default fallback. The gate now restores the outer environment exactly, so later gates cannot be redirected into repo-local `genesis/`.
- `INVARIANT_TAXONOMY.json/.md` were structurally correct but their `last_verified_release` stamps had aged beyond the taxonomy gate's two-release freshness ceiling. All 88 entries were re-verified and stamped `r175`; no invariant classification or law content changed.
- The maintained CGProj Phase-2 removability gate no longer presents its historical fixed `78 gates` label; it names the live gate surface dynamically in documentation/output.
## Canonical-mint closeout finding

The first `mint_release.sh --verify-deterministic` attempt correctly refused before publication because `release_tree_admissibility.py` did not classify GNU tar's canonical structural root member `.` and raised `IndexError`. r175 fixes the parser to ignore only that empty/root structural member while preserving absolute/traversal and closed-world top-level refusal. The canonical tar recipe was not weakened or altered. This defect was found by the new canonical mint path itself and is included in the final protected-surface synchronization.
## Canonical-mint non-contamination closeout

The first publication attempt after deterministic verification correctly refused because Python helper execution during the mint probe had created `tools/release/__pycache__`. r175 now exports `PYTHONDONTWRITEBYTECODE=1` from the canonical mint process itself, making all child Python checks/provenance emitters observational over the worktree. The failed attempt published no archive. The updated mint script is re-bound by exact SHA-256 in `RELEASE.txt` and the protected-surface registry.
## Direct-continuity closeout finding

The first exact-byte r174→r175 Proof Model B attempt passed B1, B2 (9/9), and B3 but correctly refused B4 because `ugk/conformance/genesis_path_gate.py` had changed during the full-suite contamination repair and was protected in the Turn-7 registry but omitted from the r174→r175 `verification_surface` declaration. The first packaged candidate is therefore disqualified. r175 adds that exact gate to the declared continuity surface, rebinds synchronization, and requires a fresh canonical mint before continuity is retried. No B4 scope broadening beyond the actually changed verification surface is authorized.

