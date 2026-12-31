#!/usr/bin/env python3
"""Source-pinned R4 receiver qualification. Private kit never redistributed.
Uses actual subsystem APIs; caller must establish trust, not merely these hashes.
"""
import argparse,copy,hashlib,json,os,shutil,subprocess,sys,tempfile,zipfile
from pathlib import Path
from lineage_input import frozen_reference
ROOT=Path(__file__).resolve().parents[1]
PINS={'ucm':'65767d695889f55b45aca2feb88c885f52c13663d46387908c70f1358a5ad92d','semcrys':'5e809e7ccad168e70a6466ea08645a2fa65e4f93624f80431d6e0565d1581ccc','kit':'ba0404aee089cb15ad91610d6f0cb36870af9066737bb70645d148b1e6ab343a','atlas':'52866a6e35705d0c06794fbf5fa24a66e97bffe94792e20d7c90fc7b7e3e6782','reference':'c828669858a6b3b3e08f1ba9e14de877558d9b5df089b6c57ea424798190e1de'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def write(p,v):p.write_text(json.dumps(v,sort_keys=True,indent=2)+'\n')
def extract(path,key,d,dirname):
 assert sha(path)==PINS[key],key+' pin';zipfile.ZipFile(path).extractall(d);return d/dirname

def main():
 p=argparse.ArgumentParser();[p.add_argument('--'+k,type=Path,required=True) for k in ('ucm','semcrys','kit','atlas')];p.add_argument('--binary',type=Path,required=True);p.add_argument('--search-evidence',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.binary=a.binary.resolve();a.out=a.out.resolve();assert not a.out.is_relative_to(ROOT) and not a.out.exists();a.out.mkdir(parents=True)
 ev=read(a.search_evidence);assert ev['binary_sha256']==sha(a.binary) and ev['counts']['search_results']==111
 with tempfile.TemporaryDirectory(prefix='cg4-integration-') as td:
  d=Path(td);u=extract(a.ucm,'ucm',d/'u','mosaic-ucm-main');s=extract(a.semcrys,'semcrys',d/'s','semcrys-core-main');at=extract(a.atlas,'atlas',d/'a','Semantic_Computational_Optimization_Atlas_E_R001');r=extract(frozen_reference(),'reference',d/'r','mosaic-cgre');assert sha(a.kit)==PINS['kit'];sys.path[:0]=[str(x/'src') for x in (r,u,s)]
  for x in (r,at):subprocess.run([sys.executable,'-B',str(x/'VERIFY.py')],check=True,capture_output=True)
  from mosaic_cgre import model as m,runtime as rt,verification as ver,infrastructure as infra,integration as integ,checkpoint as cp
  from semcrys_core.semantic import build_registry,integerize,restore
  from uclop.canonical import root
  from ucm import realization as rsc,thr_cas
  from uclop.pipeline import compile_contract
  from uclop.eligibility import solve,verify_result
  from uclop.resources import ReservationLedger
  from uclop.c_backend import compile_and_run
  um=read(u/'MANIFEST.json');assert root({k:v for k,v in um.items() if k!='root'})==um['root']=='da0c3948d98de0c5a950d1d9a6db3b237b794339706545630b93e15939d41a50';assert all((u/x['path']).stat().st_size==x['bytes'] and sha(u/x['path'])==x['sha256'] for x in um['members']);print('Pinned UCM members',len(um['members']),flush=True)
  def native(op,q,pins):
   z=subprocess.run([str(a.binary),op,*pins],input=m.canonical(q),capture_output=True,timeout=60);assert z.returncode==0,(op,z.stderr);v=json.loads(z.stdout);assert z.stdout==m.canonical(v)+b'\n';return v
  def pinned(q,o):return {'request':q,'occurrence':o,'expected_root':q['expected_root'],'expected_request_root':m.digest(q),'expected_head':o['head'],'expected_occurrence_root':o['occurrence_root']}
  def p_args(v):return [v[k] for k in ('expected_root','expected_request_root','expected_head','expected_occurrence_root')]
  # Registry identities are scoped by exact executable root + native local ordinal namespace.
  # SemCrys assigned IDs are deliberately distinct from native zero-based operands.
  with zipfile.ZipFile(a.kit) as z:
   member='MEC-Batch-F-Runtimes/cmba/cmba_core-0.1.0a7-py3-none-any.whl';wheel=d/Path(member).name;wheel.write_bytes(z.read(member))
  assert sha(wheel)==infra.CMBA_PIN
  components={p.relative_to(ROOT).as_posix():sha(p) for f in ('src','include','vendor') for p in sorted((ROOT/f).rglob('*')) if p.is_file()};components['CMakeLists.txt']=sha(ROOT/'CMakeLists.txt');software={'source':components,'binary_sha256':sha(a.binary),'external_archive_pins':PINS,'authority_effect':'NONE'};swroot=m.digest(software);write(a.out/'software.json',software)
  sem=[];cmba=[];thr=[];ceir=[]
  for b in ev['bindings']:
   q=b['request'];o=b['occurrence'];local=b['local'];v=pinned(q,o);assert native('lower-local',q,p_args(v)[:2])==local and native('replay',v,p_args(v))==ver.replay(v)
   e=q['executable'];scope=e['executable_root'];assert local['local_root']==m.digest({k:v for k,v in local.items() if k!='local_root'});entries=[];mapping=[]
   for kind,labels in sorted(local['ordinals'].items()):
    for ordinal,label in enumerate(labels):
     i=len(entries)+1;key=f'{scope}:{kind}:{label}';entries.append({'integer_id':i,'semantic_key':key,'surface':f'Term{i}'});mapping.append({'kind':kind,'native_ordinal':ordinal,'label':label,'semcrys_id':i})
   reg=build_registry(entries);data=' '.join(x['surface'] for x in entries).encode();stream=integerize(data,reg);assert restore(stream,reg)==data and stream['semantic_event_count']==len(entries)
   # Independently reconstruct the R2 instruction operands from the original symbolic lowering.
   ords=local['ordinals'];rules=[]
   for row in local['rules']:
    label=ords['rule'][row['rule']];ins=e['instructions'][label];slots=row['slot_labels'];assert [[slots[i],ords['type'][row['slot_types'][i]]] for i in range(len(slots))]==ins['variables']+ins['allocate'];assert sorted(slots[i] for i in range(row['lhs_count']) if row['delete_mask']>>i&1)==ins['delete'];assert [[slots[x],ords['relation'][l],slots[y]] for x,l,y in row['required_edges']]==ins['require_edges'];assert [[slots[x],ords['relation'][l],slots[y]] for x,l,y in row['added_edges']]==ins['add_edges'];rules.append(label)
   assert rules==sorted(e['instructions']) and local['actions']==q['actions'] and local['obligations']==e['projection']['obligations'];sem.append({'case':b['case'],'local_root':local['local_root'],'scope':scope,'registry':reg,'stream':stream,'ordinal_mapping':mapping,'standing':'SCOPED_CANDIDATE_ONLY_NO_GLOBAL_CANONICAL_IDENTITY','authority_effect':'NONE'})
   source={'kind':'occurrence','subject':v};sealed=infra.seal_binding(source,wheel);checked=infra.verify_binding({'source':source,'sealed':sealed,'expected_binding_root':sealed['native']['binding']['binding_root'],'expected_custody_root':sealed['custody_root']},wheel);cmba.append({'case':b['case'],'sealed':sealed,'checked':checked})
   payloads={'occurrence.json':m.canonical(o),'local-ir.json':m.canonical(local),'registry.json':m.canonical(reg),'software.json':m.canonical(software)};manifest=thr_cas.build_thr_manifest(application_id='CGRE.NATIVE.R4',payloads=payloads,meaning={'model_root':e['projection']['model_root'],'registry_root':reg['registry_root'],'executable_root':scope},admissibility={'current_use':'NOT_ESTABLISHED','authority_effect':'NONE'},locality={'software_root':swroot,'jurisdiction':'LOCAL_UNBOUND'},receipts={'occurrence_root':o['occurrence_root'],'receipt_head':o['head'],'cmba_binding_root':checked['binding_root']});assert thr_cas.verify_thr_manifest(manifest,payloads=payloads)==manifest;thr.append({'case':b['case'],'manifest':manifest,'standing':'THR_STRUCTURAL_ROUNDTRIP','authority_effect':'NONE'})
   # Actual UCL pipeline only supports PURE_ELIGIBILITY. Lower witnessed graph reachability,
   # never relabel this as a compiler for arbitrary CGRE transformations.
   if b['case']!='dense-24':
    sq={'executable':e,'expected_root':scope,'goal_type':q['plan']['goal_type']};g=native('search',sq,[scope,m.digest(sq)]);assert g==rt.search(sq,False) and g['goal_index'] is not None
    con=read(u/'fixtures/eligibility-contract.json');con['contract_id']='CGRE.R4.'+b['case'];con['problem']={'schema':'ucl.op.eligibility_problem.v1','nodes':[str(i) for i in range(len(g['states']))],'edges':[{'id':f'e{i:06}','from':str(x),'to':str(y),'labels':['APPLIED']} for i,(x,y,act) in enumerate(g['edges'])],'source':'0','target':str(g['goal_index']),'required_labels':['APPLIED'],'max_visits':len(g['states'])};con['resource_budget']['steps']=max(1000,len(g['states']));comp=compile_contract(con);sol=solve(con['problem'],ReservationLedger(con['resource_budget']));checked_=verify_result(con['problem'],sol);real=compile_and_run(comp['representations']['P06_RESTRICTED_C']);assert sol['eligible'] and checked_['status']=='PASS' and real['status']=='PASS' and real['stdout']=='ELIGIBLE';ceir.append({'case':b['case'],'search_root':m.digest(g),'contract':con,'compilation':comp,'reference_witness':sol,'witness_check':checked_,'native_c':real,'scope':'WITNESSED_TRANSITION_GRAPH_REACHABILITY_ONLY'})
  write(a.out/'semcrys.json',sem);write(a.out/'cmba.json',cmba);write(a.out/'thr.json',thr);write(a.out/'ceir-reachability.json',ceir);print('Scoped SemCrys / CMBA / THR',len(sem),len(cmba),len(thr),'CEIR',len(ceir),flush=True)
  # Selection uses actual UCM RSC, based exclusively on freshly checked finite arms.
  template=read(at/'evidence/native-rsc.json')[0]['contract'];selections=[]
  for horizon,rows in [('SINGLE_COLD',ev['benchmarks']),('FOUR_FRESH',ev['reuse_horizon'])]:
   for b in rows:
    c=copy.deepcopy(template);c.pop('root');cid='CGRE.R4.'+b['case'].upper()+'.'+horizon;keys=sorted(b['median_ns']);c['contract_id']=cid;c['subject'].update(subject_id=cid,subject_schema='mosaic.cgre.r4.search-court.v1',source_roots=['sha256:'+b['input_root'],'sha256:'+b['result_root']],preserved_identity=['LABELED_STATES','ORDERED_EDGES','REFUSALS','LOGICAL_WORK','GOAL_AND_PLAN','FRESH_COMPUTATION']);c['possibility']['excluded_claims']=['general equivalence','persistent cache adoption','production authority'];c['axes'][0].update(label='Checked search realization',domain={'values':keys},default=keys[0]);c['constraints'][0].update(terms={'axis':'ENGINE','values':keys},explanation='Exact fixture correspondence before measured preference');c['objectives'][0]['measurement']='Observed whole session median ns including readback and comparison';c['lowering']['targets'][0].update(target_id='CGRE.R4.LOCAL.SEARCH',preservation_criteria=c['subject']['preserved_identity'],known_losses=['Finite host fixture; no canonical CGRE rewrite CEIR']);c=rsc.validate_contract(c);items=[{'configuration':{'ENGINE':k},'metrics':{'TOTAL_NS':b['median_ns'][k]}} for k in keys];selected=rsc.select_configuration(c,items);assert selected['status']=='PASS_SELECTED' and b['median_ns'][selected['selected_configuration']['ENGINE']]==min(b['median_ns'].values());projection=rsc.project_to_ucl_tessera(c);selections.append({'case':b['case'],'situation':horizon,'contract':c,'selection':selected,'projection':projection,'timing_evidence_root':m.digest(b)})
  write(a.out/'rsc.json',selections);print('UCM RSC selections',len(selections),flush=True)
  # Reuse the original source-pinned receiver fixture on an actual R4 checkpoint.
  b=ev['bindings'][0];q=b['request'];v=pinned(q,b['occurrence']);checkpoint=native('checkpoint-prepare',v,p_args(v));assert checkpoint==cp.prepare(v);exchange=integ.prepare({'executable':q['executable'],'expected_root':q['expected_root'],'software_root':swroot});inp={'exchange':exchange,'checkpoint':checkpoint};write(a.out/'ucm-input.json',inp);z=subprocess.run([sys.executable,'-B',str(r/'integrations/continuity/ucm_worker.py'),str(u),str(r)],input=m.canonical(inp),capture_output=True,timeout=120);assert z.returncode==0,z.stderr.decode();receiver=json.loads(z.stdout);write(a.out/'ucm-receiver.json',receiver);assert receiver['ccp']['decision']['decision']=='UNRESOLVED' and receiver['pippi']['turn']['status']=='HELD'
  # The exact private UGK fixture, not a production gate. Pure result binding only.
  bindroot=cmba[0]['checked']['binding_root'];z=subprocess.run([sys.executable,'-B',str(r/'integrations/ugk/qualify_fixture.py'),'--kit',str(a.kit),'--binding-root',bindroot],capture_output=True,timeout=120);assert z.returncode==0,z.stderr.decode();ugk=json.loads(z.stdout);write(a.out/'ugk.json',ugk);assert ugk['chain_integrity'] and ugk['authority_effect']=='NONE';summary={'schema':'mosaic.cgre.r4.receiver-qualification.v1','pins':PINS,'ucm_manifest_members':len(um['members']),'ucm_manifest_root':um['root'],'semcrys_registries':len(sem),'semcrys_entries':sum(x['registry']['entry_count'] for x in sem),'cmba_structural_bindings':len(cmba),'thr_manifests':len(thr),'ceir_reachability_cases':len(ceir),'rsc_search_selections':len(selections),'rsc_numeric_fixture_cases':len(receiver['rsc']['cases']),'amcas':receiver['amcas']['doctor']['readiness'],'ccp':receiver['ccp']['decision']['decision'],'pippi':receiver['pippi']['turn']['status'],'ugk_fixture':ugk['standing'],'production_authority':'NOT_ESTABLISHED','authority_effect':'NONE'};write(a.out/'summary.json',summary);print(summary,flush=True)
if __name__=='__main__':main()
