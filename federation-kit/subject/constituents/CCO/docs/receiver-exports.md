# Follow a compiler observation into an investigation

The receiver can answer a question in either direction. Given a judgment, it retrieves the native records on which that judgment depends. Given a native coordinate, it returns the judgments that actually cite that observation. Each public view first ingests the original ZIP under the selected workbench edition. The view identifies both the producer packet digest and the digest of the resulting ingest receipt.

## Work through the Turn 4 boundary

Run the following commands from a workbench checkout. Replace `PACKET` with the path to `MCCT-MATURITY-T4-R003-EVIDENCE.zip`.

```sh
python -B cco.py explain T4.physical-memory --packet PACKET
python -B cco.py receiver-trace PACKET T4.input_bytes
python -B cco.py receiver-trace PACKET MCCT-MATURITY-T4-R003-EVIDENCE/cases.json --coordinate /96/input/bytes
python -B cco.py receiver-trace PACKET MCCT-MATURITY-T4-R003-EVIDENCE/REVIEW-HANDOFF.md --coordinate line:23:515
python -B cco.py receiver-trace PACKET aggregate_input_boundary
```

The first call returns a valid **held** judgment, its rule, its missing premise and the typed observations behind it. The second and third recover the same 621,214-byte observation. Two judgments cite those bytes. The frontend refusal is supported, while the physical-memory judgment asks for a measurement of memory pressure in the process or provider. The text selector finds the handoff passage about the 524,288-byte ceiling. Lines start at one. Character offsets start at zero, count Unicode code points on that line, and select the exact stored text span.

Tracing a native case ID, or its registered member and row pointer (here `/96`), returns the adapter's case-scoped judgments and observations. The result identifies which selection was used, `NATIVE_CASE` or `OBSERVATION`. An exact indexed observation takes precedence when its coordinate is also a case anchor. For example, the Turn 2 ledger's case ID selects the whole ledger inquiry while its exact join field selects the judgments that depend on that field. A source coordinate may be verified and have zero citing judgments. Lookup covers the version-specific adapter's indexed observations and cases.

## Export a filing

```sh
python -B cco.py receiver-export PACKET --profile receipt-investigation.v1 > investigation.json
```

The export is a self-contained JSON filing for a receipt investigator. Its [output schema](../contract/receiver-views.schema.json) covers explanation, reverse lookup, filing and blocked views. Each successful filing carries the following relationships.

| Field | Interpretation |
|---|---|
| `packet`, `receipt_sha256` | The source edition and exact ZIP digest, and the SHA-256 of the canonical ingest response before the view was built. |
| `edition_digest`, `closure_sha256` | The workbench interpretation edition and its governed model closure. These stay distinct from the producer's revision. |
| `result.findings[id]` | The preserved claim, scope, rule, obligation, disposition, outstanding premise and ordered observation IDs. |
| `result.observations[id]` | The literal typed value, exact member, member digest and selector. Join the finding's observation IDs to these entries. A JSON boolean false, zero and null retain distinct types. |
| `result.native_cases` | Native case or ledger record and its explicit evidence and judgment IDs. Campaign judgments retain their campaign scope. |
| `result.identity_roots` | The producer's separately identified commitments at their original coordinates. Preserve their role names through any downstream transformation. |
| `result.reproduction` | The adapter's source-specific grounds and limits for reproducing an observation. |

A receiver can reconstruct the resolved judgment by replacing `observation_ids` in a filing entry with `observations` containing those referenced observation objects in their original order. To verify the filing against the producer bytes, run the same export with its original ZIP and workbench edition and compare the complete result. Digest canonicalization uses sorted object keys, compact separators and UTF-8 without a trailing newline.

If ingestion is blocked, the requested view propagates the packet status, the missing premise and a null result. A verified packet can yield a held judgment inside a successful export. These outcomes let a consumer distinguish a packet requiring an adapter or intact bytes from a property requiring additional evidence.

The investigation profile is a workbench-owned exchange format with `INFORMATION_ONLY` standing and authority effect `NONE`. A proposed Ultra Legend consumer could attach the receipt digest and finding ID to a research hint. A proposed ACLab consumer could use the scoped rule, observations and missing premise as input to a finite correspondence investigation. Their own receiver, qualification process and adopting authority determine admission.
