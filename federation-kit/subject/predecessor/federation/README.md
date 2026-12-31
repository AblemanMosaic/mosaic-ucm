# UCM v0.2 — CCO-governed substrate integration

**Turn 4 of 4, R001 — private integration candidate.** `INFORMATION_ONLY`; authority effect `NONE`.

This is a new federation/integration repository. It does not replace or rename the existing UCM, MCCT or CCO repositories. UCM v0.2 is a proposed composition of independently versioned capabilities, not an admitted constitutional revision. CCO describes the modeling jurisdictions; native providers own their respective semantics, observations and authority. See `docs/ROADMAP.md`.

## Run

Requires Python 3.9+ (standard library), Git, and the nine exact external input files listed in `spec/source-lock.json`. Place them in one directory with the listed filenames. The suffixes in two CCO filenames are from the actual supplied uploads; use those names or rename your local copies accordingly. The pins identify bytes, not a redistribution or execution grant. Do not publish private evidence.

```sh
python -B ucm02.py discover
python -B ucm02.py qualify --inputs /path/to/inputs --report ../report.json
python -B ucm02.py verify --inputs /path/to/inputs --report ../report.json
python -B ucm02.py project --report ../report.json M-COM
python -B ucm02.py explain --report ../report.json r006-semantic-hold
python -B ucm02.py trace --report ../report.json T6R006 adoption-plan.json /required_holds
python -B -m unittest discover -s tests -v
```

`qualify` produces a new deterministic JSON report. `verify` reconstructs it and checks exact bytes. Readback operations do not certify the report; use `verify` first. On unknown or incompatible input, the receiver fails closed. The original CCO receiver is unchanged and still holds its original R001 adapter disposition. The new mapping is a local candidate extension, not an officially admitted CCO exchange edition.

## Evidence scope

- Exact CCO Turn F Git/ZIP correspondence, actual original CCO baseline, archival and Turn F readers, exact 13 projection addresses.
- Six MCCT Turn 6 source manifests and archive manifests bound to the original Git chain. R005 restores both exact CAS payload indexes; R006 cross-checks lineage, observer identities, recorded shadow outputs, selector readback and stage-to-receipt references.
- Native campaign outcomes, original UGK body/linkage verification, CMBA evaluation and THR commitments remain producer observations. This receiver independently checks recorded cross-file correspondence, not the full underlying native computational or authority campaigns. No fresh effects or grants. No physical target test, independent external review, or canonical representation admission.
- Preserve fourteen required holds and the historically unresolved output; findings cannot discharge obligations. All output remains information-only.

## Interfaces

`spec/jurisdictions.json` contains the exact GSM addresses, native-home proposals and findings. `spec/abi.json` defines the local agent interface. The next turn should generalize these bindings to a versioned operation contract and route actual provider invocations through competent boundaries. Keep GOORRT representations and native provider contracts separate; do not silently claim canonical admission.

## Turn 2 — unified constitutional orchestration

The new `orchestrate.py` CLI/ABI adds `discover`, `plan`, `run`, `verify` and `explain` over a fixed, source-locked composition recipe. See [Turn 2](docs/TURN2.md). Turn 1's archival interface remains intact. Turn 2 creates a reproducible 31-node fixture plan with actual CCO queries, UCM source witnesses and freshly built native MCCT receivers. Governance and learning readbacks retain historical standing; current-use and live activation remain held. Turn 3 will use these contracts to drive the fresh integrated MosaiCOS lifecycle.

## Turn 3 — integrated lifecycle

See `docs/TURN3.md` and `spec/lifecycle-abi.json`. `lifecycle.py discover`, `plan`, `run` and `verify` expose the fixed journal-specific federation lifecycle. All operations preserve independent acceptance and live-authority holds.

## Turn 4 — integration candidate

See [Turn 4](docs/TURN4.md), `spec/release-abi.json` and `spec/release-gates.json`. `release.py` binds exact constituent inputs and the Turn 3 occurrence to this source revision, supports content-pinned local input staging, full passive predecessor replay and explicit offline review pin/rollback proposals. No activation or automated acceptance is implemented. The four-turn builder program ends at this bounded private review candidate; external acceptance remains held.
