# Security and trust boundaries

CGRE is a research reference engine, not a hardened hostile-input sandbox or access-control service. Logical work limits do not bound wall time, all CPU/memory use or host effects. The CLI's JSON cap is not a security boundary. The Python API assumes trusted callers. Native libraries must be trusted, locally selected by an operator and byte-pinned; a digest does not authenticate provenance or prevent path replacement races. C callers must supply valid, disjoint structures.

Standalone computation grants no external capabilities. A model, plan, PASS response, certificate, receipt, CMBA binding, checkpoint or historical approval is not current-use permission. The engine cannot apply authority revisions. Native workers are explicit qualification tools, not autonomous provider deployment or production migration. Unknown outcomes require reconciliation, never automatic retries.

For a discovered defect, report a minimal non-sensitive reproduction, candidate/source identity, expected versus observed behavior and impact privately to the repository owner. Do not post credentials or confidential evidence. No formal vulnerability disclosure channel or production security support commitment has yet been established.
