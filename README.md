# UCM v0.2.0-rc1

UCM gives applications a shared way to describe a computation, identify its inputs and account for its consequences. A provider can explain what it would do before an executor is allowed to do it.

This historical candidate preserves the T9 federation and the T10 integration of the Constitutional Computing Ontology (CCO). It includes the UCM r036 and r049 implementations from the v0.1 line. This is a retrospective release candidate for the previously unpublished v0.2 work.

## Discover CCO locally

From the checkout root with Python 3.12, run

~~~sh
cd federation-kit
python -B VERIFY.py
cd subject/federation
python -B provider_cli.py --provider CCO --distribution .. discover
~~~

The root verifier checks this export against its file list. Discovery returns the provider closure and an authority effect of NONE.

| Surface | What a caller can do |
| --- | --- |
| cco.query.v1 | Inspect a concept, project it and explain its relationships |
| cco.resource.v1 | Evaluate or replay a bounded case under a named profile |
| cco.receiver.v1 | Inspect a packet, trace its interpretation and export results |

Packet-bearing receiver requests require an independently supplied SHA-256. The provider operates locally. Execution rights belong to the governing application and gateway.

## Explore the implementation

Start with the [CCO workbench](federation-kit/subject/constituents/CCO/README.md), [provider implementation](federation-kit/subject/federation/cco_provider.py) and [integration contract](federation-kit/docs/CCO-INTEGRATION.md). The [source catalog](federation-kit/subject/SOURCE-CATALOG.json) records the constituent identities. The [qualification](federation-kit/evidence/QUALIFICATION.json) describes the builder's checks.

This edition preserves historical evidence. Paths in historical records describe the original build environment. The [handoff](federation-kit/HANDOFF.json) records the original candidate standing.

## Source verification

Run python -B VERIFY.py at the repository root. See [public export scope](PUBLIC-EXPORT.md) for omitted historical material and the scope of upstream checksums.
