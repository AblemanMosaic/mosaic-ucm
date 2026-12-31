#!/usr/bin/env python3
"""Builder fixture only. Never activates or modifies a deployment outside its own new work directory."""
import argparse,sys,os,subprocess
from pathlib import Path
from dataclasses import asdict
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mcct_common import read,dump,need,sha,digest
from mcct.model import root
from mosaic_mcct.substrate3.pipeline import compose,chain_reference,event_digest,STANDING,COMPONENTS
from mosaic_mcct.substrate3.fixtures import cases
from mosaic_mcct.selfhost.campaign import native_run
p=argparse.ArgumentParser();p.add_argument('--paths',type=Path,required=True);p.add_argument('--base',type=Path,required=True);p.add_argument('--components',type=Path,required=True);p.add_argument('--state',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--phase',choices=('setup','fixture','unfounded'),default='setup');a=p.parse_args();deps=read(a.paths)
for k,v in deps.items():sys.path.insert(0,v if k=='UGK' else str(Path(v)/'src'))
os.environ['UGK_GENESIS_DIR']=str(a.state.resolve() if a.phase!='unfounded' else a.state.resolve()/'unfounded')
if a.phase=='setup':
    need(not a.state.exists() and not a.out.exists(),'SS3_NEW_FIXTURE');a.state.mkdir(parents=True);a.out.mkdir(parents=True)
    from ugk.conformance._fixture import fixture_pubkey,DEV_FIXTURE_PRIVKEY
    from ugk import DeploymentManifest,write_charter_artifacts
    m=DeploymentManifest.create(fixture_pubkey(),'mcct-ss3-fixture','example','trace_only');write_charter_artifacts(m,genesis_dir=str(a.state),force=False);(a.state/'GENESIS_PRIVKEY.hex').write_text(DEV_FIXTURE_PRIVKEY+'\n')
    for phase in ('unfounded','fixture'):subprocess.run([sys.executable,'-B',__file__,'--paths',str(a.paths),'--base',str(a.base),'--components',str(a.components),'--state',str(a.state),'--out',str(a.out),'--phase',phase],check=True)
    raise SystemExit(0)
from ugk import GovernanceKernel,UGKReceiptStore,WarrantStore
from ugk.kernel import EffectAtomicity,GateRefusal,GovernanceNotFounded
if a.phase=='unfounded':
    store=UGKReceiptStore(':memory:');k=GovernanceKernel(store=store,authority='mcct-fixture');called=[]
    try:k.execute('mcct_substrate_live_publication',parameters={'scope':'unbound'},gate=lambda:True,effect=lambda:called.append(True),effect_atomicity=EffectAtomicity.PURE)
    except GovernanceNotFounded:pass
    else:raise RuntimeError('SS3_EXPECTED_UNFOUNDED_REFUSAL')
    need(not called and k.status=='UNINITIALIZED','SS3_UNFOUNDED');dump(a.out/'unfounded.json',{'status':k.status,'callback_calls':len(called),'result':'GovernanceNotFounded',**STANDING});raise SystemExit(0)
store=UGKReceiptStore(str(a.out/'ugk.sqlite'));k=GovernanceKernel(store=store,authority='mcct-fixture');k._ceremony();k.open_session();k.set_warrant_store(WarrantStore(':memory:'))
base=read(a.base);paths={n:a.components/n/'entry.elf' for n in COMPONENTS};hashes={n:sha(p) for n,p in paths.items()};rows=[];gates=[]
for c in cases():
    events=[]
    def invoke(name,stage,b):
        need(name in paths and sha(paths[name])==hashes[name],'SS3_COMPONENT_CHANGED');st,raw=native_run(paths[name],b);need(st==0,'SS3_NATIVE_EXIT:'+c['id']+':'+stage+':'+str(st));ev={'case':c['id'],'seq':len(events),'component':name,'stage':stage,'elf_sha256':hashes[name],'request_sha256':digest(b),'output_sha256':digest(raw),'exit':st};events.append({'event':ev,'request_hex':b.hex(),'output_hex':raw.hex(),'event_sha256':event_digest(ev).hex()});return raw
    def checkpoint(label,allowed,action,params):
        pr={'profile':'mcct.ss3.fixture.v1','case':c['id'],'stage':label,'request_root':root(c),**params};before=store.receipt_count();called=[]
        def cb():
            r=store.all_receipts()[-1];need(r.op=='gate_admit','SS3_BEFORE_CALLBACK');called.append(r.h_r);return action()
        try:result=k.execute('test_checkpoint',authority='mcct-fixture',parameters=pr,gate=lambda:allowed,effect=cb,layer='I',effect_atomicity=EffectAtomicity.PURE);ok=True
        except GateRefusal:result=None;ok=False
        after=store.all_receipts()[before:];need(ok==allowed and len(called)==int(ok),'SS3_GATE_OUTCOME');gates.append({'case':c['id'],'stage':label,'allowed':allowed,'callback_count':len(called),'prior_admission':called[0] if called else None,'receipt_roots':[r.h_r for r in after],'parameters':pr});return ok,result
    def calculation():
        r=compose(c,base,invoke);b=b''.join(bytes.fromhex(e['event_sha256']) for e in events);need(len(events)<=128,'SS3_TRACE_LIMIT');st,o=native_run(paths['receipt_fold'],b);need(st==0 and o==chain_reference([b[i:i+32] for i in range(0,len(b),32)]),'SS3_NATIVE_FOLD');return r,{'event_count':len(events),'request_sha256':digest(b),'output_hex':o.hex(),'chain_root':o[-32:].hex(),'elf_sha256':hashes['receipt_fold']}
    ok,pair=checkpoint('COMPUTE_FIXTURE',c['compute'],calculation,{});pipe=fold=published=None
    if not ok:status='REFUSED_COMPUTE_FIXTURE';need(not events,'SS3_DENIED_COMPUTATION')
    else:
        pipe,fold=pair;pending=pipe['staged_publication'];permitted=c['publish'] and pending is not None
        ok,published=checkpoint('PUBLISH_FIXTURE',permitted,lambda:pending,{'evidence_chain_root':fold['chain_root'],'publication_commitment':pending['commitment'] if pending else None})
        status='PUBLISHED_FIXTURE' if ok else 'REFUSED_SELECTION' if pending is None else 'REFUSED_PUBLICATION_FIXTURE'
        need((published is not None)==ok,'SS3_PUBLICATION')
    rows.append({'case':c,'status':status,'pipeline':pipe,'events':events,'fold':fold,'published':published,**STANDING})
k.close_session();need(store.verify_stream_hash() and store.verify_receipt_bodies(),'SS3_UGK_CHAIN_AND_BODY');rs=[asdict(r) for r in store.all_receipts()];dump(a.out/'ugk-receipts.json',rs);dump(a.out/'gate-bindings.json',gates);dump(a.out/'cases.json',rows);counts={'receipts':len(rs),'checkpoints':len(gates),'admitted_callbacks':sum(g['callback_count'] for g in gates),'refused_checkpoints':sum(not g['allowed'] for g in gates),'linkage_verified':True,'bodies_verified':True,'live_effect_grants':0,'fixture_only':True};dump(a.out/'counts.json',counts);store.close();print('PASS',len(rows),'integrated fixtures;',counts,flush=True)
