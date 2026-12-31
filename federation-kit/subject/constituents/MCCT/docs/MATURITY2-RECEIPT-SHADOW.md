# Maturity Turn 2 — S4b recorded receipt shadow

Standing `INFORMATION_ONLY`; authority effect `NONE`. This is a bounded computational migration candidate, not live MosaiCOS deployment, UCM r049 ratification, UGK authority, canonical MCIR/CEIR or signature/key migration.

## Scope and inputs

Use exact Turn 1 source, the private supplementary-r001 handoff (SHA-256 pin in the ABI), the original Batch A private inputs (r036 and CGRE sources), and the separately pinned Atlas E/ACLab archives. The supplementary handoff contains host-identifying records and is never committed or included in distributable source. Treat even the derived comparison hashes as private research evidence. No archive binaries are executed. No host process launch, signing, key reading, network request, production effect or journal repair is performed. A fresh temporary extraction is mandatory. The historical trust anchors are supplied by the records, not established independently.

## Native candidate ABI

* `receipt_commit.hlir`: inherited typed-tree wire with first byte 0 for UCM UCL-OP UTF-8 I64, 1 for the shared MosaiCOS document UTF-8 I64 + LF domain. Other bytes are the exact SS2 typed tree. Return canonical **preimage** followed by 32 raw SHA-256 bytes. Output is staged. Map ordering and SHA are native; Python JSON parsing, validation and typed projection remain hosted. The original document implementation also accepts additional values (including float/nonfinite/empty keys); no claim for those domains. The native bounds are those of the inherited typed-tree adapter. Never auto-detect the commitment domain.
* `sha_blocks.hlir`: 32-byte chaining state, eight big-endian 32-bit words, followed by one or more complete 64-byte blocks, up to 65536 block bytes. Return next 32-byte state. This is a compression step, not a standalone hash API. The adapter supplies the standard IV, complete block order and standard final padding with total length. A caller-supplied arbitrary state does not establish a file digest. Independent hashlib witness checks the final whole-file commitment.
* `linkage.hlir`: little-endian u64 row count (0..1024) followed by exactly N rows of 104 bytes: u64 sequence (starts at 1), recorded root (32), independently computed native root (32), predecessor (32). Enforces genesis zero and ordered links to previous computed roots, returns u64 checked count. Does not parse JSON, verify signatures, check gate semantics or grant authority. Those remain separately witnessed by actual donor routines.

Both prior split native canonical/hash tools and the fused candidate are generated from the historical 65,955-byte compiler fixed point; compare both to separately implemented reference serialization and the exact r049 donor. The Turn 1 witness-disagreement contract applies; no majority arbitration. Source/root mismatch holds the candidate. The full original recorded event bytes (canonical row plus LF) are reconstructed from fresh native output and compared byte-for-byte; the whole journal is streamed through SHA blocks rather than truncating it to the old native SHA bound.

Explicit named preimages only: journal event body, complete event wire, contract body, permit body, revocation registry body, G1, dispatch authorization, signed dispatch receipt body (including signature), terminal receipt body (including signature), G2, G3, preparation, head. Recorded result roots without supplied result preimages are not reconstructed. Preparation cross-links are compared to journal fields. The separate consumed-permit ledger uses distinct identifiers; record the actual intersection and hold the cross-ledger relationship in the absence of its source join contract. No claim of re-execution of applications. The document LF convention is tested against the pinned source on synthetic inputs because no complete constitution documents were supplied.

## Knowledge and preference

Actual Atlas seekable retrieval and motif screen use the pinned SemCrys dependencies in a separate process. Motifs are hints and obligation rosters, not automatic permissions. ACLab consumes the anonymized finite graph of journal predecessor and operation-order dependencies and checks its actual CGRE reachability against independent BFS. This is only the recorded dependency topology, not a full MosaiCOS dependency model. No trained receipt-specific selection policy exists; retain that hold. The actual UCM RSC and native RSC select only among matching alternatives, on measured number of native component calls (one fused vs two split). Timing is separately retained as host occurrence evidence. No claim of speedup or deployment superiority. The Legend feedback proposal carries positive, negative and held findings without modifying the authoritative Legend.

## Reproduce

Linux x86-64/WSL2, Python with actual pinned donor dependencies (including cryptography, jsonschema), binutils objdump. Keep scratch and output outside source. From a clean Git export:

```
python -B VERIFY.py
python -B tools/render-maturity2.py --check
python -B tools/receipt-shadow.py discover
python -B tools/replay-maturity2.py --supplementary /private/supplementary-r001.zip \
  --private /private/MCCT-BATCH-A-R001-PRIVATE-INPUTS.zip \
  --companions /approved/companion-archives \
  --work ../t2-private-work --out ../t2-evidence --authorize-fixture-execution
python -B tools/receipt-shadow.py verify --evidence ../t2-evidence
```

The last operation passively validates internal commitments and artifact identities; it is not a fresh execution witness. Repeat the full campaign on the local host for independent reproduction. Native component artifacts are emitted freshly from source. Never execute retained evidence binaries. The CLI `pack` and `reference` operate only on supplied shared-domain values. The new evidence distinguishes deterministic subjects/comparisons from host timing. Local host remains the active realization; observe/shadow only. Neither the report nor a successful preference selection gives authorization to replace it. Preserve the original revision for rollback.
