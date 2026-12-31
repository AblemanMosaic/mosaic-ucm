# Querying a constitutional judgment

Suppose a compiler refuses oversized input. The source packet records the size of the input, its expected disposition and the outcomes of three native lanes. The Constitutional Resource Model lets a reviewer ask a different question about the same case. Did the process exhaust physical memory? A receiver can now recover the reason the answer is held, down to the precise fields the reviewer read.

```sh
python -B cco.py project M-RES
python -B cco.py explain T4.physical-memory
```

Read `result.judgment`. Its `disposition` is `HELD`. Its `observations` identify the measured bytes, documented ceiling and recorded lane outcome. Its `missing_premise` asks for a process or provider measurement of memory pressure, bound to the case and the relevant instant, with a stated measurement contract. An investigator can use that premise to ask the provider for a specific witness.

## Human commands and the agent ABI

| Command | Target and result |
|---|---|
| `discover` | Returns the edition catalog, all 172 GSM objects, twelve domain projections plus cross-cutting governance, and the twelve judgment IDs. Each projection gives its count of assigned judgments. |
| `inspect TARGET` | A stable GSM key or exact GSM address returns the full object and its cited source envelopes. A judgment ID returns its normalized record. |
| `project TARGET` | A projection key or exact address returns the projection, GSM objects with direct incoming links to it (including their relation names), and judgments explicitly assigned to it. An empty judgments list reports available coverage for this edition. |
| `explain ID` | Returns the normalized judgment, including source coordinates, rule, standing and missing premise, and the exact objects for its assigned projections. |

Each verb accepts `--edition`. The human commands default to judgment edition `r002`. Use an exact SHA-256 from a successful response to repeat a query. A stable judgment ID names the question across editions. The edition digest selects its interpretation. An exact GSM object address selects the object's content within the pinned GSM closure.

The file and stdin interface takes one UTF-8 JSON request. Supply the ABI, operation and edition. Supply a target for every operation except `discover`. For example, save this as `question.json` and run `python -B cco.py request question.json`. With `python -B cco.py request`, send the same JSON on stdin.

```json
{"abi":"cco.query.v1","op":"explain","edition":"r002","target":"T2.permit-join"}
```

A successful query exits with code 0 and emits one JSON object with `abi`, `op`, `edition`, `edition_digest`, `closure_sha256` and `result`. A well-formed held finding is a successful query. An unknown edition, unknown property of the request, unknown target or failed integrity check yields exit code 2 and a `QUERY_ERROR` envelope. A request with duplicate JSON names also fails. Machine clients should branch on exit status and structured fields. Canonical wire output uses UTF-8, sorted object keys, compact separators, and a single trailing LF.

The contract files are [request](../contract/query-request.schema.json), [response](../contract/query-response.schema.json) and [resolved judgment](../contract/judgment.schema.json). For offline schema validation register the resolved judgment schema under its declared ID, `urn:cco:judgment:v1`, when validating a response. The input IR uses the stable judgment IDs in [judgments-v1.json](../ontology_editions/judgments-v1.json).

## From question to source

| Judgment element | What a receiver can recover |
|---|---|
| Subject, operation, property | The ledger, case or campaign under review, the named operation of inquiry, and the specific property it tests. |
| Assumptions and obligation | The source-scoped conditions, question, required observation IDs and any additional premise required for a stronger conclusion. |
| Observations | Typed literal values bound to producer revision, archive digest, member digest and original field. JSON coordinates use pointers. Prose coordinates use a one-based line and zero-based character start. |
| Rule | The warrant the editor assigned, its digest and declarative predicates over the frozen observations. A rule checks specific archived claims within its stated scope. |
| Claim and disposition | The human-readable finding, its supported or held disposition, outstanding premise, informational standing and authority effect. |
| Provenance | The original Turn A fixture and answer pointer, its digest, the producer schema and archive, and projection assignments. Material added by a later judgment edition is identified by that edition's amendment. |

The same spelling can carry different source meanings. For example, `inspect C-GOML` returns *Governed Object/Model Language* in the GOORRT brief. `inspect C-GOML-JULY` returns *Governed Operational Modeling Layer* in the July draft. Each includes its source envelope. `inspect C-GSOL` resolves *Governed Semantic Operation Language* in its own source context.

## Reading and revising the declarative rules

Each entry in `judgments-v1.json` identifies an answer at a precise JSON Pointer in a frozen Turn A fixture. It names the subject, operation, property and assigned projections. The resolver obtains the remaining fields from the fixture and catalog, applies the selected edition's amendment, and evaluates each predicate. Every cited observation must occur as an operand, and each operand must resolve to that judgment's case. `equals` checks a literal JSON value, `same_as` compares two observed values, and `gt` compares an observed integer with an integer bound. For example, the integer zero and the boolean false retain separate meanings.

The predicates check the reading against this finite corpus of authored judgments. The source of the disposition and the missing premise is its identified fixture answer. To introduce a different reading, create a new edition, give it a parent digest, pin its inputs, and register its manifest hash. Read the earlier and later editions separately before using a new rule. The consuming client can retain the workbench Git revision for the precise implementation and the edition digest for the precise interpretation data.

## Replaying an interpretation after a change

```sh
python -B cco.py explain T4.frontend-refusal --edition r001
python -B cco.py explain T4.frontend-refusal --edition r002
```

Both responses read the same compiler case, `aggregate_input_boundary`, in Turn 4 R003. Both support the three recorded frontend refusals. Edition `r002` adds the observed boolean `false` at `cases.json#/96/interpreter_selected` and a predicate that requires this field before the claim reports the case's interpreter selection. Edition `r001` retains its six original supporting observations and its original rule. The other eleven judgment records are identical across these editions. This is an amendment to the workbench's reading of an archived occurrence. Its standing remains `INFORMATION_ONLY` and authority effect `NONE`.

To compare a selected edition against the original three producer ZIPs, place the exact files named by `evidence/catalog.json` in one directory. The source comparison is a separate local verification command.

```sh
python -B cco.py check-sources /path/to/compiler-packets --edition r002
python -B -m unittest discover -s tests -v
```

A routine query uses the pinned, bundled extracts. The source comparison opens the producer archives and checks the selected values in place. The receipt records the outcomes separately. These checks execute zero compiler workloads.
