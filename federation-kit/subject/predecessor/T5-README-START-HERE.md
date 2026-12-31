# UCM v0.2 · Turn 5 R001 · Full source

The current federation is in `federation/`. It includes the original constituent and reference trees in the sibling directories `constituents/` and `reference-sources/`. The two local workloads are the S4b journal and a newly authored single-object compiler request, `qty.word`. The latter includes its source, object-generation recipe, CCO evaluator release and exact compiler source bundle.

**Start with [the workload guide](federation/docs/TURN5.md).** Run the following in this folder to verify the source distribution, inspect both profiles and run the tests. Use Python 3.9 or later and Git on Linux x86-64 for the native fixture.

```sh
python -B VERIFY-DISTRIBUTION.py
cd federation
python -B workloads.py discover
python -B -m unittest discover -s tests -v
```

The separate Turn 5 evidence ZIP contains portable receipts and its own verification command. The link comparison works offline with this source distribution. The journal requires the original Turn 4 pinned-input ZIP (22 files) under its preexisting private custody. Use the `inputs/` folder from that ZIP. Source snapshots and historical evidence retain their original scopes and redistribution terms. The MosaiCOS component consists of the originally supplied source excerpts.

The `history/` folder contains both the original Turn 4 and complete Turn 5 federation Git bundles. `predecessor/federation/` reproduces the exact Turn 4 export. `predecessor/review/` preserves its published candidate and pins. For the original candidate check, run `python -B release.py verify --inputs /path/to/inputs --candidate ../review/UCM-v0.2-T4-R001-CANDIDATE.json` inside `predecessor/federation/`. The Turn 5 workbench remains a private engineering candidate with fourteen external holds.
