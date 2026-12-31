# Bundled Computational Ultra Legend and ACLab — packaging R002

**Standing: INFORMATION_ONLY. Authority effect: NONE.** This is a packaging-only successor to MCCT 0.11.0a1 SS3 R001. The compiler and its original execution/dependency contracts are unchanged. This addition does not register an admitted optimizer or automatically apply Legend recipes.

## Contents

- `companions/archives/Mosaic_Semantic_Computational_Optimization_Atlas_E_R001.zip`: the complete exact Atlas E release, including the active v4 seekable Computational Ultra Legend, all 803 typed records, 54 motifs, obligation contracts, offline browser, original retrieval/qualification tools, original evidence and its embedded D→C→B→A history. The upstream standing includes zero admission references. The archive itself has no top-level LICENSE; public redistribution is held.
- `companions/archives/Mosaic_ACLab_0.5.0a1_Core_Source.zip`: the exact ACLab source release, its original Apache-2.0 LICENSE, machine-readable contracts and tools. ACLab's own Atlas and CGRE pins match the bundled Atlas and MCCT's original CGRE donor, respectively. This does not constitute a complete licensing review. ACLab's separate evidence ZIP is not included.
- `spec/research-companions-lock.json`: exact archive pins, legend roots, record counts, upstream dependency requirements and explicit research-only standing. Separate from `spec/dependency-lock.json` so the historical SS3 runtime and qualification contracts are unchanged.

These archives are bundled once, without a second expanded copy inside the sealed core, to retain exact upstream archive identity. The original Atlas archive already contains its own nested predecessor history. No MCCT private inputs or history archive are newly included.

## Local use

From the extracted MCCT core:

```sh
python -B VERIFY.py
python -B tools/research-companions.py verify
python -B tools/research-companions.py extract --out ../mcct-research-companions
```

The last command validates both exact archives and their manifests before extracting into a new location outside the sealed core. Open `../mcct-research-companions/Semantic_Computational_Optimization_Atlas_E_R001/Atlas.html` for the offline browser, or run the Atlas's own CLI from its extracted directory:

```sh
python -B VERIFY.py
python -B tools/atlas.py discover
python -B tools/atlas.py verify --inputs /path/to/exact/donor/archives
python -B tools/atlas.py search --inputs /path/to/exact/donor/archives --query 'observation invalidation' --kind MOTIF
```

Native Legend retrieval requires the exact `semcrys-core-main.zip` pin recorded in the lock and recoverable from the original MCCT private inputs. Atlas full qualification additionally needs its separately pinned older CGRE integration archive, CGRE M5, and UCM. Do not substitute MCCT's newer CGRE 0.3.0a1 for the Atlas's older qualification dependency. ACLab uses the exact CGRE 0.3.0a1 and Atlas E archives, plus its separately declared environment dependencies. Consult each upstream README for required arguments. The wrapper does not install, download or execute companion programs.

## What remains held

No new compiler-side Legend query/selection engine, native feedback, production reuse, independent admission, general equivalence or complete ACLab/Atlas requalification is asserted. A later reviewed revision should bind these research capabilities into the standing MCCT witness/learning pipeline. This packaging revision is intended for the local Step 0 reviewer; retain the original 0.11.0a1 core and evidence hashes for comparison. The original MCCT evidence/history archive is not rewritten by this change and does not attest to new companion execution. Do not publish this combined archive before the licensing and public/private inventory review.

## Maturity Turn 1 — repository successor (D-17)

The owner-controlled Git repository deliberately excludes the two companion ZIPs. They are external pinned research inputs, not members of the core source manifest. Supply them using `python -B tools/research-companions.py verify --archives /path/to/companion-archives` (or `extract --archives ... --out ...`). The previous R002 combined package remains immutable and can still be extracted separately. The lock, active 803-record Legend identity, and native retrieval obligations remain unchanged. No new integration or redistribution permission is asserted.
