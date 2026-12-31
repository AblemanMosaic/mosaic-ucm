# Mosaic Semantic-Computational Optimization Atlas
## Batch E R001 — consolidated research workbench

**Standing: HOST_BOUNDED_COMPARATIVE_QUALIFICATION_PASS / INFORMATION_ONLY.** No execution admission, deployment, persistent verified reuse, or release authority.

Open `Atlas.html` for the offline dark-mode browser. It is a derived metadata and results view, not the native legend decoder. Use `tools/atlas.py` for root-bound retrieval, declaration screening, recipe composition, and qualification. The sole active legend is `legend/v4/records.mleg`; all prior generations are preserved in the exact nested D→C→B→A archives. Six active comparison representations were generated, verified and rebuilt, but the other five are regenerable rather than shipped. `evidence/parsimony.json` retains their hashes and byte counts.

## Reproduce in disposable local storage

Python 3.12+ recommended; qualified on Python 3.13.5 Linux. The following exact external archives are required as appropriate; their identities are in `evidence/inputs.json`. Native dependencies must already be available. No installation, network access or upstream writes occur.

- `semcrys-core-main.zip` for search, rank, screen, compose, show, verify, feedback.
- `Mosaic_CGRE_0.2.0a1_Integration_Source_R001.zip`, `mosaic-ucm-main.zip`, `Mosaic_CGRE_M5_R001.zip` additionally for hybrid ranking, qualification and custody.
- Optional operator kit for CMBA custody: `MEC-Batch-F-Runtimes-linux-x86_64(1).zip` (exact kit SHA-256 in `src/custody.py`). Only the exact pinned CMBA wheel is read from the kit; no private runtime is redistributed here.

Run commands in a fresh process with `-B`. Replace example locations with your local paths. Output directories/files must not already exist. Do not write new outputs inside this sealed archive.

```powershell
python -B VERIFY.py
python -B -m unittest discover -s tests -v
python -B tools/atlas.py discover
python -B tools/atlas.py search --inputs C:\approved\archives --query "observation invalidation" --kind MOTIF
python -B tools/atlas.py rank --inputs C:\approved\archives --query "incremental neighborhood maintenance" --method BM25_BINARY --budget 8
python -B tools/atlas.py show --inputs C:\approved\archives --kind MOTIF --key O054
python -B tools/atlas.py screen --inputs C:\approved\archives --key O054 --context data/screen-example.json
python -B tools/atlas.py compose --inputs C:\approved\archives --key D.REC04 --context data/compose-example.json
python -B tools/atlas.py related --inputs C:\approved\archives --kind RECIPE --key D.REC04
python -B tools/atlas.py verify --inputs C:\approved\archives
python -B tools/atlas.py qualify --inputs C:\approved\archives --output C:\research\atlas-e-new-run
python -B tools/atlas.py feedback --inputs C:\approved\archives --output C:\research\atlas-e-rebuild
python -B tools/atlas.py custody --inputs C:\approved\archives --output C:\research\atlas-e-custody.json
```

The `feedback` command rebuilds the shipped legend from the frozen evidence only, not arbitrary replacement measurements. A new `qualify` run does not automatically promote records or modify the legend. Add `--kit` to custody for the optional native CMBA structural binding. `--version v3` accesses the exact predecessor. No command dispatches arbitrary recipe code.

Read `docs/CONTRACT.md`, `docs/RESULTS.md`, `docs/PARSIMONY.md`, `receiver/HANDOFF.md` and `evidence/ACCEPTANCE.json`. Earlier A–D individual workbenches remain independently usable; the consolidated CLI is the recommended investigation entry point, not a replacement for their immutable source/evidence.
