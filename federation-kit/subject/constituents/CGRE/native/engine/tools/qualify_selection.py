#!/usr/bin/env python3
"""Replay the measured RSC selection for the exact fixture and horizon only.
No new selection for changed input and no external grants. Source pins are fixed.
"""
import argparse,copy,hashlib,json,subprocess,sys,tempfile,zipfile
from pathlib import Path
from lineage_input import frozen_reference
ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--binary',type=Path,required=True);p.add_argument('--ucm',type=Path,required=True);p.add_argument('--search-evidence',type=Path,required=True);p.add_argument('--selections',type=Path,required=True);p.add_argument('--expected-evidence-sha256',required=True);p.add_argument('--expected-selections-sha256',required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.binary=a.binary.resolve();assert sha(a.search_evidence)==a.expected_evidence_sha256 and sha(a.selections)==a.expected_selections_sha256;ev=read(a.search_evidence);assert sha(a.binary)==ev['binary_sha256'];assert not a.out.resolve().is_relative_to(ROOT)
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);ref=frozen_reference();assert sha(ref)=='c828669858a6b3b3e08f1ba9e14de877558d9b5df089b6c57ea424798190e1de';assert sha(a.ucm)=='65767d695889f55b45aca2feb88c885f52c13663d46387908c70f1358a5ad92d';zipfile.ZipFile(ref).extractall(d);zipfile.ZipFile(a.ucm).extractall(d);r=d/'mosaic-cgre';u=d/'mosaic-ucm-main';sys.path[:0]=[str(r/'src'),str(r/'tests'),str(u/'src')]
  from mosaic_cgre import model as m,runtime as rt
  from test_runtime import model,subject,guards
  from ucm import realization as rsc
  qs={'reflection':dict(subject(),goal_type='C'),'guard-unresolved':dict(subject(guards=guards()),goal_type='C'),'guard-refined':dict(subject(guards=guards(8,128)),goal_type='C'),'counter':dict(subject(model('counter')),goal_type='pc:halt')}
  for size in (4,12,24):
   z=model();z.update(model_id='r4_identity_'+str(size),types=['A'],relations={'x':[['A','A']]},expressions={},edits={},active=['r'],ceiling=['r']);ns={f'v{i:02}':'A' for i in range(size)};z['initial']={'nodes':ns,'edges':[[x,'x',y] for x in ns for y in ns]};g={'nodes':{'a':'A','b':'A'},'edges':[['a','x','b']]};z['rules']={'r':{'lhs':g,'rhs':copy.deepcopy(g)}};z['limits'].update(steps=4,states=64,match_candidates=100000);qs['dense-'+str(size)]=dict(subject(z),goal_type='A')
  def native(op,q):
   z=subprocess.run([str(a.binary),op,q.get('request',q)['expected_root'],m.digest(q)],input=m.canonical(q),capture_output=True,timeout=60);assert z.returncode==0,(op,z.stderr);out=json.loads(z.stdout);assert z.stdout==m.canonical(out)+b'\n';return out
  results=[]
  for row in read(a.selections):
   q=qs[row['case']];e,_=rt.bind(q);m.shape('search-request',q);horizon=row['situation'];b=next(x for x in ev['benchmarks' if horizon=='SINGLE_COLD' else 'reuse_horizon'] if x['case']==row['case']);assert m.digest(b)==row['timing_evidence_root'];contract=rsc.validate_contract(row['contract']);items=[{'configuration':{'ENGINE':k},'metrics':{'TOTAL_NS':b['median_ns'][k]}} for k in sorted(b['median_ns'])];selection=rsc.select_configuration(contract,items);assert selection==row['selection'] and selection['status']=='PASS_SELECTED';engine=selection['selected_configuration']['ENGINE'];assert contract['subject']['source_roots']==['sha256:'+b['input_root'],'sha256:'+b['result_root']]
   if horizon=='SINGLE_COLD':
    assert m.digest(q)==b['input_root'];out=rt.search(q,False) if engine=='REFERENCE' else native({'NATIVE_FULL':'search','NATIVE_SPECIALIZED':'search-specialized'}[engine],q);assert m.digest(out)==b['result_root'];n=1
   else:
    sq={'request':q,'repetitions':4};assert m.digest(sq)==b['input_root'];n=4
    if engine.endswith('PREPARED4'):out=native('search-repeat-specialized' if 'SPECIALIZED' in engine else 'search-repeat',sq)
    else:
     assert engine in ('NATIVE_FULL_COLD4','NATIVE_SPECIALIZED_COLD4');out={'schema':'mosaic.cgre.r4.prepared-search-series.v1','request_root':m.digest(sq),'repetitions':4,'results':[native('search-specialized' if 'SPECIALIZED' in engine else 'search',q) for _ in range(4)],'authority_effect':'NONE'}
    assert m.digest(out)==b['result_root']
   results.append({'case':row['case'],'horizon':horizon,'engine':engine,'selection_root':selection['root'],'expected_result_root':b['result_root'],'actual_result_root':m.digest(out),'fresh_searches':n,'standing':'LOCAL_EXACT_SELECTION_REPLAY','authority_effect':'NONE'})
  assert len(results)==14;out={'authority_effect':'NONE','standing':'FINITE_FIXTURE_REPLAY_ONLY','source_evidence_sha256':a.expected_evidence_sha256,'selections_sha256':a.expected_selections_sha256,'binary_sha256':sha(a.binary),'cases':results};a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print('PASS',len(results),'selected configurations;',sum(x['fresh_searches'] for x in results),'fresh searches')
if __name__=='__main__':main()
