# CCO integration boundary

CCO is a UCM application/provider with its own identity. It does not become
the UCM constitutional kernel merely because UCM can route to it.

## Integrated surfaces

| Surface | ABI | Operations | UCM route |
|---|---|---|---|
| Query | `cco.query.v1` | discover, inspect, project, explain | `cco.query` |
| Resource | `cco.resource.v1` | profiles, cases, evaluate, replay | `cco.resource` |
| Receiver | `cco.receiver.v1` | profiles, ingest, explain, trace, export | `cco.receiver` |

All are read-only/local under this candidate. CCO results grant no authority,
and live effect routes remain governed by the existing UCM/UGK/Pippi/CCP
boundaries.

## Realization typing

- **Portable Python reference:** implemented; standard library; no network or
  subprocess requirement inside CCO.
- **Native control:** compatible with UCM's existing fenced Python worker under
  native scheduler/composition control.
- **C backend:** `NOT_JUSTIFIED_BY_CURRENT_ACCEPTANCE_CASE`. A future C backend
  requires a measured bottleneck or a consumer that cannot host the portable
  provider, plus correspondence tests against the Python reference.

This separation prevents “native” from laundering three different claims:
native orchestration, native provider implementation, and semantic parity.

## Identity and custody

The provider contract binds the exact CCO Turn F r001 commit, workbench
archive, compiler-integration archive, and GSM closure. `closure` verifies the
expanded constituent bytes. `run` binds the request and result; `verify`
recomputes them; `compare` compares semantic results without granting standing.
Receiver operations that name a packet require its independently supplied
SHA-256 before CCO sees it.

## Nonclaims

- CCO and UCM identities are not merged.
- Provider discovery is not provider admission.
- Builder qualification is not independent review.
- No publication, installation, key use, or live effect is authorized.
