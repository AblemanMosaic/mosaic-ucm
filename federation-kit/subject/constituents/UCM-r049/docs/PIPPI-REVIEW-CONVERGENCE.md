# P/PPI Review Convergence

Typed Review discovers defects and Program Graph selects work. Review
Convergence governs the boundary between them and a successor freeze. It exists
to prevent a sequence of individually reasonable repair packages from becoming
an unbounded serial review loop.

The phases are `DISCOVERY`, `DEFECT_FAMILY_MAP`, `SYSTEMIC_REPAIR`,
`INTERNAL_ATTACK`, `REPAIRED_SUBJECT_QUIET_PASSES`, `FREEZE_READY`,
`EXTERNAL_REVIEW`, and `TERMINAL`.

A candidate is not freeze-eligible until:

- every declared defect family is closed by a direct check across its adjacent
  surface denominator;
- every Program Graph acceptance case is closed by resolved evidence;
- every required Typed Review lane passes;
- every declared attack obligation passes;
- the configured quiet-pass window runs after the last candidate mutation on
  one exact candidate root, with no new or broadened findings.

Any mutation resets the quiet window. Unknown or incomplete coverage holds the
freeze. A convergence freeze is an information-only identity record: it grants
no publication, deployment, installation, execution, or acceptance authority.

A numbered successor review packet is itself governed work. Its builder must
consume a packaging-admission record derived from the exact convergence freeze.
Before that boundary, a packet may be emitted only when explicitly labelled as
diagnostic; it cannot claim candidate closure or advance the engineering
revision. Every tool execution used by a pass must resolve through carried
producer-inventory, command, environment, and semantic-output records.

Public adaptive routes:

- `pippi review-convergence-contract`
- `pippi review-convergence-policy REQUEST.json`
- `pippi review-convergence-evaluate REQUEST.json`
- `pippi review-convergence-freeze REQUEST.json`

The evaluation response includes bounded `agent_context`. While the freeze is
held, the agent must continue the current Program Graph and must not package or
dispatch a numbered successor merely because a local repair passed.
