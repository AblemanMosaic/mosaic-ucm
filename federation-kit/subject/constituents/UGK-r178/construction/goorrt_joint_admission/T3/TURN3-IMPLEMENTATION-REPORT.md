# Turn 3 — UGK Joint-Admission / Effect-Coupling Implementation Report

Status: **REFERENCE INTEGRATION IMPLEMENTED; TURN-4 ADVERSARIAL CLOSURE RESERVED**

## Bound inputs
- UGK v0.2.1/r175 baseline: `b5430a200f91efb9c31e4cabb547a6fb30b03db8c32a1743f2b519740725afdc`
- Turn-1 legislation package: `6eb920aa54ae2b17143a1a9d1b1c44fc8c778b2fa61f7bc3ce0f5f9078483748`
- Turn-2 semantic candidate: `44995e6e682c8c3f22fc70811062c4552f4d10034f2c5e74d72305416b4724a0`
- Turn-2 handoff: `536d19a8f08ef687da8e7cd0910fceffc31e39f371b1731e68365d31a8bb9b9d`

## Realization
Turn 3 adds a protected joint-admission seam to r175 without changing release/version identity. It realizes one-chain semantic transition receipts, symmetric authority freshness/defeaters, conservative effect composition, subject-fibered joint admission, bounded check-to-effect revalidation, finding→plan→effect receipt linkage, petition/escalation, and derived ESA/SRSA/EXPLAIN_NEXT projections.

The implementation root is `ad3faffb3af9d38d82d2acb89c0307c904f95184e5e65ea1e5d0e63d526f77e7`. Four Turn-3 courts are exact-bound; projection soundness, calibration, and global reachability/model checking remain reserved for Turn 4.

## Boundary
The private in-process verification/governed-execution seals are API/conformance choke points only. They are not OS/process isolation or secret capabilities; same-process adversarial introspection remains under UGK CR-02/CR-04. Generic legacy `kernel.execute()` remains explicitly outside the Turn-3 product-law standing claim pending Turn-4 bypass/reachability analysis.

## Evidence discipline
Successful effects carry `effect_success_epistemic_standing=NONE`. GOORRT findings/proposals/frontiers retain zero authority and are recomputed/verified before use. Caller-supplied epistemic/authority/frontier wrappers and caller-supplied court roots have zero admission standing at the normal API boundary.
