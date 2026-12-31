"""PED-S-02/CGP cold-boot orientation acceptance. GATE_GROUP = "structural"

Proves the `ugk orient` view is deterministic/source-bound, zero-authority,
explicit about unavailable deployment state, and routes agents toward evidence
rather than laundering navigation into standing or effects.
"""
from __future__ import annotations


def run():
    import contextlib, io, json, tempfile
    from pathlib import Path
    from ugk.orientation import build_orientation
    from ugk.cli import main as cli_main
    fails=[]

    a,err_a=build_orientation(template_id="generic")
    b,err_b=build_orientation(template_id="generic")
    if err_a or err_b: fails.append("generic source-only orientation unexpectedly errored")
    if a != b: fails.append("orientation is not deterministic for identical sources/inputs")
    if a.get("schema") != "ugk.agent-orientation.v1": fails.append("orientation schema mismatch")
    p=a.get("projection",{})
    if p.get("authority_effect") != "NONE" or p.get("standing_effect") != "NONE" or p.get("effect_authority") != "NONE":
        fails.append("orientation projection widened authority/standing/effect authority")
    topo=a.get("system_topology",{})
    if topo.get("subsystem_count") != 19: fails.append(f"expected 19 subsystems, got {topo.get('subsystem_count')}")
    if topo.get("concept_count") != 22: fails.append(f"expected 22 concepts, got {topo.get('concept_count')}")
    if "scale" not in topo.get("dormant_or_opt_in_subsystems",[]): fails.append("orientation does not expose dormant Scale")
    evid=a.get("evidence_topology",{})
    if evid.get("machine_capability_count") != 38: fails.append("orientation capability count drift")
    if len(evid.get("declared_no_native_ugk_realization",[])) != 20: fails.append("orientation consumer-realization boundary drift")
    required_nonclaims={
        "discoverable != realized","evidence != admission","CTR coverage != satisfaction",
        "HeadlessRunner PASS != authority","ESA/SRSA projection != permission","projection != law",
        "environment profile != truth condition","release identity in subject != external mint/publication standing",
    }
    if not required_nonclaims <= set(a.get("important_nonclaims",[])): fails.append("orientation critical nonclaims incomplete")
    moves={m.get("move"):m for m in a.get("lawful_next_moves",[])}
    if moves.get("govern_effect",{}).get("authority_required") is not True: fails.append("govern_effect not marked authority-required")
    if "hold" not in moves: fails.append("HOLD missing from lawful frontier")
    if a.get("identity_and_publication",{}).get("publication_standing") != "EXTERNAL_PROVENANCE_REQUIRED":
        fails.append("orientation self-asserts or obscures external publication standing")

    tooling=a.get("release_tooling",{})
    if tooling.get("current_successor_continuity_gate") != "tools/grbsa/r178_successor_continuity_gate.py":
        fails.append("orientation does not route current release continuity to r178 gate")
    superseded={x.get("path"):x for x in tooling.get("historical_superseded_tools",[])}
    if superseded.get("tools/grbsa/successor_continuity_freeze_gate.py",{}).get("status") != "HISTORICAL_SUPERSEDED_FOR_CURRENT_R178":
        fails.append("orientation does not mark historical r177 freeze gate superseded")

    # Historical r177 freeze gate must self-identify as superseded rather than false-alarm on r178.
    try:
        import importlib.util
        gp=Path(__file__).resolve().parents[2]/"tools/grbsa/successor_continuity_freeze_gate.py"
        spec=importlib.util.spec_from_file_location("ugk_hist_freeze_gate",gp); mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
        hok,hrep=mod.run(Path(__file__).resolve().parents[2])
        if not hok or hrep.get("disposition") != "HISTORICAL_SUPERSEDED" or hrep.get("superseded_by") != "tools/grbsa/r178_successor_continuity_gate.py":
            fails.append("historical successor freeze gate does not emit typed supersession")
    except Exception as e:
        fails.append(f"historical successor gate supersession unreadable: {type(e).__name__}: {e}")

    # Missing state is explicit NOT_ESTABLISHED and must not be created by orientation.
    with tempfile.TemporaryDirectory() as td:
        missing=Path(td)/"never-created"
        r,state_err=build_orientation(state_dir=str(missing),template_id="generic")
        if state_err: fails.append("missing deployment state incorrectly classified as read error")
        if r.get("deployment_state",{}).get("status") != "NOT_ESTABLISHED_STATE_ABSENT": fails.append("missing state not typed NOT_ESTABLISHED")
        if missing.exists(): fails.append("orientation created deployment state")

    # CLI surface and ChatGPT environment honesty.
    out,err=io.StringIO(),io.StringIO()
    with contextlib.redirect_stdout(out),contextlib.redirect_stderr(err):
        rc=cli_main(["orient","--template","chatgpt","--format","json"])
    if rc != 0: fails.append(f"ugk orient CLI exited {rc}: {err.getvalue()[-200:]}")
    else:
        try:
            c=json.loads(out.getvalue())
            pol=c["execution_environment"]["derived_orchestration_policy"]
            prof=c["execution_environment"]["profile"]
            if pol.get("max_leaf_attempts_per_invocation") != 1: fails.append("ChatGPT orientation did not derive one-attempt quantum")
            if pol.get("isolate_leaf_subject") is not True: fails.append("ChatGPT orientation did not expose isolated-subject policy")
            facts={x["key"]:x for x in prof.get("facts",[])}
            if facts.get("outer_execution_budget_observable",{}).get("value") is not False: fails.append("ChatGPT opaque-budget hint missing")
            if facts.get("caller_cancellation_propagates",{}).get("value") is not None: fails.append("orientation invented caller cancellation fact")
        except Exception as e: fails.append(f"orientation CLI JSON invalid: {e}")

    # The orientation concept must itself be explainable and distinct from the broader PED-S-02 law.
    def explain(name):
        o,e=io.StringIO(),io.StringIO()
        with contextlib.redirect_stdout(o),contextlib.redirect_stderr(e): rc=cli_main(["explain",name])
        return rc,o.getvalue()
    rc1,o1=explain("Orientation"); rc2,o2=explain("PED-S-02")
    if rc1 or "Concept: agent-orientation" not in o1 or "Projection: descriptive only" not in o1:
        fails.append("Orientation concept explain route unavailable")
    if rc2 or o1 == o2: fails.append("Orientation collapsed into generic PED-S-02 explanation")

    ok=not fails
    return ok, ("Agent orientation deterministic/source-bound; 19 subsystems, 22 concepts, 38 capabilities; current r178 release tooling routed explicitly; historical r177 tools typed superseded; missing state stays NOT_ESTABLISHED; authority/standing NONE." if ok else "; ".join(fails))


if __name__=="__main__":
    ok,detail=run(); print(f"orientation_surface_gate: {'PASS' if ok else 'FAIL'}  {detail}")
    raise SystemExit(0 if ok else 1)
