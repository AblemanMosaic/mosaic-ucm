# Turn 3 semantic namespace decision — ESA / ESR

Status: realized compatibility migration; no constitutional-law/schema/LEGEND move.

## Canonical vocabulary

- **ESA — Epistemic Situational Awareness**: a governed control property / SRSA axis concerning the system's bounded awareness of its epistemic and governance position.
- **ESR — Evidence Specification Registry**: a capability/evidence catalog describing realizations and evidence methods.

The two are different ontological kinds. ESR entries or evidence execution may inform an ESA assessment; neither the registry nor its measuring instruments establish ESA by their own existence.

## Realization

Canonical registry package and IDs are now:

- `ugk.cgp.esr`
- `CGP-ESR-*`

Historical Evidence Specification Architecture forms remain resolver-only aliases:

- `ugk.cgp.esa` -> canonical ESR API
- `CGP-ESA-*` -> corresponding `CGP-ESR-*`
- historical bare `Cap-*` IDs -> corresponding `CGP-ESR-*`

`ugk.core.esa`, `ESA-S-01`, `esa_selfcheck_gate`, and the SRSA `ESA` axis remain unchanged in identity because those surfaces already mean **Epistemic Situational Awareness**.

Historical artifacts are not rewritten. New canonical evidence must emit ESR identifiers.
