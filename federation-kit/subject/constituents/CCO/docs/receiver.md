# Compiler evidence receiver

Turn D accepts one archived compiler packet at a time. For each supported producer revision it verifies the original bytes and resolves the applicable workbench rules against the native fields. The output records who supplied the evidence, which interpretation edition was selected, which claims are supported, and what a reviewer still needs to settle each hold. Python 3.9 or later and the standard library are sufficient.

## Original packets

Download one original ZIP and leave it zipped. The workbench does its own passive read of the file. These links open the corresponding source file.

| Producer packet | Receiver coverage |
|---|---|
| Turn 2 R001 | Offline shadow ledger counts, held join between permit namespaces, and campaign standing. [Original ZIP](https://chatgpt.com/library?file_id=libfile_fde3_f-35656443e6d08191ab20222c78398c56_c28decf2ed1c8191a3ff30703f500e99&account_id=personal) |
| Turn 4 R003 | Frontend refusal, agreement with the expected refusal, campaign standing, and unresolved physical memory pressure. [Original ZIP](https://chatgpt.com/library?file_id=libfile_fde3_f-c6c7cf9288308191be84a04b2f498c7d_c28decf2ed1c8191a3ff30703f500e99&account_id=personal) |
| Turn 6 R002 | Corpus agreement, native control-case refusal, campaign coverage, and held claims about mediation, physical targets, independent acceptance and admission. [Original ZIP](https://chatgpt.com/library?file_id=libfile_fde3_f-a6c16e3441548191924cd451c3c77b8b_c28decf2ed1c8191a3ff30703f500e99&account_id=personal) |
| Turn 6 R001 | Its own recorded identity is recognized. Its differing schema and revision produce a held interpretation until a receiver for that tuple is qualified. [Original ZIP](https://chatgpt.com/library?file_id=libfile_fde3_f-73e644f57d508191808e9f3e87f22dd1_c28decf2ed1c8191a3ff30703f500e99&account_id=personal) |

## Follow one claim in both directions

Run these commands in the repository, substituting the path to the downloaded file.

```sh
python -B cco.py ingest /path/to/MCCT-MATURITY-T4-R003-EVIDENCE.zip
python -B cco.py explain T4.physical-memory --packet /path/to/MCCT-MATURITY-T4-R003-EVIDENCE.zip
python -B cco.py receiver-trace /path/to/MCCT-MATURITY-T4-R003-EVIDENCE.zip MCCT-MATURITY-T4-R003-EVIDENCE/cases.json --coordinate /96/input/bytes
python -B cco.py receiver-export /path/to/MCCT-MATURITY-T4-R003-EVIDENCE.zip --profile receipt-investigation.v1
```

The native field records **621,214 frontend input bytes**. It helps establish why the input exceeded a 524,288-byte ceiling. The physical-memory judgment also cites it and remains held. To settle that question, obtain a measurement of process or provider memory pressure tied to the case and relevant instant under a stated measurement contract. Reverse lookup identifies both uses of the same evidence.

For offline inspection, open the [frozen Turn 4 ingest result](../receiver/examples/t4-r002-ingest.json). Reading this sample lets an agent inspect the verified example before obtaining a producer archive. Running an ingest or view command performs a fresh read of the supplied ZIP.

## Agent ABI

`python -B cco.py request` reads one JSON request on stdin. Supply a filename to read the request from disk. Here is the equivalent of the reverse lookup above.

```json
{
  "abi": "cco.receiver.v1",
  "op": "trace",
  "packet": "/path/to/MCCT-MATURITY-T4-R003-EVIDENCE.zip",
  "target": "MCCT-MATURITY-T4-R003-EVIDENCE/cases.json",
  "coordinate": "/96/input/bytes"
}
```

`profiles` needs only the ABI and operation. `ingest`, `explain`, `trace` and `export` take a local packet path and optional workbench edition. The default is `r002`. The workbench edition and producer revision have separate identities. For example, repeating Turn 4 ingestion with `--edition r001` selects the older workbench reading of the same R003 archive. `explain` requires a judgment ID. `trace` accepts an observation ID, native case ID or member and coordinate. `export` requires an export profile in a JSON request. The dedicated export command defaults to `receipt-investigation.v1`. All views preserve the packet identity and informational standing. [Request schema](../contract/receiver-request.schema.json) · [Ingest schema](../contract/receiver-ingest.schema.json) · [Export and views](receiver-exports.md)

| Result | How to interpret it | Exit |
|---|---|---|
| `INGESTED` | Source binding and extraction succeeded. Individual claims have their own `SUPPORTED` or `HELD` disposition. | 0 |
| `HELD_UNSUPPORTED_REVISION` | The packet has no applicable interpretation adapter. A version-specific mapping is required. | 0 |
| `REJECTED_SOURCE_INTEGRITY` | The packet failed integrity or archive-format checks. The receiver issues no judgments from it. | 2 |
| `SOURCE_UNAVAILABLE` | The requested original could not be read. | 2 |
| `RECEIVER_ERROR` | The request, edition, selector or export profile could not be resolved. | 2 |

Source bindings are selective. They cover the fields listed by the relevant adapter and the exact archived packets. The packet digest commits to the supplied bytes. Establishing who is authorized to speak for a real provider, or qualifying an independently produced packet with a different digest, requires further evidence and an appropriate receiver decision.

## Reproduction scope

The native reproduction instructions are evidence about the conditions for a fresh producer replay. They travel with the receipt. Turn 2 describes exact private inputs, donor pins, and a clean source export. Turn 4 distinguishes source/correspondence commitments from host-dependent occurrence identity. Turn 6 R002 distinguishes passive verification from fresh workload execution, with pinned supplementary and CGRE inputs. Keep identity roots under their native names. Each commits to a different subject or occurrence under that producer's profile.

Run the ordinary tests with `python -B -m unittest discover -s tests -v`. To exercise the real archive bindings, set the environment variable `CCO_COMPILER_PACKETS` to a directory containing all four original ZIPs under their cataloged names and run the same command. Linux and macOS shells can use `CCO_COMPILER_PACKETS=/path/to/originals python -B -m unittest discover -s tests -v`. In PowerShell, set `$env:CCO_COMPILER_PACKETS = 'C:\compiler-packets'` before running the tests.
