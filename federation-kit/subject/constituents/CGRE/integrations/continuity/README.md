# Native interoperability and continuity qualification

Standing: bounded host observations only. These are actual invocations of the supplied UCM, SemCrys, MEC storage adapter, CGSOS and CMBA implementations, not replacements for their constitutional authority. All effects were confined to disposable local test data. Use an explicitly authorized operator environment and the exact source pins in `../EXTERNAL_RUNTIME_PINS.json` and `qualify_continuity.py`. No source acquisition or global installation is performed; no upstream archives or selected runtime bytes are distributed here. The operator-supplied MEC qualification bundle must remain external and unmodified. Only the selected CGSOS and CMBA components are extracted by this runner.

On Linux x86-64, Python 3.12+ (observed 3.13.5) with CGRE's authoring dependency already installed:

```sh
python -B VERIFY.py
cmake -S native -B ../cgrk-build -DCMAKE_BUILD_TYPE=Release
cmake --build ../cgrk-build
LIB=../cgrk-build/libcgrk_rel.so
LIBPIN=$(sha256sum "$LIB" | cut -d ' ' -f1)
python -B integrations/continuity/qualify_continuity.py \
  --ucm /approved/path/ucm-source.zip \
  --semcrys /approved/path/semcrys-source.zip \
  --mec /approved/path/mec-source.zip \
  --kit /approved/path/qualification-bundle.zip \
  --native-library "$LIB" --native-sha256 "$LIBPIN" \
  --output ../continuity-observation
```

Use the actual supplied kit filename, including a download suffix if present. The expected byte hash, not the filename, determines exact input correspondence. The optional native library pair can be omitted; then native suffix correspondence is NOT_RUN. The explicit operator-selected library is trusted host code, not a security boundary or an agent-controlled load operation. The runner writes only a new output directory and disposable working directories. All source pins and UCM/MEC manifests are checked; output records bind a selected CGRE software inventory. Source archive hashes were computed from the user's supplied bytes; they are not publisher signatures. Source identity is not full runtime-environment attestation. The SemCrys standard CLI response projections omit disposable output paths while recording stdout digests; these projections are not complete raw stdout. Storage owner fixture authorization is not UGK production effect admission. No automatic retry on unknown storage outcomes.

## What actually ran

- UCM r036: 2,177 manifest member checks; all 26 RSC configuration verdicts, 10 admitted/16 excluded; six native-checked numeric configurations realized through CGRE's standalone profile. RSC projection to UCL/Tessera, AMCAS initialization/validation/compilation, native dependency graph comparison, THR checkpoint manifest, informational evidence envelope, CCP current-use refusal to promote unresolved evidence, Pippi held turn, unbound DKN declaration.
- SemCrys: two consumer-defined typed registries with 39 entries total, native semantic integer streams and exact restoration; Standard CLI pack/verify/unpack of two canonical JSON files. The synthetic registry keys/surfaces are local CGRE projections, not canonical cross-model semantic identities or CSIL assignments. No native compressed-graph execution or performance advantage claimed.
- MEC/CGSOS: source admission checks 44 selected members; native document create, close/reopen/read, resume, revise, close/reopen/read, retention observation and three full native integrity checks. The checkpoint occupies an existing bounded single-document adapter; no general MEC provider discovery or deployment was qualified.
- CGRE: exact replay of original prefix, preserve accumulated logical budget, resume two suffix events in Python; repeat suffix through a separate C17 realization with two native bridge calls; compare complete occurrence and replay in an independent process. The C17 kernel still only performs relational rewriting.
- Native UCM transtemporal archive: ingest two revisions, verify and reconstruct both; same model bytes retained, one checkpoint changes, 4 logical file instances / 3 unique content objects. Reconstruct old revision without altering HEAD. This is reconstruction, not a live rollback.
- Native CMBA structural binding and reconstruction of both prefix and successor occurrences. Local roots are not independently authenticated anchors.

The historical raw reports are retained separately; run the worker to regenerate observations into an explicitly selected new output directory. Current-use authentication, general UCM authoritative execution, Native Proof, authenticated namespace identity, real environment migration/MMC, full native UGK commit mediation, multi-host recovery and live rollback remain held. Qualification reports are evidence, not grants. Reproduction may vary in observation-only fields (host, timestamps, path-dependent stdout digests, native build bytes); deterministic computational correspondences and classification assertions must pass.
