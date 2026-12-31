#!/usr/bin/env python3
"""Isolated native UGK fixture. Never founds a production deployment."""
import argparse,sys,os,subprocess,json
from pathlib import Path
from dataclasses import asdict
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mcct_common import dump,need
from mosaic_mcct.hlir2.native.effects import run_fixture,live_effect_plan
p=argparse.ArgumentParser();p.add_argument('--ugk',type=Path,required=True);p.add_argument('--state',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--phase',choices=('setup','unfounded','fixture'),default='setup');a=p.parse_args();sys.path.insert(0,str(a.ugk.resolve()));os.environ['UGK_GENESIS_DIR']=str(a.state.resolve())
if a.phase=='setup':
    need(not a.state.exists() and not a.out.exists(),'NEW_STATE');a.state.mkdir(parents=True);a.out.mkdir(parents=True)
    # Use the source's explicitly public dev fixture, as in its canonical example.
    from ugk.conformance._fixture import fixture_pubkey, DEV_FIXTURE_PRIVKEY
    from ugk import DeploymentManifest,write_charter_artifacts
    m=DeploymentManifest.create(fixture_pubkey(),'mcct-t2-fixture','example','trace_only');write_charter_artifacts(m,genesis_dir=str(a.state),force=False);(a.state/'GENESIS_PRIVKEY.hex').write_text(DEV_FIXTURE_PRIVKEY+'\n')
    for phase in ('unfounded','fixture'):
        subprocess.run([sys.executable,'-B',__file__,'--ugk',str(a.ugk),'--state',str(a.state),'--out',str(a.out),'--phase',phase],check=True)
    raise SystemExit(0)
if a.phase=='unfounded':os.environ['UGK_GENESIS_DIR']=str(a.state/'unfounded')
from ugk import GovernanceKernel, UGKReceiptStore, WarrantStore
from ugk.kernel import EffectAtomicity,GovernanceNotFounded
store=UGKReceiptStore(':memory:');k=GovernanceKernel(store=store,authority='mcct-fixture')
if a.phase=='unfounded':
    calls=[]
    try:k.execute('mcct_bound_stream_read',parameters={'scope':'unbound'},gate=lambda:True,effect=lambda:calls.append('READ'),effect_atomicity=EffectAtomicity.PURE)
    except GovernanceNotFounded:pass
    else:raise RuntimeError('EXPECTED_UNFOUNDED_REFUSAL')
    need(not calls and k.status=='UNINITIALIZED','UNFOUNDED_EFFECT');dump(a.out/'unfounded.json',{'status':k.status,'callback_calls':len(calls),'operation':'mcct_bound_stream_read','result':'GovernanceNotFounded','live':live_effect_plan()});raise SystemExit(0)
k._ceremony();k.open_session();k.set_warrant_store(WarrantStore(':memory:'))
rows=[]
for label,data,bl,ol,caps in [('empty',b'',8,64,['read','write']),('lines',b'a\nb\nccc',8,64,['read','write']),('exact',b'\n'*8,8,64,['read','write']),('missing_read',b'a',8,64,['write']),('missing_write',b'a',8,64,['read']),('read_budget',b'abc',2,64,['read','write']),('write_budget',b'a',8,1,['read','write'])]:
    r=run_fixture(data,bl,ol,caps,kernel=k,store=store);expected='OK' if label in ('empty','lines','exact') else 'REFUSED_READ_SCOPE_OR_BUDGET' if label in ('missing_read','read_budget') else 'REFUSED_WRITE_SCOPE_OR_BUDGET';need(r['status']==expected,'EFFECT_FIXTURE_STATUS');need((r['output_hex'] is not None)==(expected=='OK'),'NO_PUBLICATION');
    if expected=='OK':need(json.loads(bytes.fromhex(r['output_hex']))=={'lines':data.count(b'\n')+int(bool(data) and not data.endswith(b'\n'))},'EFFECT_VALUE')
    rows.append({'id':label,'result':r})
k.close_session();need(store.verify_stream_hash(),'UGK_CHAIN');receipts=[asdict(r) for r in store.all_receipts()];dump(a.out/'native-receipts.json',receipts);dump(a.out/'effect-fixtures.json',rows);dump(a.out/'summary.json',{'fixture_deployment':'PUBLIC_CONFORMANCE_FIXTURE_ONLY','cases':len(rows),'success':sum(r['result']['status']=='OK' for r in rows),'refused':sum(r['result']['status']!='OK' for r in rows),'callback_count':sum(len(r['result']['native_decisions']) for r in rows),'chain_verified':True,'receipts':len(receipts),'authority_effect':'NONE','real_stream_effects':0})
