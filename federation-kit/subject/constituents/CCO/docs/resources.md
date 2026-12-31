# Resource contracts and reference evaluation

A grant to write answers one question. A valid predecessor, an unexpired lease and an available output slot answer others. Turn C gives each a visible consequence in a small executable model. The public interface accepts an arbitrary well-formed trace under either of two profiles. It returns structured judgments and an observer's final state.

## Run a case

```sh
python -B cco.py resource-cases
python -B cco.py resource-replay custody-contention
python -B cco.py resource-evaluate resources/cases/custody-unresolved.json
python -B cco.py request resources/cases/byte-evidence.json
```

`resource-evaluate -` and `request -` read a single UTF-8 JSON document on stdin. Start a custom trace by editing a **copy** of a case and evaluating it. Named replay reads the release fixture and verifies the exact expected result. A valid refusal or hold exits 0. Malformed input, an unknown profile, or a mismatched release pin exits 2 and returns an error without partial outcomes. JSON integers for ticks, epochs and quantities must use integer tokens. Equal ticks execute in array order.

The `cco.resource.v1` input has four top-level fields, `abi`, `profile`, `resource` and `steps`. The schemas for [byte ceilings](../contract/byte-ceiling.schema.json), [versioned outputs](../contract/versioned-output.schema.json) and [results](../contract/resource-result.schema.json) are included. The runtime checks additional semantic constraints, such as monotone time. `resource-profiles` exposes the GOML object/state bindings, GSOL operation conditions, ontology closure, constituent digests and profile identity. These are local bindings to the GOORRT meanings of GOML and GSOL. Inspect their respective source claims with `inspect C-GOML` and `inspect C-GSOL`.

A successful response identifies the profile digest, case digest, ontology closure and reference mode. Each step names its operation, machine code, disposition, evidence pointers into the request, and any missing premise. `SATISFIED` applies to the operation named in that row. For instance, reconciliation can succeed by establishing a write never committed. The retried write then returns `WRITE_NOT_COMMITTED`. An open premise produces `HELD`. An established prohibition produces `REFUSED`. Results carry `INFORMATION_ONLY` standing and authority effect `NONE`.

## Byte ceiling

The resource fixes identity, revision, stage, unit and inclusive ceiling. Every fact names its source and binds to a subject, revision, stage, unit and attempt. Each check supplies an actor and the modeled authority standing for that attempt. The output preserves the byte and authority findings even when one of them determines the joint result.

| Evidence offered | What can follow |
|---|---|
| Declaration of a quantity | Attributes a claim to its source. Actual use remains open. |
| Upper bound with named, accepted assumptions | Establishes compliance if that bound fits the ceiling. A bound above the ceiling leaves actual use open. |
| Provider capacity commitment | Describes modeled available capacity. The check still needs grounds for the quantity consumed. |
| Scoped observation | Allows direct comparison at the measured stage. Exactly at the ceiling satisfies the profile. |

An observed excess suffices for a resource refusal even if the authority premise is unknown. A denied grant suffices for refusal even if the byte quantity fits. Incompatible observations or an observation inconsistent with an applicable upper bound hold the byte question for correction. The fact assessment identifies any wrong scope or missing assumption. A `GRANTED` input is a premise supplied to the reference check. It grants no live capability.

The original Turn 4 R003 case `aggregate_input_boundary` supplies 621,214 **frontend input** bytes against a 524,288-byte ceiling. Turn 6 R002 records a **backend request** of 524,221 bytes with 67 bytes of headroom. Their source coordinates and different revisions are in [the compiler anchors](../resources/compiler-anchors.json). The synthetic byte fixture reuses the Turn 4 quantities under its own modeled authority. For the original record and its scope, run `python -B cco.py explain T4.frontend-refusal` and `python -B cco.py explain T4.physical-memory`. A claim about physical RAM still requires a case-bound measurement of memory pressure.

## Versioned output

The resource identifies one provider, output, starting version, and modeled grant intervals. GOML describes the version, current custodian, lease epoch, expiry and unresolved attempt. The GSOL operations are `acquire`, `release`, `write` and `reconcile`. At the mutation boundary the single-provider model checks the current grant, actor, epoch, expiry and expected predecessor together. A real provider must implement equivalent atomic checks to claim this guarantee. Each lease or grant is valid from its inclusive start to its exclusive end. Ticks are logical. Expiry is evaluated before each step at its tick.

| Event in `custody-contention` | Result |
|---|---|
| B acquires the output at C8. A also has a grant and requests the busy output. | A is refused with `CUSTODY_CONFLICT`. B retains its epoch. |
| B conditionally publishes C9, then releases. A acquires with a fresh epoch and presents C8 as predecessor. | A is refused with `STALE_PREDECESSOR`. The head remains C9. |
| A presents C9 and requests C10 under its current epoch. | The conditional write commits. An exact retry of B's prior attempt reports its earlier decision and leaves C10 in place. |

Committed version identities are unique within the trace. A new acquisition creates a fresh epoch even for the same actor. Acquiring an already occupied resource does not renew its lease. The model accepts a fresh write only with a current grant and valid custody. After a grant expires an owner can read the recorded result of its exact earlier attempt. Write-attempt identity binds the actor, epoch, predecessor and proposed version within this provider and output. A different payload under the same attempt ID is refused.

### When the reply is lost

In `custody-unresolved`, A expected C8 and proposed C9. Its acknowledgment was lost. The state reports `version: null`, `last_confirmed_version: "C8"` and the pending attempt ID. Additional attempts cannot advance the head while that result is unresolved. Repeating a write, expiry of its lease, and the passage of time cannot establish its outcome.

A matching terminal attempt record must name the provider, output, attempt, actor, epoch, predecessor and proposed version. A terminal positive establishes C9. A terminal negative establishes that the prior head survived. Either can settle after expiry. An unmatched witness leaves the attempt pending. A later contradictory witness yields a held dispute with both records cited. This profile retains the first accepted settlement as its modeled head pending review of the contradiction. The witness is supplied data in this reference evaluator. Admission and authentication of real provider evidence belong to its receiver.

## Reproduce the release

```sh
python -B -m unittest discover -s tests -v
python -B cco.py resource-check-sources /path/to/original-compiler-packets
```

The second command verifies the two named archive hashes, four member hashes and four native coordinates. It runs zero compiler workloads. Local resource replay requires only the files in the checkout.

[The release manifest](../resources/release.json) binds each profile and all seven reference inputs and results. A case or result digest is SHA-256 over sorted-key, compact UTF-8 JSON, without a trailing newline. A profile digest uses the same encoding over the complete profile record before adding its own `profile_sha256`. It binds the source-scoped ontology mapping, implementation, both schemas, common evaluator code and closure. Pin the Git revision alongside these values to replay the complete implementation.
