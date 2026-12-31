"""PED-S-02 governed self-description congruence. GATE_GROUP = "structural"

Proves that current/full pedagogical projections are source-bound and complete against the modeled
subsystem/capability surface while retaining zero authority.  Historical/roadmap docs are typed as
non-current.  This gate does NOT elevate projection content into law.
"""
from __future__ import annotations


def run():
    import contextlib, io, json, runpy
    from ugk.conformance import NOT_ESTABLISHED
    from pathlib import Path
    import ugk
    root = Path(ugk.__file__).resolve().parent.parent
    fails=[]; projection_unavailable=False
    from ugk.self_description import SUBSYSTEMS, CONCEPTS, EXPLAIN_ALIASES, subsystem_map, capability_records, current_frame
    sm=subsystem_map()
    required={"kernel","authority","receipts","joint-admission","legitimacy","assurance","cgp","headless-runner","ctr","esr","esa","srsa","projections","orchestration","scale","integrity","transport","fga","goorrt-gsol"}
    if set(sm)!=required:
        fails.append(f"subsystem registry mismatch missing={sorted(required-set(sm))} extra={sorted(set(sm)-required)}")
    if sm.get("scale") and sm["scale"].status != "DORMANT_OPT_IN":
        fails.append("scale must remain DORMANT_OPT_IN")
    if sm.get("orchestration") and sm["orchestration"].status != "ACTIVE_ZERO_AUTHORITY_SUBSTRATE":
        fails.append("orchestration must remain ACTIVE_ZERO_AUTHORITY_SUBSTRATE")
    if sm.get("orchestration") and sm["orchestration"].authority_effect != "NONE_BY_PROFILE_OR_PROVIDER":
        fails.append("environment/orchestration description may not grant authority")
    if sm.get("projections") and sm["projections"].status != "DERIVED_REMOVABLE_ZERO_AUTHORITY":
        fails.append("projections must remain DERIVED_REMOVABLE_ZERO_AUTHORITY")
    try:
        from ugk.scale import ScalePosture, is_enabled
        if is_enabled(ScalePosture()): fails.append("default ScalePosture unexpectedly enabled")
    except Exception as e: fails.append(f"scale posture unavailable: {e}")
    # Source refs must resolve whenever they are path refs. Invariant refs are checked against law.
    from ugk.invariants import INVARIANT_REGISTRY
    for s in SUBSYSTEMS:
        if s.authority_effect == "": fails.append(f"{s.subsystem_id}: empty authority boundary")
        for ref in s.source_refs:
            if ref.startswith("invariant:"):
                if ref.split(":",1)[1] not in INVARIANT_REGISTRY: fails.append(f"{s.subsystem_id}: unresolved {ref}")
            elif not (root/ref).exists():
                # CGProj is constitutionally removable. Its descriptive source package may be
                # physically absent without changing execution authority or invalidating the
                # governed declaration that such a removable projection jurisdiction exists.
                if not (s.subsystem_id == "projections" and s.status == "DERIVED_REMOVABLE_ZERO_AUTHORITY"):
                    fails.append(f"{s.subsystem_id}: missing source {ref}")
    # Full machine-readable capability index = all kernel KCaps + all ESR registry entries.
    from ugk.core.esa import ESA_KERNEL_CAPS
    from ugk.cgp.esr import REGISTRY
    caps=capability_records(); capids={r["capability_id"] for r in caps}
    expected=set(ESA_KERNEL_CAPS)|set(REGISTRY)
    if capids != expected: fails.append(f"capability coverage mismatch expected={len(expected)} actual={len(capids)}")
    if any(r.get("authority_effect") in (None, "") for r in caps): fails.append("capability row missing authority boundary")
    # CLI explain must resolve every modeled subsystem and capability, plus existing removable projections.
    from ugk.cli import main as cli_main
    def cli(name):
        out,err=io.StringIO(),io.StringIO()
        with contextlib.redirect_stdout(out),contextlib.redirect_stderr(err): rc=cli_main(["explain",name])
        return rc,out.getvalue(),err.getvalue()
    for sid in sorted(sm):
        rc,out,_=cli("subsystem:"+sid)
        if rc or "Projection:  descriptive only" not in out: fails.append(f"explain subsystem:{sid} unresolved/boundary missing")
    required_aliases={a for c in CONCEPTS for a in c.aliases}
    if not required_aliases <= set(EXPLAIN_ALIASES):
        fails.append(f"explain alias coverage missing: {sorted(required_aliases-set(EXPLAIN_ALIASES))}")
    for alias in sorted(required_aliases):
        rc,out,_=cli(alias)
        if rc or "Concept:" not in out or "Projection: descriptive only" not in out:
            fails.append(f"concept explain unresolved/boundary missing: {alias}")
    # Materially distinct concepts sharing a subsystem must remain distinguishable.
    for left,right in (("ASR","Theta"),("EnvironmentProfile","VerificationBundle"),("ESA","SRSA")):
        lrc,lout,_=cli(left); rrc,rout,_=cli(right)
        if lrc or rrc or lout==rout: fails.append(f"distinct concept explanations collapsed: {left}/{right}")
    for cid in sorted(expected):
        rc,out,_=cli("capability:"+cid)
        if rc or "never grants authority" not in out: fails.append(f"explain capability:{cid} unresolved/boundary missing")
    projection_explain_present = (root/"ugk/projections/explain.py").exists()
    for key in ("pattern:distributed-coordination","domain:infrastructure"):
        rc,out,_=cli(key)
        if projection_explain_present:
            if rc or "EXPLAIN " not in out:
                fails.append(f"existing projection explain route failed: {key}")
        else:
            # Physical deletion is an explicit CGProj conformance condition. In that posture,
            # explain must fail boundedly rather than turning the projection into a dependency.
            if rc == 0 or "Projection unavailable (removable surface)" not in out:
                fails.append(f"removable projection absence not bounded for: {key}")
    # Generated current capability projection freshness.
    capgen=root/"tools/capability_projection_gen.py"
    capns=runpy.run_path(str(capgen))
    shipped=(root/"docs/CAPABILITY_REGISTER.md").read_text(encoding="utf-8") if (root/"docs/CAPABILITY_REGISTER.md").exists() else ""
    if shipped != capns["generate"](): fails.append("current capability projection stale")
    for alias in required_aliases:
        if f"`{alias}`" not in shipped:
            fails.append(f"current capability projection omits explain alias: {alias}")
    for c in CONCEPTS:
        if f"`concept:{c.concept_id}`" not in shipped:
            fails.append(f"current capability projection omits modeled concept: {c.concept_id}")
    # Typed docs registry and index freshness/semantic boundaries.
    dgen=root/"docs_index_gen.py"; dns=runpy.run_path(str(dgen))
    index=(root/"docs/index.md").read_text(encoding="utf-8") if (root/"docs/index.md").exists() else ""
    regtxt=(root/"docs/DOCUMENT_REGISTRY.json").read_text(encoding="utf-8") if (root/"docs/DOCUMENT_REGISTRY.json").exists() else ""
    if index != dns["generate"](): fails.append("typed docs index stale")
    if regtxt != dns["generate_registry"](): fails.append("document registry stale")
    readme=(root/"README.md").read_text(encoding="utf-8") if (root/"README.md").exists() else ""
    if "receipt.semantic_hash" in readme or '"prev": "..."' in readme:
        fails.append("README teaches retired legacy receipt-chain fields")
    if '"h_r": "..."' not in readme or '"parent_h_r": "..."' not in readme:
        fails.append("README omits current M2 receipt-chain surface")
    try: reg=json.loads(regtxt)
    except Exception as e: reg={}; fails.append(f"document registry invalid: {e}")
    rows={r["path"]:r for r in reg.get("documents",[])}
    current={p for p,r in rows.items() if r.get("document_class")=="CURRENT_GOVERNED_PROJECTION"}
    must={"README.md","GLOSSARY.md","IMPLEMENTATION_CODEX.md","INVARIANT_TAXONOMY.md","SKILL.md","docs/CAPABILITY_REGISTER.md","docs/index.md"}
    if not must <= current: fails.append(f"current projection typing incomplete: {sorted(must-current)}")
    for p,r in rows.items():
        if r.get("document_class") in {"HISTORICAL_PROVENANCE","ROADMAP"} and r.get("current_frame_claim_allowed"):
            fails.append(f"{p}: historical/roadmap may not claim current frame")
    # Historical v0.1.0 register must be retained as provenance, not current projection.
    old=rows.get("docs/provenance/CAPABILITY_REGISTER-v0.1.0.md")
    if not old or old.get("document_class") != "HISTORICAL_PROVENANCE": fails.append("v0.1.0 capability register not preserved/typed as history")
    # Current/full semantic projections must be exact-frame-bound and concept-complete.
    for modname in ("ugk.conformance.glossary_freshness_gate","ugk.conformance.implementation_codex_freshness_gate","ugk.conformance.invariant_taxonomy_gate"):
        try:
            import importlib
            st,detail=importlib.import_module(modname).run()
            if st == NOT_ESTABLISHED:
                projection_unavailable=True
            elif st is not True:
                fails.append(f"{modname.rsplit('.',1)[-1]}: {detail}")
        except Exception as e: fails.append(f"{modname.rsplit('.',1)[-1]} exception: {e}")
    if not fails and projection_unavailable:
        return NOT_ESTABLISHED, "PED-S-02 current pedagogical projection-source verification unavailable because removable ugk/projections is intentionally absent; execution authority remains unaffected"
    ok=not fails
    return ok, (f"PED-S-02: {len(sm)} subsystems + {len(expected)} machine capabilities + {len(CONCEPTS)} modeled concepts explainable at frame {current_frame()['frame_id'][:12]}; typed current/history docs fresh; scale dormant; projections zero-authority/removable." if ok else "; ".join(fails[:12])+(f"; +{len(fails)-12} more" if len(fails)>12 else ""))

if __name__=="__main__":
    ok,detail=run(); print(f"self_description_congruence_gate: {'PASS' if ok else 'FAIL'}  {detail}")
