# UCM receiver observation runner

The observation runner is scoped to operator-selected UCM source. Native contract authoring, RSC correspondence and continuity have separately been observed against the pinned r036 source; see [integration profiles](../../docs/INTEGRATION_PROFILES.md). The runner does not admit native authority. A mutable branch URL is not a byte pin.

## Reproduce local construction

From a fresh CGRE extraction, verify before building. Install CGRE in an isolated environment, then run:

```
python -B VERIFY.py
python -m pip install .
python -B examples/receiver_demo.py --output ../receiver-fixtures
python -B -m unittest discover -s tests -v
```

The generated `../receiver-fixtures/native-exchange.json` preserves the UCM_UNBOUND subject. The standalone exchange is a distinct subject. `receiver-evidence.json` contains example replay evidence with explicitly synthetic metadata; never submit it as authenticated current-use evidence.

## Native RSC observation (operator-run; no live effects)

Use a disposable, already approved UCM **source checkout** containing `tools/ucm.py` and the RSC schema. First verify that checkout against its externally pinned release/commit and source inventory, under the native Pippi/host policy where available. Do not run an untrusted checkout. The local tree hash below is a supplementary byte pin, not a native release identity. `--inventory-only` does not execute receiver code:

```
python -B integrations/ucm/qualify_receiver.py --ucm-root PATH_TO_APPROVED_UCM_CHECKOUT --inventory-only
```

After establishing the external identity, supply the expected complete local tree root and the separate exchange root. The runner requires a new output directory outside the checkout; it captures exact stdout/stderr bytes and parsed output, checks the supplied schema, runs the documented UCM orientation and RSC calls and checks the receiver inventory afterward. It never requests a gateway effect or revision approval. The observation classifier recognizes documented native `status` values for admitted and refused cases; unrecognized verdicts remain held. The continuity worker runs the full native finite RSC court. Native schema validation alone does not establish native semantic admission. The runner always returns exit 3 on an observation result, even when all observed positives correspond. Do not retry with different rules until reconciling a refused run. An optional operator-provided AMCAS contract can be passed for separate `validate-amcas` / `compile-amcas` observation; that does not bind the CGRE subject by itself.

```
python -B integrations/ucm/qualify_receiver.py --ucm-root PATH_TO_APPROVED_UCM_CHECKOUT --expected-tree-root APPROVED_TREE_ROOT --exchange ../receiver-fixtures/native-exchange.json --expected-exchange-root EXCHANGE_ROOT --output ../cgre-native-observation
```

`report.json` and all invocation records are the handoff. No general direct `ucm.invoke` transport is implemented. Use the exact selected profile and ABI documented in the pinned native receiver when constructing the remaining requests. The runner is not a sandbox, and the host environment, interpreter and imported dependencies are not fully pinned by its tree hash. Use a disposable isolated host. Only local observation files are authorized by an explicit operator invocation. No automatic native execution or approval is added to CGRE.

## Native gate inventory

| Jurisdiction | What must be obtained and executed |
|---|---|
| UCM/RSC | Exact release and profile pins; 26 actual config decisions; native lint and subject admission |
| AMCAS | Actual native manifest and application contract initialization/compile; architecture fidelity and subject binding |
| UCL/Tessera/Native Proof | Supported lowering, proof checker bindings for each of the eight obligations; hold unsupported semantics |
| CCP/external evidence | Native external-tool adapter request validation; issuer, policy, schema, trust and freshness context; current-use decision |
| UGK/Gateway | Actual runtime and approved host scope; pure/effect classification; external approval for exact proposal, no production effects |
| Dependency Graph | Native schema and adapter, exact graph/snapshot/evaluation, compare expected impact, no reuse without closure |
| SMT/CBI/CM1/CM2 | Pin native implementation or explicitly declared projection; compare membership before preference and bounded reachability |
| Pippi | Existing project ID, exact journal head and current context; prepare/reconcile observations; no invented project/journal |
| SemCrys | Approved runtime and registry; pack/verify/unpack exact subject and compare bytes, no CSIL identity from local IDs |
| CMBA/THR/DKN | Native composite, separated commitment domains and actual external identity/custody pins; no relabeling of local hashes |
| Transtemporal | Native import of exact archives, reconstruction and rollback correspondence; live rollback remains held |

This table describes the complete native acceptance inventory, not a report that every operation is unexecuted. See the current support matrix for the bounded qualifications and remaining holds. A single operator observation packet can feed the next reconciliation; do not run effects merely to clear a test.

## Inspected public surfaces (not pinned source preimages)

- https://github.com/AblemanMosaic/mosaic-ucm
- https://github.com/AblemanMosaic/mosaic-ucm/blob/main/docs/REALIZATION-SPACE.md
- https://github.com/AblemanMosaic/mosaic-ucm/blob/main/docs/CAPABILITY-SURFACES.md
- https://github.com/AblemanMosaic/mosaic-ucm/blob/main/docs/EVIDENCE-INTEROPERABILITY.md
- https://github.com/AblemanMosaic/mosaic-ucm/blob/main/docs/ACTIVE-SURFACE-GUIDE.md
- https://github.com/AblemanMosaic/mosaic-ucm/blob/main/AGENT-ACCESS.md
- https://github.com/AblemanMosaic/mosaic-ucm/blob/main/PIPPI-AGENT-ACCESS.md
- https://github.com/AblemanMosaic/semcrys-core/blob/main/docs/STANDARD_CLI.md
