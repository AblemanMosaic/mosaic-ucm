"""PED-S-02 newcomer/publish pedagogical acceptance court. GATE_GROUP = "structural"

Exercises the current teaching surface as a user/agent would: exact-frame projections, distinct
concept explanations, environment-profile honesty, and a charter->constitution->same-state Tier-1
quickstart. This is acceptance of pedagogy, not authority by documentation.
"""
from __future__ import annotations
import contextlib, io, json, os, subprocess, sys, tempfile
from pathlib import Path

def run():
    from ugk.conformance import NOT_ESTABLISHED
    root=Path(__file__).resolve().parents[2]; fails=[]; projection_unavailable=False
    from ugk.self_description import CONCEPTS,current_frame
    if len(CONCEPTS)!=22: fails.append(f'expected 22 modeled current concepts, got {len(CONCEPTS)}')
    # Projection freshness and exact-frame coverage.
    for modname in ('glossary_freshness_gate','implementation_codex_freshness_gate','invariant_taxonomy_gate','readme_freshness_gate'):
        try:
            mod=__import__('ugk.conformance.'+modname,fromlist=['run']); st,detail=mod.run()
            if st == NOT_ESTABLISHED: projection_unavailable=True
            elif st is not True: fails.append(f'{modname}: {detail}')
        except Exception as e: fails.append(f'{modname} exception: {e}')
    from ugk.cli import main as cli
    def explain(k):
        b=io.StringIO(); e=io.StringIO()
        with contextlib.redirect_stdout(b),contextlib.redirect_stderr(e): rc=cli(['explain',k])
        return rc,b.getvalue()
    for left,right in (('ASR','Theta'),('EnvironmentProfile','VerificationBundle'),('ESA','SRSA')):
        a,ao=explain(left); b,bo=explain(right)
        if a or b or ao==bo: fails.append(f'distinct explanations collapsed: {left}/{right}')
        if 'Projection: descriptive only' not in ao or 'Claim ceiling:' not in ao: fails.append(f'{left}: missing descriptive/ceiling boundary')
    # Cold-boot orientation composes current frame/topology/frontier without authority inflation.
    orientout=io.StringIO(); orienterr=io.StringIO()
    with contextlib.redirect_stdout(orientout),contextlib.redirect_stderr(orienterr): orc=cli(['orient','--template','chatgpt','--format','json'])
    if orc: fails.append('ugk orient cold-boot route failed')
    else:
        try:
            od=json.loads(orientout.getvalue())
            if od.get('projection',{}).get('authority_effect')!='NONE' or od.get('projection',{}).get('standing_effect')!='NONE': fails.append('orientation authority/standing inflation')
            if od.get('system_topology',{}).get('concept_count')!=22: fails.append('orientation concept coverage mismatch')
            if od.get('identity_and_publication',{}).get('publication_standing')!='EXTERNAL_PROVENANCE_REQUIRED': fails.append('orientation publication standing not externalized')
        except Exception as ex: fails.append(f'orientation JSON invalid: {ex}')
    # Environment profile: no invented timeout/custody, conservative invocation quantum.
    envout=io.StringIO()
    with contextlib.redirect_stdout(envout): erc=cli(['environment','--template','chatgpt','--format','json'])
    try: er=json.loads(envout.getvalue())
    except Exception as e: er={}; fails.append(f'environment JSON invalid: {e}')
    if erc: fails.append('environment command refused chatgpt template')
    facts={x['key']:x for x in er.get('profile',{}).get('facts',[])}
    pol=er.get('derived_orchestration_policy',{})
    if facts.get('exact_outer_timeout_seconds',{}).get('value') is not None: fails.append('ChatGPT template invents exact timeout')
    if facts.get('caller_cancellation_propagates',{}).get('value') is not None: fails.append('ChatGPT template invents caller cancellation behavior')
    if pol.get('max_leaf_attempts_per_invocation')!=1: fails.append('ChatGPT opaque envelope does not derive one-attempt quantum')
    if pol.get('isolate_leaf_subject') is not True: fails.append('unknown ChatGPT custody does not isolate verification subject')
    if any(er.get(k)!='NONE' for k in ('semantic_effect','authority_effect','standing_effect')): fails.append('environment projection effect ceiling moved')
    # Capability/current-concept projection must list every concept.
    cap=(root/'docs/CAPABILITY_REGISTER.md').read_text(encoding='utf-8')
    for c in CONCEPTS:
        if f'`concept:{c.concept_id}`' not in cap: fails.append(f'capability projection omits {c.concept_id}')
    # Agent cold boot must teach the current architecture.
    skill=(root/'SKILL.md').read_text(encoding='utf-8')
    for needle in ('ugk orient','ugk explain','EnvironmentProfile','VerificationBundle','DORMANT_OPT_IN'):
        if needle not in skill: fails.append(f'SKILL missing current cold-boot concept {needle}')
    # Public same-state quickstart in fresh process: charter -> constitution -> execute -> chain verify.
    with tempfile.TemporaryDirectory(prefix='ugk-ped-accept-') as td:
        env=dict(os.environ); env.update({'PYTHONPATH':str(root),'PYTHONDONTWRITEBYTECODE':'1','TERM':'dumb'})
        pub=subprocess.run([sys.executable,'-c','from ugk.conformance._fixture import fixture_pubkey; print(fixture_pubkey())'],cwd=root,env=env,capture_output=True,text=True,timeout=15).stdout.strip()
        c=subprocess.run([sys.executable,'-m','ugk.cli','--state-dir',td,'charter','--pubkey',pub,'--phase-code','pedagogical-acceptance','--authority-model','trace_only'],cwd=root,env=env,capture_output=True,text=True,timeout=20)
        if c.returncode: fails.append('quickstart charter failed: '+(c.stderr or c.stdout)[-300:])
        q=subprocess.run([sys.executable,'-m','ugk.cli','--state-dir',td,'constitution','--format','json'],cwd=root,env=env,capture_output=True,text=True,timeout=20)
        try: qj=json.loads(q.stdout)
        except Exception: qj={}; fails.append('quickstart constitution JSON invalid')
        if q.returncode or qj.get('authority_model')!='trace_only': fails.append('fresh charter authority model not projected from DeploymentManifest')
        x=subprocess.run([sys.executable,str(root/'examples/basic/chartered_session.py'),'--state-dir',td],cwd=root,env=env,capture_output=True,text=True,timeout=25)
        if x.returncode or 'chain_intact=True' not in x.stdout: fails.append('same-state chartered quickstart failed: '+(x.stderr+x.stdout)[-300:])
    if not fails and projection_unavailable:
        return NOT_ESTABLISHED,'PED publish acceptance projection-source portion unavailable because removable ugk/projections is intentionally absent; non-projection newcomer checks remained clean'
    ok=not fails
    return ok,(f'PED publish acceptance: {len(CONCEPTS)} concept-specific explanations, exact-frame projections, honest ChatGPT profile and same-state quickstart established at {current_frame()["frame_id"][:12]}' if ok else '; '.join(fails[:12])+(f'; +{len(fails)-12} more' if len(fails)>12 else ''))
if __name__=='__main__':
    ok,d=run(); print('pedagogical_acceptance_gate:', 'PASS' if ok else 'FAIL', d); raise SystemExit(0 if ok else 1)
