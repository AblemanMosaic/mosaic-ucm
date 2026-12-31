# Persistent local integration handoff (MCCT 0.11.0a1)

This is a non-activating receiver proposal. Prefer Linux x86-64 or x86-64 WSL2. Local execution has NOT_RUN standing until the operator supplies a fresh local receipt. No private dependencies may be redistributed without authority. The core and private evidence/history archives must remain separate. Do not run archived executable files. Keep the current MosaiCOS and donor trees intact; make any later authorized integration in a separate versioned worktree.

## R0–R2: establish the local baseline

Copy the four final release files (both ZIPs and their SHA-256 sidecars) into a local release directory accessible from WSL. In a Linux shell, replace `/path/to/releases` below with the actual directory. Use a new working directory; do not extract over an existing checkout.

```sh
set -eu
cd /path/to/releases
sha256sum -c MCCT-0.11.0a1-CORE-SYSTEM.zip.sha256
sha256sum -c MCCT-0.11.0a1-EVIDENCE-AND-HISTORY.zip.sha256
RELEASES="$PWD"
HISTORY="$RELEASES/MCCT-0.11.0a1-EVIDENCE-AND-HISTORY.zip"
ROOT_LOCAL="$HOME/mcct-0.11.0a1-local"
mkdir "$ROOT_LOCAL"
unzip "$RELEASES/MCCT-0.11.0a1-CORE-SYSTEM.zip" -d "$ROOT_LOCAL"
cd "$ROOT_LOCAL/MCCT-CORE-0.11.0a1"
python3 -B VERIFY.py
python3 -B tools/mcct.py substrate3-preflight
python3 -B tools/mcct.py substrate3-inventory
python3 -B tools/mcct.py substrate3-plan
python3 -B tools/recover-local-lineage.py --history "$HISTORY" \
  --sha256 "$(cut -d' ' -f1 "$HISTORY.sha256")" \
  --out "$ROOT_LOCAL/recovered"
PRIVATE="$ROOT_LOCAL/recovered/MCCT-BATCH-A-R001-PRIVATE-INPUTS.zip"
PARENT="$ROOT_LOCAL/recovered/MCCT-0.10.0a1-EVIDENCE-AND-HISTORY.zip"
```

Prepare Python >=3.10, jsonschema and GNU objdump on the host; unzip is used in this example. Preflight is a read-only prerequisite check, not proof of compatibility or complete dependency closure. Other inherited research lanes can require their own tooling. Nothing auto-installs. The recovery tool verifies the outer history manifest, ten nested historical archive pins and exact named inputs; it never executes them. Sidecars detect drift relative to the supplied expected digest, not independent provenance/authenticity.

After reviewing the source, explicitly authorize the **fresh disposable fixture campaign**, not production effects:

```sh
python3 -B -m unittest discover -s tests -q
python3 -B tools/replay-substrate3.py --private "$PRIVATE" \
  --parent-history "$PARENT" --work "$ROOT_LOCAL/replay-work" \
  --out "$ROOT_LOCAL/replay-out" --authorize-fixture-execution
python3 -B tools/verify-substrate3-evidence.py "$ROOT_LOCAL/replay-out" \
  --private "$PRIVATE" --parent-history "$PARENT" \
  --work "$ROOT_LOCAL/passive-work"
```

Use new paths for each replay; keep source tree clean. Expected deterministic summary: 43 cases, 41 compute callbacks, 33 candidate selections, 4 baseline selections, 4 selection refusals, 36 publications, 1 publication refusal, 730 native calls plus 41 evidence folds, 84 UGK fixture checkpoints and 164 receipts. Verify the compact self-hosted compiler and six predecessor executable hashes. Compare the deterministic summary against sealed history `ss3/clean-out/summary.json`; compare UGK receipt bodies and linkage independently, not receipt timestamps or occurrence roots. If anything diverges, hold integration and preserve the local raw outputs. No local acceptance claimed here.

## R3–R6: actual MosaiCOS integration

R3. Inventory the current local source and toolchain revisions of MosaiCOS, UCM, CGRE, UGK, Jnana and SemCrys. Bind exact source and capability identities. If local versions differ from the recovered donor pins, create an explicit successor correspondence campaign; never silently substitute them. The supplied integration profile is x86-64 Linux, not a Pi/ARM runtime.

R4. Register MCCT as a proposed realization provider with the existing RSC jurisdiction. Start in observation only; then a shadow fixture with a bounded pure computational capability. Retain its original GCC/Clang/native realization, source, ABI, inputs, output contract, failure semantics, effects/capability and custody. Compare the new HLIR candidate against those exact artifacts. Record unsupported features as holds. Do not activate the candidate or substitute the original runtime.

R5. Bind the receiver-specific evidence using actual CMBA and THR interfaces, request the external CCP current-use decision and independent review. The local evidence fold is not a substitute for these. Resolve the MCIR/CEIR source closure and admission dependency before claiming canonical representation. Preserve Pippi's actual external gate. Passing AMCAS compilation or RSC selection never grants production effects.

R6. Only following external approval and explicit operator authority, attempt one bounded active replacement with real UGK capability/effect enforcement. Pin the previous realization and deployment state for rollback; rehearse rollback in a disposable environment first. Preserve all original receipts and history. No automatic upgrades or active changes are provided by this delivery.

For machine-facing handoff see `spec/substrate3-local-receiver.json`. This document and the CLI plan specify next actions; they do not establish a qualified live receiver.
