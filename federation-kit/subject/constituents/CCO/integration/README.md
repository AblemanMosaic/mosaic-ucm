# Turn F · A fresh compiler exchange

Two processes ran the direct Linux x86-64 linker built from Constitutional Compiler T4 R003, commit `a024f14fc08f195d978d163ae5e06cbdb8d9b957`. The compiler operator and CCO receiver selected this lane because its framed-input limit gives the resource model a meaningful, observable refusal. Each process received an original T4 subject under a newly issued attempt ID. A separate reader examined the same process evidence. All three roles worked inside one engineering session.

| Case | Before execution | What the native process did | Bounded conclusion |
|---|---|---|---|
| `one` | Supply a 1,413-byte request and predict the exact linked frame | Exit 0, 1,453 bytes on stdout, empty stderr | The claimed linked artifact matched byte for byte |
| `aggregate_input_boundary` | Supply a 621,214-byte request under the 524,288-byte ceiling | Exit 1, empty stdout and stderr | The direct ABI identifies this stop as `INPUT_REFUSED / INPUT_LIMIT`. That refusal satisfies the obligation |

## Review the sealed exchange

From the workbench or the extracted integration kit, run the following command with Python 3.9 or later. It reads the recorded evidence and prints a verifiable receipt.

```sh
python -B integration/verify.py
```

The pre-run obligation, subjects, ABI, image, build record and executable were committed at `68f18e69327bd088f8fa59f0c421b2104adadec3` before either launch. The workbench Git bundle preserves that checkpoint under `cco-turn-f-obligation-r001`. The occurrence manifest identifies both attempts, commits to their file contents and identifies the readback from the compiler's own driver. Process times come from the local capture host. The Git sequence and pins establish the local evidence chain. These records have no external signature or release standing.

The compiler operator rebuilt the ELF through the official source entry point. The rebuilt executable, image and build receipt matched the archived identities. The exact operator instrumentation is retained as `provenance/operator-capture.py.txt`. The direct driver ran the executable on each stdin and the operator recorded the actual exit and both streams. The compiler's hosted reference model computed its prediction separately for each request. Its full result agreed with the native driver on both attempts.

The CCO receiver interprets each raw return code and stream under the bound ABI, compares the result with the producer reference and the frozen expectation, and reports its disposition. An empty stream has its own file and digest. A missing stream leaves that claim held. A changed file under an existing digest fails integrity. The separate reader checked the process results directly against the original compiler evidence and examined the successful binary frame. The source of the refusal reason is the native stop table. The refused process wrote zero bytes, including on stderr.

## Ontology correspondence

| Projection | Meaning in this exchange |
|---|---|
| Compiler (`M-CMP`) | The governed operation is the pinned linker applied to an exact framed subject. Its two observed transitions are completion with a linked frame and refusal with zero output. |
| Resource (`M-RES`) | The resource property is the number of framed input bytes supplied to this linker under its versioned input limit. The larger case is 96,926 bytes above that limit. Actual peak process memory requires a separate measurement. |
| Evidence (`M-EVI`) | The raw output and exit status belong to a named process attempt. The receiver records their correspondence with the obligation. Different attempts may observe identical bytes. |

In GOML terms, the request bytes, executable and linked artifact each have an identity. In GSOL terms, each invocation binds a subject to an attempted transition and an expected result. The 621,214 bytes name the supplied request size. The process can stop reading as soon as it detects the excess.

The receipt exposes separate workbench-local subject, correspondence and occurrence identities. The subject identity covers the source commit, executable and ordered input identities. The correspondence identity binds the pre-run obligation, interpretation code, ABI and ontology closure. The occurrence identity binds the fresh process manifest and its transitively referenced observations. The original compiler archive retains its own identity and historical occurrences.

## Scope and follow-through

The engineering roadmap ends with this bounded exchange. Live UGK enforcement would need a grant and a provider-side witness bound to the same attempt. A claim about resource custody would additionally need provider evidence for the guarded mutation. Independent acceptance and installation or release admission remain with their respective authorities. The historical Turn E hold register is preserved in `qualification/outstanding.json`; the Turn F receipt settles its fresh-integration item at this pinned lane only.

## Reproduce from both source histories

The integration kit includes the two Git bundles and the four original evidence archives. From its extracted top-level folder, the following commands reconstruct the source reader's original evidence comparison. The compiler source can stay read-only for this check.

```sh
git clone --branch cco-turn-f-r001 bundles/CCO_Workbench_Turn_F_r001.bundle ../cco-turn-f
git clone --no-checkout bundles/MCCT-MATURITY-T4-R003-STANDALONE.bundle ../compiler-t4
git -C ../compiler-t4 checkout --detach a024f14fc08f195d978d163ae5e06cbdb8d9b957
python -B integration/source_readback.py --workbench ../cco-turn-f --compiler ../compiler-t4 --archive originals/MCCT-MATURITY-T4-R003-EVIDENCE.zip
```

The computed JSON reproduces `integration/independent-readback.json`. The original reader received an incidental indication of the overall outcome before its calculation and derived the individual judgments from the native records. The run supplies a separate source calculation within the same engineering domain.

To create two **new** process observations on Linux x86-64, give the reproducer the clean compiler checkout and a fresh output directory. This command assigns new attempt IDs, freezes their obligation, rebuilds the linker, runs both cases, and returns both compiler and CCO judgments.

```sh
python -B integration/reproduce.py --compiler ../compiler-t4 --out ../turn-f-new-run
```
