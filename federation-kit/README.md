# UCM v0.2 T10 frontier and CCO integration candidate

This private `UCM02.T10.R001-CANDIDATE` continues the exact verified
`UCM02.T9.R001` source without changing its public version or modifying the
sealed ClaudeWork intake. It has two bounded purposes:

1. record the current ClaudeWork session-owned system frontiers as typed,
   independently recomputable heads; and
2. integrate CCO's complete query, resource, and receiver surfaces as one
   first-class UCM v0.2 federation provider.

## Capability surface

- `federation/provider_cli.py --provider CCO`: common `discover`, `closure`,
  `reconstruct`, `run`, `verify`, and `compare` operations;
- `federation/federation_bootstrap.py discover`: public federation discovery
  includes the rooted CCO provider contract;
- the existing provider catalog and orchestration registry bind
  `cco.query.v1`, `cco.resource.v1`, and `cco.receiver.v1`;
- packet-bearing receiver requests require a caller-supplied exact SHA-256;
- `registry/CLAUDEWORK-SYSTEM-HEADS.json` identifies 25 current system heads
  while keeping locators, identities, versions, and authority separate.

The portable reference realization is standard-library Python. Existing UCM
native scheduler/composition kernels can route to it through the bounded
fenced-Python worker. A C backend is intentionally **not claimed**: no current
acceptance case demonstrates that a separate native C implementation is
needed.

## Verify

```text
python tools/build_frontier_registry.py
python -m unittest discover -s tests -v
cd subject/federation
python -m unittest discover -s tests -v
python provider_cli.py --provider CCO --distribution .. discover
```

See `docs/CCO-INTEGRATION.md` for the exact boundary and
`program/PROGRAM.json` for the acceptance denominator.

## Constitutional status

This candidate is informational and effect-free. It does not merge system
identities, admit a provider, grant capabilities, authorize publication,
install software, or change a public version. Candidate qualification is
builder evidence, not independent review or current-use authority.
