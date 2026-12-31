# Agent contract — Mosaic CGRE 0.3.0a1

Read README.md, constitution/CGRE.md, specifications/MACHINE_CONTRACT.md, docs/NATIVE_API.md and skills/cgre/SKILL.md. Use installed discovery before constructing requests. The package version is not the wire version.

## Select a jurisdiction

- Reference: `cgre discover`, `describe OP`, `schema NAME`; SDK `mosaic_cgre.api.invoke`. JSON envelope; check both standing and inner result. `export` is reserved.
- Native: `cgre realizations`, `cgre native discover`, `cgre native contract --contract cli` and `--contract r5-operations`; SDK `mosaic_cgre.native_runtime.invoke`. Raw result and different transport semantics. Use explicit operator-selected, byte-pinned binary and out-of-band subject pins. Choose `-specialized` only for the documented native specialization profile. No silent fallback or automatic selection promotion.
- Original ABI: `native/include/cgrk_rel.h` and `native/reachability/include/cgrk_packed.h`; honor caller ownership and disjoint valid buffers. Full witnessed engine is a process, not a newly admitted in-process ABI.
- Research: `cgre optimize discover`; supply exact optional M-stage archives via `CGRE_STAGE_DIR`. No implicit downloads. External UCM/SemCrys/CMBA/UGK/other receivers require explicitly pinned local inputs. The `CGRE_BOUNDED_REWRITE` receiver is a proposal, not canonical CEIR.

## Computational discipline

Distinguish model, projection, executable, plan, match, occurrence, checkpoint and evidence identities. Never turn HELD into false, a plan into execution authority, PASS into permission, approximation into proof, structural binding into authenticity, bounded cutoff into global unreachability, or local fixture into production qualification. Preserve external pins separately from self-declared roots. Do not implicitly convert UCM_UNBOUND into STANDALONE_CANDIDATE. Active program can adapt only within the fixed ceiling; propose cannot apply a revision. Preserve refusal reasons and logical work accounting. Independent numerical checker validates positive exact/enclosure claims; held receipts have no positive claim and do not prove refusal necessity.

## Operational discipline

No agent-selected executable paths in IR; no auto installation, deployment, production effect, source publication, signing or license change. Operator chooses trusted local binaries and dependencies; process boundary is not a sandbox. Do not retry unknown effects. POSIX store: existing operator-controlled single-writer directory, verified semantic state and root; no arbitrary memory images or production durability claim. Run only declared ordinary courts; no fuzz or adversarial campaign without explicit owner approval. New evidence is external, never inserted into sealed source. Use `python -B VERIFY.py` before modification and run schema check, unit tests, CTest, native demo and applicable correspondence courts. Keep source and generated evidence separate. See docs/QUALIFICATION.md and docs/RECEIVER_HANDOFF.md. Apache-2.0 elected; preserve notices.
