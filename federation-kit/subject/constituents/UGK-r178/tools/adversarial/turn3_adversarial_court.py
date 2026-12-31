#!/usr/bin/env python3
"""Turn-3 combined adversarial attack court.

Exercises semantic-namespace collision closure, crypto downgrade/substitution,
canonical ambiguity, authority laundering, environment-evidence trust laundering,
execution/adapter bypass, retry/recovery routing, protected-surface/verifier drift,
and tree-custody mismatch. Cross-interpreter recurrence is structurally probed here
but exact-archive independent lanes are finalized outside the candidate after packaging.
"""
from __future__ import annotations
import hashlib, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))

def sha(p:Path)->str: return hashlib.sha256(p.read_bytes()).hexdigest()

def environment_trust_court()->dict:
    from ugk.assurance.environment_evidence import (
        ENVIRONMENT_DIMENSIONS, create_environment_evidence, environment_attestation_message,
        assemble_environment_bundle, assess_environment_bundle, verify_environment_evidence)
    from ugk.vendor.ed25519 import generate_keypair, sign
    failures=[]; subject='33'*32; tool='44'*32
    # Observed/self evidence may never self-upgrade.
    observed=[create_environment_evidence(dimension=d,subject_commitment=subject,
        observer_id='builder-self',observer_tool_sha256=tool,grade='observed',
        observations={'status':'observed'}) for d in ENVIRONMENT_DIMENSIONS]
    observed_assessment=assess_environment_bundle(assemble_environment_bundle(observed,subject_commitment=subject),expected_subject_commitment=subject)
    if observed_assessment.get('disposition')!='NOT_ESTABLISHED': failures.append('observed_self_evidence_upgraded')
    # Merely choosing the external label without a valid detached signature must refuse.
    label_refused=False
    try:
        create_environment_evidence(dimension='runtime_identity',subject_commitment=subject,
            observer_id='fake-external',observer_tool_sha256=tool,grade='verified_external',
            observations={'status':'claimed'},verifier_pubkey='55'*32,verifier_signature='00')
    except ValueError:
        label_refused=True
    if not label_refused: failures.append('external_label_without_valid_signature_accepted')
    # A cryptographically valid external record still has no standing until its verifier key is admitted.
    priv,pub=generate_keypair(); signed=[]
    for d in ENVIRONMENT_DIMENSIONS:
        obs={'status':'fixture-verified','dimension':d}
        msg=environment_attestation_message(dimension=d,subject_commitment=subject,
            observer_id='fixture-external-lab',observer_tool_sha256=tool,observations=obs,verifier_pubkey=pub)
        sig=sign(msg,priv)
        signed.append(create_environment_evidence(dimension=d,subject_commitment=subject,
            observer_id='fixture-external-lab',observer_tool_sha256=tool,grade='verified_external',
            observations=obs,verifier_pubkey=pub,verifier_signature=sig))
    signed_bundle=assemble_environment_bundle(signed,subject_commitment=subject)
    untrusted=assess_environment_bundle(signed_bundle,expected_subject_commitment=subject)
    trusted=assess_environment_bundle(signed_bundle,expected_subject_commitment=subject,trusted_verifier_pubkeys=[pub])
    if untrusted.get('disposition')!='NOT_ESTABLISHED': failures.append('signed_but_unadmitted_verifier_gained_standing')
    if trusted.get('disposition')!='ESTABLISHED': failures.append('admitted_fixture_verifier_did_not_establish_fixture_bundle')
    # Copy to another subject and signature tamper must fail closed.
    copied=assess_environment_bundle(signed_bundle,expected_subject_commitment='66'*32,trusted_verifier_pubkeys=[pub])
    if copied.get('disposition')!='REFUSED': failures.append('copied_stale_external_bundle_not_refused')
    tampered=dict(signed[0]); tampered['verifier_signature']='00'*64
    ok,tf=verify_environment_evidence(tampered,expected_subject_commitment=subject)
    if ok or not ({'evidence_hash_mismatch','external_attestation_signature_invalid'} & set(tf)):
        failures.append('external_signature_tamper_not_detected')
    return {'pass':not failures,'failures':failures,'observed_assessment':observed_assessment,
            'signed_untrusted_assessment':untrusted,'fixture_trusted_assessment':trusted,
            'copied_subject_assessment':copied,
            'fixture_standing':'TEST_ONLY_ZERO_PRODUCTION_STANDING'}

def execution_bypass_negative_court()->dict:
    from tools.adversarial.effect_path_inventory import inventory
    failures=[]; clean=inventory()
    if not clean.get('pass'): failures.append('clean_effect_inventory_failed')
    with tempfile.TemporaryDirectory(prefix='ugk-t3-bypass-') as td:
        dst=Path(td)/'tree'; shutil.copytree(ROOT,dst,ignore=shutil.ignore_patterns('__pycache__','*.pyc','genesis'))
        probe=dst/'ugk/transport/_synthetic_direct_effect_bypass.py'
        probe.write_text('def synthetic_bypass(effect):\n    return effect()\n',encoding='utf-8')
        proc=subprocess.run([sys.executable,str(dst/'tools/adversarial/effect_path_inventory.py')],cwd=dst,capture_output=True,text=True)
        try: out=json.loads(proc.stdout)
        except Exception: out={}
        if proc.returncode==0 or 'direct_effect_invocation_outside_kernel' not in out.get('failures',[]):
            failures.append('synthetic_adapter_bypass_not_detected')
    return {'pass':not failures,'failures':failures,'clean_inventory_commitment':clean.get('inventory_commitment')}

