"""ugk/conformance/srsa_vector_gate.py — SRSA-S-01: valid 10-axis SRSA vector from kernel."""


def run():
    from ugk.kernel import GovernanceKernel
    from ugk.core.srsa import srsa_vector, AXIS_DESCRIPTIONS
    fails = []

    k = GovernanceKernel()
    k.open_session()
    vec = srsa_vector(k)

    required_axes = ("AdSA", "ASA", "CSA", "PSA", "ESA", "FSA", "RSA", "SSA", "ISA", "LSA")

    if len(vec) != 10:
        fails.append(f"SRSA vector has {len(vec)} axes, expected 10")

    for axis in required_axes:
        if axis not in vec:
            fails.append(f"SRSA vector missing axis: {axis}")
            continue
        entry = vec[axis]
        if "score" not in entry:
            fails.append(f"Axis {axis}: missing 'score' field")
        if "lit" not in entry:
            fails.append(f"Axis {axis}: missing 'lit' field")
        if "note" not in entry:
            fails.append(f"Axis {axis}: missing 'note' field")
        if not isinstance(entry.get("score"), int):
            fails.append(f"Axis {axis}: score is not int")

    # Lit axes (UGK native): AdSA, ASA, CSA, PSA must be lit
    for lit_axis in ("AdSA", "ASA", "CSA", "PSA"):
        if lit_axis in vec and not vec[lit_axis]["lit"]:
            fails.append(f"Axis {lit_axis} should be lit (UGK native) but lit=False")

    # Current receipt semantics must be reflected in the situated-awareness projection.
    csa_note = vec.get("CSA", {}).get("note", "")
    psa_note = vec.get("PSA", {}).get("note", "")
    if "parent_h_r" not in csa_note or "h_r" not in csa_note:
        fails.append("Axis CSA must describe the current parent_h_r -> h_r chain")
    if "h_r" not in psa_note or "h_body" not in psa_note:
        fails.append("Axis PSA must describe current M2 h_r + h_body provenance")

    # ISA remains an honest zero. LSA is derived from the complete active LEG-S-01..05 frame.
    if vec.get("ISA", {}).get("lit"):
        fails.append("Axis ISA is an honest zero but lit=True")
    from ugk.invariants import INVARIANT_REGISTRY
    expected_lsa = all(f"LEG-S-0{i}" in INVARIANT_REGISTRY for i in range(1, 6))
    if vec.get("LSA", {}).get("lit") != expected_lsa:
        fails.append(f"Axis LSA lit={vec.get('LSA',{}).get('lit')} but active LEG frame implies {expected_lsa}")
    if expected_lsa:
        note = vec.get("LSA", {}).get("note", "").lower()
        if "derived" not in note or "no authority" not in note:
            fails.append("Axis LSA must declare derived/zero-authority boundary")

    ok = not fails
    lit_axes = [ax for ax in required_axes if vec.get(ax, {}).get("lit")]
    return ok, (
        f"SRSA-S-01: 10-axis vector complete; lit={lit_axes}; "
        f"honest zeros={{ISA}}; LSA_derived={vec.get('LSA',{}).get('lit')}." if ok else "; ".join(fails)
    )


if __name__ == "__main__":
    ok, detail = run()
    print(f"srsa_vector_gate: {'PASS' if ok else 'FAIL'}  {detail}")
