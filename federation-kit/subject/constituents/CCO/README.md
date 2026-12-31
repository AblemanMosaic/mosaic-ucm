# Constitutional Computing Ontology workbench

**Turn F r001 · Fresh compiler integration · 6/6 engineering turns complete**

The pinned T4 R003 native linker produced the exact predicted 1,453-byte artifact and issued its expected input-limit refusal on a separate attempt. Read the [integration guide](integration/README.md), inspect the [two-attempt receipt](receipts/turn-f.json), or verify it with `python -B integration/verify.py`. The engineering exchange has information-only standing. Live provider enforcement and release admission have separate owners.

## Turn E · Receiver qualification and handoff

The exact Turn D receiver was exercised against the four original archives and an unfamiliar reference-producer revision. A separate source-only reviewer reconstructed the bounded findings. The reviewer kit contains a one-command replay of the qualification. [Reviewer guide](qualification/README.md) · [Qualification receipt](receipts/turn-e.json) · [Compiler handoff](qualification/compiler-handoff.md)

## Turn D · Compiler evidence receiver

Give the receiver a compiler evidence ZIP to recover edition-bound findings from its native records. Follow a finding to its original field, trace the field back to every finding it supports, or export a receipt for investigation.

```sh
python -B cco.py receiver-profiles
python -B cco.py ingest /path/to/MCCT-MATURITY-T4-R003-EVIDENCE.zip
python -B cco.py explain T4.physical-memory --packet /path/to/MCCT-MATURITY-T4-R003-EVIDENCE.zip
```

[Receiver guide and original packet links](docs/receiver.md) · [Investigation export](docs/receiver-exports.md) · [Verification receipt](receipts/turn-d.json)

| Turn | Work | Progress |
|---|---|---|
| A | Baseline and compiler exchange contract | Complete |
| B | Queryable ontology and judgments | Complete |
| C | Resource contracts and reference evaluator | Complete |
| D | Compiler evidence receiver | Complete for the registered archival corpus |
| E | Independent qualification and reviewer handoff | Bounded engineering qualification complete |
| F | Joint integration on fresh compiler evidence | Next |

## Turn C · Resource contracts and reference evaluator

Run a byte-ceiling check or replay a conditional write under exclusive custody. Each result identifies the input evidence, case and profile digests, standing, and any observation needed to settle an open question. A fresh clone runs offline with Python 3.9+ and its standard library.

```sh
python -B cco.py resource-profiles
python -B cco.py resource-replay byte-observations
python -B cco.py resource-replay custody-contention
python -B cco.py resource-replay custody-unresolved
```

See the [resource contract guide](docs/resources.md) for the machine ABI, governing assumptions and two worked traces. The [Turn C receipt](receipts/turn-c.json) records which results were reproduced and which claims need a real provider.

## Turn B · Queryable ontology and judgments

Use `discover` to locate an object or a judgment, `inspect` to read it, `project` to view one constitutional model, and `explain` to recover a finding with its rule, observations and outstanding premise. Each answer identifies both the GSM closure and the workbench judgment edition. The commands run offline with Python 3.9 or later and the standard library.

```sh
python -B cco.py discover
python -B cco.py project M-RES
python -B cco.py explain T4.physical-memory
python -B cco.py explain T4.frontend-refusal --edition r001
```

Agents can submit the same request as JSON through `python -B cco.py request`. The [query guide](docs/query.md) describes the ABI, evidence coordinates and historical readback. The [engineering receipt](receipts/turn-b.json) records the verified editions and response digests. The Turn A exchange remains available below.

## Turn A baseline and exchange contract

Start with a question such as “Did the compiler permit this input?” and “Did the compiler behave as the fixture required?” The Turn 4 fixture answers the first question with a refusal and the second with a match. This release makes both answers traceable to the same native case, with separate scope and evidentiary grounds.

Turn A pins the existing GSM, proposes a file-based exchange with the compiler, and supplies three hand-interpreted fixtures. The initial standing is `INFORMATION_ONLY` and the authority effect is `NONE`. This is a local engineering candidate for review. The companion uses the existing compiler evidence archives and runs entirely offline.

## First five minutes

