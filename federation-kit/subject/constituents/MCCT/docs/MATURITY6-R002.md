# MCCT maturity 6 R002 — source-bound computation and graph correspondence

Standing INFORMATION_ONLY; authority effect NONE; g0 CLOSED. This is a bounded engineering candidate descending from Turn 6 R001. No live effect grants. The prior typed-wire VM remains unchanged. R002 takes actual canonical UCM r049 Native Core I64 program JSON, validates it natively, checks its program commitment, emits complete UCLN bytes, executes the source, and evaluates a supplied interval deletion proposal. It does not discover or authorize graph rewrites.

## Computational closure

The eight HLIR modules listed by `mcct_substrate6r2.model.FILES` comprise the application. Reused JSON scan, tree and emit modules operate within the established ASCII domain. `srcvalid` implements exact field, schema, identifier, profile, type, instruction, resource and commitment validation. `srcproj` formats signed integer fields and constructs both UCLN commitments and complete projection bytes. `srcrun` owns the request/response boundary, executes independently initialized baseline and candidate VMs, and selects only a successful expected-result-preserving candidate with strictly better observed steps or full projection size. `sha256` is a compact source representation of the existing SHA-256 round computation, not a new cryptographic primitive. `i64vm` is reused unchanged. Candidate source root is not part of the native output; the donor constructs and verifies that source separately.

The input is an exact canonical ASCII JSON program following `MCCTSR02` and three little-endian u64 words. No hosted JSON-to-typed-tree conversion is required in the application. Full UCL-SH, Unicode and generalized CGRE search, guards, and authority remain outside the profile. Native selection is a restricted computational proposal, not actual RSC admission. No effectful occurrence is requested. A legal source budget does not guarantee that the selected HLIR realization has sufficient fuel.

## Graph witness

For each supplied interior interval in a branch-free instruction chain, the independent donor builds a typed CGRE graph with instruction content commitments as types. It compiles and lowers an exact deletion rule, applies the supplied match to the standalone candidate executable, verifies the resulting graph, and reconstructs the candidate instruction chain. The graph and candidate must correspond to the same original source program. The inherited native matched-graph component and original pinned CGRE runtime witness the resulting graph. Original r049 source validation, native-core lowerer and reference VM witness each program; original RSC and the historical native RSC witness the selection. This is not native general CGRE search, native occurrence construction or admission. The new native app performs the bounded interval deletion itself. The predecessor denied-compute cases remain in R001; R002's raw source ABI has no compute grant field and does not execute those denied fixtures.

## Native construction and qualification

Run from a clean Git export, output outside the source. The pinned private inputs must remain in approved custody. The qualification extracts only the required source donors into temporary directories, verifies their pins and inventories, and executes fresh standalone computational fixtures, not archived binaries. CGRE and UCM remain externally versioned. The fixed roster includes the 1163 inherited VM cases, 2 identifier cases, 41 enabled original SS3 cases, 14 further interval/policy cases and 17 ordinary source/wire controls. Four native host realizations (direct, GCC, Clang and freshly reconstructed compiler) compare to the local reference. A declared subset also uses the independent HLIR source and checked-IR interpreters plus both portable models. Passive verification regenerates x64 ELF images and replays donors, interpreted cases, portable plan/ELF and modeled correspondence without launching archived guest ELF files; it is not independent organizational acceptance or a universal semantic proof.

```sh
python -B VERIFY.py
python -B -m unittest discover -s tests -v
python -B tools/hlir-substrate-source.py discover
python -B tools/hlir-substrate-source.py qualify --out ../t6r2-evidence \
  --supplementary /private/supplementary-r001.zip \
  --cgre /approved/Mosaic_CGRE_0.3.0a1_Core_Source.zip \
  --authorize-fixture-execution
python -B tools/hlir-substrate-source.py verify --evidence ../t6r2-evidence \
  --supplementary /private/supplementary-r001.zip \
  --cgre /approved/Mosaic_CGRE_0.3.0a1_Core_Source.zip
```

`pack` frames exact file bytes, does not normalize or validate them. `reference` returns the local bounded computational expectation. `build` emits a fresh direct ELF without executing it. ABI details and pins: `spec/maturity6r2-abi.json`.

## Builder decisions and holds

Development encountered an allocation-budget hold (records also consume allocation slots), an oversized compiler input and authoring syntax corrections. Decimal formatting now reuses workspace; the application has its own explicit resource envelope. Source compaction brought the native object and backend requests beneath the unchanged 524288-byte ceiling; the backend margin is only 67 bytes for this source/configuration, so subsequent expansion may require a real compilation-boundary change. No inherited payload file or language semantics changed. Original donor code and archives are not redistributed. Portable executions remain modeled; the independent Turn 4 acceptance, full Windows runtime, broader legacy lift and target hardware gates remain held. Further R003–R006 work should address UCL/Tessera/AMCAS, actual UGK fixture mediation, learning/lineage and receiver qualification rather than count a computational proposal as admission.
