# Batch E — measured results and closure

Standing: HOST_BOUNDED_COMPARATIVE_QUALIFICATION_PASS / INFORMATION_ONLY. Final rerun after the refactor; not independent review or release authority. See machine-readable evidence for exact trial values and input identities.

## Retrieval

Fourteen authored queries, 44 authored relevance associations. Three methods at budgets four and eight, five trials per combination (420 trials). At budget eight, overlap, binary-metadata BM25, and hybrid found 24, 23 and 30 relevant motifs while screening 44, 44 and 73 candidates. At matched screening counts: 24, 23 and 24. At budget four: 20, 21 and 25, with 34, 34 and 47 screens; matched counts: 20, 21 and 22. These are authored labels, not independent relevance judgments. The hybrid is useful for expansion but not demonstrated more efficient at matched screening counts. Sum of per-query medians at budget eight: 5.231, 5.322, 9.052 ms respectively. Reader setup 62.879 ms; graph setup 842.569 ms; combined list/bitset preparation 0.917 ms. Excludes external source preparation (~4.24 s). Use prepared list postings as a strong baseline; the CLI's measured bitset implementation is not a universal winner.

Ranking-only medians (560 queries per trial, five trials): scan 6.103 ms, list postings 1.647 ms, bitset postings 1.824 ms. All 28 ranking oracle checks agreed. Motif-only posting payload: 5,314 bytes for JSON lists, 4,952 packed bytes. Neither is total delivered metadata nor RAM. The small local corpus is not a scalability benchmark. No Roaring library was executed.

## Execution and local witnessing

Six new authored workloads, 132 updates; 90 timing trials. Every timed occurrence (1,980) matches separately generated fresh qualification traces for full subject, projection and result identities. FULL_FRESH runs candidate and reference for every occurrence; FILTERED_FRESH avoids redundant candidate work but still runs the reference; FILTERED_LOCAL_EXPECTED compares each output to an exact local prepared expected result, including inverse checks where applicable. Cache keys bind projection and implementation/version. It is a different witness service, not a fresh independent proof, and no persistent verified reuse or current-use authority follows.

| Workload | Full fresh ms | Filtered fresh ms | Filtered local expected ms | Local reference calls / full | Local cache serialized bytes |
|---|---:|---:|---:|---:|---:|
| Graph dense | 15.884 | 15.828 | 23.923 | 25/26 | 148244 |
| Graph mixed | 13.030 | 8.916 | 7.421 | 7/26 | 34565 |
| Graph metadata | 10.479 | 6.501 | 4.029 | 3/26 | 11893 |
| Fractionation dense | 122.450 | 122.438 | 121.261 | 17/18 | 76448 |
| Fractionation mixed | 122.969 | 104.105 | 35.685 | 4/18 | 18036 |
| Fractionation metadata | 127.527 | 105.336 | 36.925 | 4/18 | 17970 |

Five-trial total medians; cache payload sizes not measured process memory. Dense differences near noise must not be interpreted as stable advantage. Native UCM selected in twelve explicitly different witness-service situations. Native dependency evaluation remains SHADOW_IMPACT; canonical lowering and admission remain gaps.

## Crystallization and custody

803 records, 37 appended; 766 prior content identities preserved and translated. All six native reader modes reproduced every record; both metalegend layouts restored exact native binary legend. Eleven deterministic regenerated artifacts matched; feedback timing record is excluded from byte equality. Native THR verified ten exact payloads, native CMBA reconstructed nine canonical JSON dimensions, neither granting permission. No admission references. Only one active seekable legend and its four metadata/registry files are retained: 617,294 bytes versus 5,325,200 bytes of all generated alternatives, a reduction of 88.4% from not shipping duplicate representations. Earlier archives remain intact. See PARSIMONY.md.

External hearth3d CPU meshing observations stay separately attributed; no GPU, raw-stream replay or deployment conducted in this batch. All prior 67 ordinary tests and 13 E tests passed. Native current-use, canonical bound terms, independent relevance and production CEIR / GPU / Windows receiver qualification remain open. See receiver/HANDOFF.md.