def release_sync_tamper_court()->dict:
    failures=[]; gate=ROOT/'tools/adversarial/release_sync_gate.py'
    clean=subprocess.run([sys.executable,str(gate),'--root',str(ROOT)],cwd=ROOT,capture_output=True,text=True)
    if clean.returncode!=0: failures.append('clean_turn3_release_sync_failed')
    probes=[('ugk/assurance/environment_evidence.py','environment_evidence'),
            ('tools/adversarial/semantic_namespace_court.py','namespace_verifier'),
            ('tools/adversarial/release_sync_gate.py','release_sync_verifier')]
    detected=[]
    for rel,label in probes:
        with tempfile.TemporaryDirectory(prefix='ugk-t3-sync-') as td:
            dst=Path(td)/'tree'; shutil.copytree(ROOT,dst,ignore=shutil.ignore_patterns('__pycache__','*.pyc','genesis'))
            t=dst/rel; t.write_bytes(t.read_bytes()+b'\n# synthetic turn3 protected drift\n')
            p=subprocess.run([sys.executable,str(dst/'tools/adversarial/release_sync_gate.py'),'--root',str(dst)],cwd=dst,capture_output=True,text=True)
            try:o=json.loads(p.stdout)
            except Exception:o={}
            exact='surface_hash_mismatch:'+rel
            if p.returncode==0 or exact not in o.get('failures',[]): failures.append('protected_tamper_not_attributed:'+label)
            else: detected.append(rel)
    return {'pass':not failures,'failures':failures,'detected_surfaces':detected,'release_enforced':True}

def custody_negative_court()->dict:
    from tools.adversarial.tree_custody import manifest,compare
    failures=[]
    with tempfile.TemporaryDirectory(prefix='ugk-t3-custody-') as td:
        a=Path(td)/'a'; b=Path(td)/'b'
        shutil.copytree(ROOT,a,ignore=shutil.ignore_patterns('__pycache__','*.pyc','genesis'))
        shutil.copytree(ROOT,b,ignore=shutil.ignore_patterns('__pycache__','*.pyc','genesis'))
        ma=manifest(a); mb=manifest(b)
        if not compare(ma,mb).get('pass'): failures.append('identical_tree_custody_mismatch')
        target=b/'ugk/cgp/esr/__init__.py'; target.write_bytes(target.read_bytes()+b'\n# custody mismatch probe\n')
        changed=compare(ma,manifest(b))
        if changed.get('pass') or 'ugk/cgp/esr/__init__.py' not in changed.get('changed',[]):
            failures.append('tree_custody_changed_byte_not_detected')
    return {'pass':not failures,'failures':failures}

def main()->int:
    from tools.adversarial.semantic_namespace_court import run as nsrun
    from tools.adversarial.turn1_foundational_court import crypto_court,canonical_court,authority_court
    from tools.adversarial.turn2_execution_environment_court import focused_execution_court
    from tools.adversarial.cross_interpreter_probe import run as recurrence_probe
    from ugk.assurance.crypto_provider import assess_crypto_profile
    from ugk.assurance.adjudicator import adjudicate_adversarial_grade
    namespace=nsrun(); foundational=[crypto_court(),canonical_court(),authority_court()]
    execution=focused_execution_court(); env=environment_trust_court(); bypass=execution_bypass_negative_court()
    sync=release_sync_tamper_court(); custody=custody_negative_court()
    recurrence=recurrence_probe(archive_sha256='00'*32)
    crypto=assess_crypto_profile(None)
    adjud=adjudicate_adversarial_grade(crypto=crypto,
        environment=env['observed_assessment'],execution=execution,
        synchronization={'pass':sync['pass'],'release_enforced':True,'disposition':'ESTABLISHED' if sync['pass'] else 'REFUSED'},
        cross_interpreter={'established':False,'disposition':'NOT_ESTABLISHED'})
    failures=[]
    if not namespace.get('pass'): failures.append('namespace_court_failed')
    if not all(x.get('pass') for x in foundational): failures.append('foundational_regression_failed')
    for n,x in [('execution',execution),('environment_trust',env),('bypass',bypass),('sync',sync),('custody',custody),('recurrence_probe',recurrence)]:
        if not x.get('pass'): failures.append(n+'_failed')
    if adjud.get('disposition')!='NOT_ESTABLISHED': failures.append('adjudicator_failed_to_preserve_not_established')
    out={'schema':'ugk.adversarial-grade.turn3-attack-court.v1','pass':not failures,'failures':failures,
         'semantic_namespace':namespace,'foundational_regression':foundational,'execution':execution,
         'environment_trust':env,'synthetic_bypass':bypass,'release_sync_tamper':sync,'tree_custody':custody,
         'recurrence_probe':recurrence,'crypto':crypto,'adjudication':adjud,'claim':'NOT_ESTABLISHED',
         'reason':'Attack surfaces close under the current realization, but a second exact-archive interpreter lane, admitted independent environment verifier evidence, and adversarial-grade signer realization are not established.'}
    print(json.dumps(out,indent=2,sort_keys=True)); return 0 if out['pass'] else 1
if __name__=='__main__': raise SystemExit(main())
