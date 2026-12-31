# Final refactor and parsimony pass

| Responsibility | Consolidated location |
|---|---|
| Pinned extraction, lifecycle, one read-only session, native screening/recipe adaptation | src/core.py |
| Metadata retrieval, prepared scan/list/bitset comparisons, graph hints | src/retrieval.py |
| Common candidate/witness pipeline and native situational selection | src/experiment.py |
| Structural custody | src/custody.py |
| CLI and frozen feedback orchestration | tools/atlas.py |

No new implementations of the SemCrys reader or UCM/B admission logic. The native B contract is checked against the fetched legend record once; composition binds each distinct motif once, then invokes B's existing stage evaluator. Exact archive extraction and runtime hydration happen outside hot loops, through one pinned session. The experiment shares one trace pipeline across both domains instead of duplicating execution/witness loops. Reuse the prior native-validated RSC contract shape and revise its witness service explicitly. Feedback uses the original C builder and fixed evidence hashes. It cannot turn a new unreviewed timing run into the shipped generation. No ambient pre-imported native package is accepted by the session.

Storage: 5,325,200 bytes for all v4 files generated for the six-mode court; 617,294 bytes shipped in the active v4 directory (88.4% fewer bytes). This is packaging deduplication, not an equal-service compression speedup. The translation map is additional, as are the original nested predecessor and evidence; no historical records were deleted. The other five alternative payloads can be regenerated with their original hashes from the immutable inputs and frozen evidence. The native metadata schema is unchanged rather than adding another incompatible format. The HTML is a compact metadata projection; no second hydrated copy of every record payload is necessary. The earlier D archive remains exact even though it contains its own original comparison formats.

The new 64-bit posting index is an experimental derived representation, not a new required persisted schema. Prepared lists are slightly faster in the local ranking-only test; retain both as selectable research mechanisms, not a mandatory native bitset upgrade. Independent relevance remains open. Do not prematurely merge canonical SemCrys, UCM, CGRE or GCML identities.

Review notes: initial E extraction assumed a directory-wrapped D archive; D was flat. Corrected. Initial UCM verifier invocation assumed its VERIFY.py was a source verifier; corrected to the actual native manifest/member checks used in D. The first scan baseline repeatedly tokenized the same query; the final refactor tokenizes once per scan and includes a competent prepared-list posting comparator. Full qualification was rerun on the revised implementation before v4 was frozen. This is a local author review, not independent ratification.
