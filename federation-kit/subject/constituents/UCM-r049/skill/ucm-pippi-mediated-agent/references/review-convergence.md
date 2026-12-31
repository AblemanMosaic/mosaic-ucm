# Review convergence

Use review convergence when findings have begun to arrive serially across
successor packages, when a repeated boundary family recurs, or before claiming
that a substantial repair campaign is ready to freeze.

1. Keep the last delivered subject immutable.
2. Map findings into defect families and adjacent affected surfaces.
3. Record direct acceptance cases and repair work in the Program Graph.
4. Record each candidate change in the append-only mutation journal. Never
   accept a caller-supplied mutation counter.
5. Resolve every closed family, case, and lane to a carried tool execution or
   receipt. The tool execution must carry and cross-bind producer inventory,
   command, environment, and semantic-output support records. A check label,
   exit code, or hash of `label:PASS` is not evidence.
6. Run every applicable Typed Review lane. Record each declared mutation attack
   as an observation with its expected and observed typed refusal; an attack ID
   alone does not establish that it ran.
7. After the last mutation, run the configured quiet-pass window on the same
   exact candidate root.
   The passes must form one predecessor chain and each execution must bind its
   producer artifact, inputs, environment class, exit code, and semantic result.
8. Keep elapsed time, local paths, and raw console output in diagnostic records
   outside semantic evidence roots.
9. Call `review-convergence-evaluate`. If it returns `FREEZE_HELD`, continue the
   existing campaign; do not create a successor package.
10. Call `review-convergence-freeze` only when the evaluation is
   `FREEZE_READY`. The resulting record is not publication or effect authority.
11. Derive a packaging-admission record from that exact freeze before building
    a numbered successor review packet. A held-subject packet must be labelled
    diagnostic and cannot advance the engineering revision.

Every P/PPI result is a context-injection boundary. Preserve the returned
`agent_context`, especially its incomplete denominators and reminder not to
package a successor while held.
