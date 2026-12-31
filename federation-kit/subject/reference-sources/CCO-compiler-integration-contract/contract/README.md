# Turn A exchange contract

**Candidate profile `cco.exchange.turn-a.v1` · retrospective compiler evidence · `INFORMATION_ONLY`**

A reviewer sends a question about a particular computational subject and defines which observations would settle it. A receiver binds producer evidence to that question. The interpretation author then states each conclusion, its scope, and the source observations on which it depends. The fixture co-locates those three records for review. This edition reconstructs the exchange from archived packets. An actual exchange with a running compiler is a later integration event.

`exchange.schema.json` defines the closed JSON structure for one fixture. `profile.json` declares the field owners, pinned producer schema families, root roles, observation semantics, and compatibility policy. The fixture files serve as complete examples. Each document uses the exchange profile `cco.exchange.turn-a.v1`. That identifier and its schema are authored by the CCO companion. Compiler artifacts retain their own native schema and edition identifiers.

## Record responsibilities

| Record | What the field means | Who can settle it |
|---|---|---|
| `id`, `source` | An editorial case identifier and the scoped key of its producer packet in the evidence catalog. | The CCO editor owns these lookup keys. The case’s exact bytes are located through the pinned workbench revision and repository path. The compiler owns its native case identifiers. |
| `obligation.closure_sha256`, `model_keys` | The exact GSM edition used to interpret the question. Resolve each local model key to the exact object in that edition’s closure. | The CCO editor selects the edition. Whether a different installation adopts it is a distinct governance decision. |
| `obligation.subject`, `property`, `question` | The computational subject, scoped property, and question an observer is asked to answer. Specify the domain, unit and stage when quantities matter. | The requester defines the question. Native operational semantics stay with the producer. |
| `assumptions`, `required_observations`, `comparison_rule` | The assumptions taken for this interpretation, kinds of evidence needed, and the criterion for a scoped answer. | The requester owns these terms. An unfulfilled observation requirement can support a finding that the claim is held. |
| `evidence.method`, `observation_ids`, `identity_roles` | How the receiver examined evidence, the source observations selected, and any roles explicitly assigned to native identity roots. | The receiver owns pointers and transcriptions. The compiler producer owns source values and their declared semantics. |
| `finding.answers[]` | Each answer has its own scope, question, disposition, explanatory claim and supporting observation identifiers. A held answer names its missing premise. | The interpretation author owns this archival finding. It is a proposed projection of a GOORRT Correspondence / Admission Record. |
| `finding.nonclaims`, `standing`, `authority_effect` | A machine-readable list of conclusions that would exceed the evidence and the fixed ceiling of this profile. | The Turn A profile bounds every report at `INFORMATION_ONLY` with authority effect `NONE`. A receiving institution records any later ratification, admission or operational grant through its own competent process. |

GOML can describe the subject and standing-bearing objects, GSOL the governed operation and expected refusal, and MCIR the computational realization when such a binding exists. A Turn A fixture proposes a typed interpretation across these families. Identifying an applicable family leaves native GOORRT admission and an executed UGK decision to their respective authorities. [GOORRT representation brief](https://chatgpt.com/library?file_id=libfile_d0259f1cd0ec8191b884150ebf1f1d3d&account_id=personal)

## How to identify a result

1. Pin the companion Git revision and path to identify the authored question and finding. The short fixture `id` is unique within this edition.
2. Resolve `model_keys` under the indicated GSM closure. A local key looked up under a newer closure can point to different bytes.
3. Resolve `source` to the compiler revision, archive digest, and exact member. Resolve each cited observation to its member digest and original coordinate. Keep its native wire type, numeric unit, and case or campaign scope.
4. Bind the producer's root to its native role when the source has that role. In T6 R002, `identity.json` contains distinct `subject_root`, `correspondence_root`, and `occurrence_root` fields. `evidence.identity_roles` maps each available role to its observation identifier. An empty object means this fixture asserts no such mapping. Native roots, archive file digests and the CCO closure digest each describe different objects. The producer’s occurrence inventory and its later delivery manifest can also cover different files.
5. Read every answer against its own `support`. Presenting an input under an operation grant, obtaining a resource decision, and checking the result are separate grounds for judgment. The T4 fixture can support both a lawful refusal at the resource boundary and a successful comparison of recorded lanes.

## Dispositions and scope

`SUPPORTED` means the stated records support the narrowly phrased answer under its comparison rule. `CONTRADICTED` means an identified source observation is incompatible with the scoped proposition under that rule. `HELD` identifies a premise that a competent source would need to supply. Every answer includes source grounds, including a held answer that cites the producer’s unresolved relationship. `missing_premise` is required for a held answer. The `CASE`, `CAMPAIGN` and `LEDGER` values apply per answer. A count across an entire campaign cannot identify an individual permit or establish a particular case-specific execution without an additional binding.

Machine checks can establish that cited coordinates exist, that their types agree with the fixture, and that keys resolve. The interpretation author remains responsible for the inference. In particular, a recorded zero is positive evidence about a count under the producer's coverage. An absent field, an unavailable archive, an unsupported schema, and a source field containing a literal null have different meanings. Claims requiring an unrecorded observation remain held or explicitly excluded. An archival comparison supplies no occurrence on an alternative physical target and no fresh replay.

## Receiver compatibility

The Turn A receiver accepts the exact envelope version and publisher profiles listed in `profile.json` for the pinned fixtures. In a future exchange, a producer could report full, partial or unsupported coverage for an obligation. Such capability responses would require an explicit extension of this profile. The retrospective profile records only the source-grounded findings the fixtures can support today.

A new source revision gets an explicit adapter review, even if field names appear unchanged. A renamed field requires the unit, boundary, denominator and claim scope to survive the mapping. A digest mismatch invalidates the offered source binding. An unsupported producer interpretation holds the affected conclusion. Independently grounded findings can still be read at their original scope. Keep historical bindings available under their original profile and model closure. A later edition can relate them through a separately scoped correspondence record.