From this directory, using Python 3.9 or later and the standard library, run these commands. On Windows, `py -3` can be used in place of `python`.

```sh
python -B verify.py
python -B baseline/check.py
python -B -m unittest discover -s tests -v
```

The first command emits agent-readable JSON with every answer, supporting observation IDs, and missing premises. `status: PASS` means the pinned fixture assertions and their internal bindings check out. `original_source_comparison.status: NOT_RUN` means only the self-contained edition was used. A held answer is a valid expected result. The second command runs the original GSM's two validators from its pinned archive in a temporary directory and checks the mechanism inventory against the model.

To recheck the archived evidence directly, download the three exact ZIPs identified in `evidence/catalog.json` to a directory and leave them zipped. Replace `/path/to/compiler-packets` with that directory.

```sh
python -B verify.py --sources /path/to/compiler-packets
```

A successful original-source comparison checks 3 archives, 11 member digests and 59 coordinate/value pairs. The process reads original JSON and text. It runs zero compiler cases. When the user explicitly requests source checking, a missing original or mismatched packet produces a failing exit status with an explanation. Only the small selected observations and the locally authored GSM are in this distribution.

## Contents

| Path | Use |
|---|---|
| `baseline/pin.json` | Identify the original GSM archive, topic closure, roadmap and retrieval links. The archived subject of Turn A is distinct from this workbench revision. |
| `inventory/mechanisms.json` | Look up eight mechanisms, their exact source editions or artifact revisions, evidence limits, reuse decisions and responsible owners. Source links identify the editions available to the original reviewer. |
| `contract/README.md`, `contract/profile.json`, `contract/exchange.schema.json` | Read the proposed obligation, evidence and finding profile, field ownership, compatibility and standing rules. The profile is a candidate binding to GOORRT concepts. |
| `fixtures/T2.json`, `fixtures/T4.json`, `fixtures/T6.json` | Inspect the 12 labeled answers. `scope` distinguishes campaign, case and ledger findings. Each held answer states the missing premise. |
| `evidence/catalog.json`, `evidence/observations.json` | Resolve each cited field to the producer archive, member, native coordinate and literal value. JSON arrays use zero-based indices. Text selectors use one-based lines and zero-based Unicode character offsets. |
| `docs/source-readback.md` | Compare the answers with a second reader's reconstruction using only the original packets. |
| `docs/compiler-handoff.md` | Send or adapt this note when the compiler team is ready to integrate. |
| `receipts/turn-a.json` | Inspect the checks and their standing as recorded during this engineering turn. |

## Review one case by hand

Open `fixtures/T4.json` and find the answer to “Did this refusal satisfy the fixture expectation?” Its support references identify `T4.expected` and `T4.case_match` in the observation register. Resolve those two entries to the original `cases.json` at index 96. Resolve the case ID at that index as well. Compare the lane results, input size and ceiling observation. The checked-in answer about RAM exhaustion stays held because the selected input and status fields do not measure physical memory. `tests/fixture_digests.json` pins the exchange files for this edition. Review proposed changes to those pins against the accompanying source evidence.

## Optional inventory-source check

The inventory has eight source editions. For a complete file check place the sources listed in `inventory/mechanisms.json` in one or more directories and pass each directory using `--inventory-sources`. The file whose name contains `tar(2).gz` must retain its exact basename. Original compiler packets may be in the same directory or in a separate one.

```sh
python -B baseline/check.py --inventory-sources /path/to/compiler-packets --inventory-sources /path/to/project-sources
```

This checks cataloged file and member hashes and graph references. The producer's own evidence ceiling and the prose interpretation remain separate. A receiver using only this package can complete the baseline and fixture checks without access to the private source links.

## Engineering roadmap

| Turn | Deliverable | State |
|---|---|---|
| A | GSM baseline and compiler exchange contract | Complete |
| B | Queryable ontology and edition-bound judgments | Complete |
| C | Byte-limit and mutable-output custody evaluators | Complete |
| D | Compiler evidence receiver for the registered archives | Complete |
| E | Candidate qualification and separate source reading | Complete |
| F | Fresh compiler and CCO exchange at T4 R003 | Complete for the two bound cases |
