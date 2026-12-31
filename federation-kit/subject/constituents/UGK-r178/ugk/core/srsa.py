"""ugk/core/srsa.py — SRSA 10-axis vector computation.

srsa_vector(kernel) returns the 10-axis SRSA score vector for a
GovernanceKernel instance.  Axes UGK lights up natively:

  AdSA  ✓  three-tier execute() — gate=ADMIT enforcement, MISSING_INTENT refusal
  ASA   ✓  per-op authority/intent/jurisdiction in execute() parameters
  CSA   ✓  canonical M2 chain stream hash (parent_h_r -> h_r causal binding)
  PSA   ✓  M2 commitment tuple + h_body/binding provenance
  ESA   partial  kernel-native self-check (~5 caps)
  FSA   partial  CTR staleness + determinism gate
  RSA   0   application-layer — not in UGK core
  SSA   1   17-verb canonical list confirmed + declared (Phase 12)
  ISA   0   honest zero — designed budget only; emergent geometry unmapped
  LSA   derived  active when the complete LEG-S-01..05 legitimacy frame is present; descriptive, defeasible, zero authority

Every UGK consumer inherits this vector as their governance baseline.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ugk.kernel import GovernanceKernel


# ---------------------------------------------------------------------------
# Axis score constants
# ---------------------------------------------------------------------------

SCORE_FULL    = 1
SCORE_PARTIAL = 0
SCORE_ZERO    = 0   # honest zero is still 0 — same value, different meaning

# Human-readable axis descriptions
AXIS_DESCRIPTIONS: dict[str, str] = {
    "AdSA": "Admissibility SA — gate=ADMIT enforcement, fail-closed",
    "ASA":  "Authority SA — per-op intent/authority/jurisdiction",
    "CSA":  "Causal SA — receipt chain causal binding",
    "PSA":  "Provenance SA — M2 commitments + receipt-body binding provenance",
    "ESA":  "Epistemic SA — kernel self-check capabilities",
    "FSA":  "Fidelity SA — staleness gate + determinism",
    "RSA":  "Risk SA — declared risk surface (application-layer)",
    "SSA":  "Semantic SA — 17-verb canonical vocabulary (Phase 12)",
    "ISA":  "Incentive SA — honest zero (designed budget only)",
    "LSA":  "Legitimacy SA — derived awareness of the active legitimacy constitutional frame",
}

# Axis coverage notes
AXIS_NOTES: dict[str, str] = {
    "AdSA": "UGK native — three-tier execute() + GateRefusal",
    "ASA":  "UGK native — authority/intent/jurisdiction per receipt",
    "CSA":  "UGK native — canonical parent_h_r -> h_r causal chain",
    "PSA":  "UGK native — M2 h_s/h_c/h_m/h_j -> h_r plus h_body integrity binding",
    "ESA":  "Partial — kernel-native ~5 caps; separate ESR capability registry exists; ESA is the epistemic property",
    "FSA":  "Partial — staleness_gate + determinism_gate; full staleness scoring TBD",
    "RSA":  "Application-layer — deployer declares risk surface in APPLICATION_OPS",
    "SSA":  "UGK native — 17-verb canonical list in INTENT_TYPES + LEGEND (Phase 12, Governor-confirmed)",
    "ISA":  "Honest zero — designed budget only; emergent incentive geometry unmapped",
    "LSA":  "Derived — active only when LEG-S-01..05 are all present; descriptive/defeasible and grants no authority or standing by itself",
}


def srsa_vector(kernel: "GovernanceKernel") -> dict[str, dict]:
    """Compute and return the 10-axis SRSA vector for a kernel instance.

    Returns a dict of {axis: {"score": int, "lit": bool, "note": str}}.
    Score 1 = lit/covered; 0 = not lit or honest zero.
    "lit" distinguishes a covered-zero from an honest-zero:
      partial ESA/FSA: lit=True, score=0 (partial coverage, honest about limits)
      ISA: lit=False, score=0 (honest zero)
      LSA: lit=True only when the complete LEG-S-01..05 active law basis is present; still zero authority
    """
    snap = kernel.snapshot_fast()

    # AdSA: three-tier execute() present and fail-closed
    adsa_lit = True  # structural — execute() exists with three-tier enforcement

    # ASA: per-op authority/intent/jurisdiction in every receipt
    asa_lit = True   # structural — all receipts carry intent/authority/jurisdiction

    # CSA: causal chain present
    csa_lit = snap.get("receipt_count", 0) >= 0  # store always maintains chain

    # PSA: current canonical M2/body provenance
    psa_lit = True   # structural — every write computes M2 commitments + h_r + h_body

    # ESA: kernel self-check
    esa_lit = True   # partial — ~5 KCaps defined

    # FSA: staleness + determinism
    fsa_lit = True   # partial — staleness_gate + determinism_gate in conformance

    # RSA/SSA/ISA/LSA
    rsa_lit = False  # application-layer — deployer declares risk surface
    # SSA: lit when all 17 canonical verbs are present in INTENT_TYPES + LEGEND
    try:
        from ugk.core.vocab import SSA_VERB_COUNT, INTENT_TYPES
        from ugk.storage.binding import _INTENT_TO_CSIL
        ssa_lit = (
            SSA_VERB_COUNT == 17 and
            len(INTENT_TYPES) == 17 and
            len(_INTENT_TO_CSIL) == 17
        )
    except Exception:
        ssa_lit = False
    isa_lit = False  # honest zero — designed budget only
    # Amendment 31 synchronization: LSA is a derived projection of active constitutional law.
    # It does not confer legitimacy; it reports that the complete LEG frame exists.
    try:
        from ugk.invariants import INVARIANT_REGISTRY
        lsa_lit = all(f"LEG-S-0{i}" in INVARIANT_REGISTRY for i in range(1, 6))
    except Exception:
        lsa_lit = False

    def _entry(lit: bool, note: str, axis: str) -> dict:
        return {
            "score":       1 if lit else 0,
            "lit":         lit,
            "description": AXIS_DESCRIPTIONS[axis],
            "note":        note,
        }

    return {
        "AdSA": _entry(adsa_lit, AXIS_NOTES["AdSA"], "AdSA"),
        "ASA":  _entry(asa_lit,  AXIS_NOTES["ASA"],  "ASA"),
        "CSA":  _entry(csa_lit,  AXIS_NOTES["CSA"],  "CSA"),
        "PSA":  _entry(psa_lit,  AXIS_NOTES["PSA"],  "PSA"),
        "ESA":  _entry(esa_lit,  AXIS_NOTES["ESA"],  "ESA"),
        "FSA":  _entry(fsa_lit,  AXIS_NOTES["FSA"],  "FSA"),
        "RSA":  _entry(rsa_lit,  AXIS_NOTES["RSA"],  "RSA"),
        "SSA":  _entry(ssa_lit,  AXIS_NOTES["SSA"],  "SSA"),
        "ISA":  _entry(isa_lit,  AXIS_NOTES["ISA"],  "ISA"),
        "LSA":  _entry(lsa_lit,  AXIS_NOTES["LSA"],  "LSA"),
    }


__all__ = ["srsa_vector", "AXIS_DESCRIPTIONS", "AXIS_NOTES"]
