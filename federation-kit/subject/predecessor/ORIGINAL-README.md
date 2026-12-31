# UCM v0.2 — Turn 4 R001 expanded source distribution

Private review candidate; authority effect NONE. This distribution expands the federation and its pinned constituent source trees, not just the small integration repository.

- `federation/`: exact Turn 4 integration source, CLI/ABI, orchestration, lifecycle, tests and docs.
- `constituents/`: MCCT (complete Turn 6 R006), CCO Turn F, original UCM r049/r036 (including UCL, Tessera, AMCAS, RSC, THR), UGK r178, CGRE, ACLab, Computational Ultra, Optimization Atlas and exact extracted CMBA wheel contents. MosaiCOS-source-excerpts contains only the supplied bridge and receipt/canonicalization sources, not a complete current MosaiCOS checkout.
- `reference-sources/`: available SemCrys and GOORRT source editions, CCO baseline ontology and selected compiler-integration source and contracts. These are not newly admitted runtime providers.
- `review/`: original candidate, input lock and verification summary.
- `SOURCE-CATALOG.json`: provenance, extraction coverage and exact archive or Git identities.

Original constituent source releases are retained as supplied, including their own fixtures, schemas, documentation and embedded assets. The original private workload and standalone campaign evidence archives are not included as a separate collection in this source archive. This is not a public-release license grant. Full native migration and fourteen external acceptance gates remain held.

## Verify and use

Run `python -B VERIFY-DISTRIBUTION.py` here. Then enter `federation/` and run `python -B -m unittest discover -s tests -v` and `python -B release.py discover`.

For full candidate replay, extract the separate `UCM-v0.2-T4-R001-PINNED-INPUTS.zip`. It contains all 22 exact input artifacts including private historical evidence. From `federation/` on Linux x86-64 with the documented Python, Git and shell prerequisites:

```sh
python -B release.py verify --inputs /absolute/path/to/pinned-inputs/inputs --candidate ../review/UCM-v0.2-T4-R001-CANDIDATE.json
```

Repacking source trees is not a substitute for the exact locked transport artifacts. See `federation/docs/TURN4.md` and `federation/README.md` for reproduction, explicit fixture authorization and independent review. No automatic installation or live activation is supplied. Keep both archives under private custody.
