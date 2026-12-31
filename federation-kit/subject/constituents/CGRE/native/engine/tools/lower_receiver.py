#!/usr/bin/env python3
"""Proposed CGRE rewrite target for UCM, not a registered CEIR operation.
Uses actual pinned UCM obligation inventory/conservation, not a shadow UCM compiler.
Reconstructs frozen executable from native local ordinal instructions.
"""
import argparse,copy,hashlib,json,subprocess,sys,tempfile,zipfile
from pathlib import Path
from lineage_input import frozen_reference
ROOT=Path(__file__).resolve().parents[1]
REF='c828669858a6b3b3e08f1ba9e14de877558d9b5df089b6c57ea424798190e1de'
UCM='65767d695889f55b45aca2feb88c885f52c13663d46387908c70f1358a5ad92d'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def need(ok,msg):
 if not ok:raise ValueError(msg)
def reconstruct(local,context,guards,model,rt):
 ords=local['ordinals'];rules={};edits={};types=ords['type'];relations=ords['relation'];names=ords['rule'];need(len(names)==len(local['rules']),'rule roster')
 for i,row in enumerate(local['rules']):
  need(row['rule']==i,'rule ordinal');labels=row['slot_labels'];ts=row['slot_types'];n=row['lhs_count'];mask=row['delete_mask'];need(0<=n<=len(labels)==len(ts) and len(set(labels))==len(labels) and mask>>n==0,'slot domain');nodes={x:types[t] for x,t in zip(labels,ts)}
  lhs={k:nodes[k] for k in labels[:n]};rhs={k:nodes[k] for j,k in enumerate(labels) if not (mask>>j)&1}
  def edge(e):a,l,b=e;return [labels[a],relations[l],labels[b]]
  rules[names[i]]={'lhs':{'nodes':lhs,'edges':[edge(x) for x in row['required_edges']]},'rhs':{'nodes':rhs,'edges':[edge(x) for x in row['added_edges']]}}
  if row['edit'] is not None:edits[names[i]]=row['edit']
  need(row['identity_candidate']==int(not mask and n==len(labels) and row['required_edges']==row['added_edges']),'identity condition')
 source=copy.deepcopy(context);source.update(rules=rules,edits=edits);projection=model.compile_model(source);return rt.lower({'projection':projection,'guards':guards})
def compile_candidate(q,local,model,rt,root,inventory,conserve):
 e,m=rt.bind(q);need(local['local_root']==model.digest({k:v for k,v in local.items() if k!='local_root'}),'local root');need(local['executable_root']==e['executable_root'] and local['request_root']==model.digest(q),'local pins');need(local['profile']==m['profile'] and local['limits']==m['limits'] and local['plan']==q['plan'] and local['actions']==q['actions'] and local['obligations']==e['projection']['obligations'],'local semantics')
 context={k:v for k,v in m.items() if k not in ('rules','edits')};decoded=reconstruct(local,context,e['guards'],model,rt);need(decoded==e,'exact executable reconstruction')
 need(local['ordinals']['type']==m['types'] and local['ordinals']['relation']==sorted(m['relations']) and local['ordinals']['rule']==sorted(m['rules']),'scoped ordinal roster')
 items=[{'id':k,'kind':'CGRE_SOURCE_OBLIGATION','statement':k,'source_ref':'SOURCE:'+e['executable_root'],'assumptions':['frozen model profile and external pins'],'required_evidence':['CGRE_RECEIVER_CHECK_REQUIRED'],'severity':'HIGH'} for k in local['obligations']]
 source=inventory(items,root(e));previous=source;stages=[];maps=[]
 representations=[('GOML_CANDIDATE',{'profile':m['profile'],'model_root':e['projection']['model_root'],'semantic_domains':e['projection']['domains'],'effects':[]}),('GSOL_CANDIDATE',{'context':context,'symbolic_instructions':e['instructions'],'program_edits':m['edits'],'guards':e['guards'],'semantic_law':'ORDERED_INJECTIVE_ATOMIC_REWRITE_WITH_GUARD_AND_POST_INVARIANTS','authority_effect':'NONE'}),('MCIR_LAW_CANDIDATE',{'ordinal_program':local,'context':context,'guards':e['guards'],'logical_order':['GUARD','MATCH','ATOMIC_CANDIDATE','ACTIVE_CEILING','POST_INVARIANTS','COMMIT_OR_REFUSE','WITNESS'],'note':'descriptive law, native process is existing R4 realization; not a newly executable CEIR'}),('CEIR_CANDIDATE',{'source_executable_root':e['executable_root'],'local_root':local['local_root'],'roundtrip_executable_root':decoded['executable_root'],'required_receiver_checks':local['obligations'],'numeric_checker':'cg5_numeric_check','standing':'UNREGISTERED_RECEIVER_TARGET'})]
 for stage,rep in representations:
  rep={'schema':'mosaic.cgre.r5.'+stage.lower()+'.v1',**rep,'obligation_ids':local['obligations']};rr=root(rep);target=inventory([dict(x,source_ref=stage+':'+rr) for x in items],rr);edges=[{'from_id':x['id'],'to_ids':[x['id']],'disposition':'PRESERVED','edge_kind':'LOWERS','evidence_refs':[rr],'reason':'Named source obligation retained, not discharged'} for x in items];mapping=conserve(previous,target,edges,pass_id=stage);need(mapping['status']=='PASS_CONSERVED','actual UCM conservation');stages.append({'stage':stage,'representation':rep,'representation_root':rr,'inventory':target});maps.append(mapping);previous=target
 body={'schema':'mosaic.cgre.r5.receiver-lowering-candidate.v1','source_executable_root':e['executable_root'],'source_request_root':model.digest(q),'roundtrip_executable_root':decoded['executable_root'],'source_inventory':source,'stages':stages,'maps':maps,'standing':'LOCAL_ROUNDTRIP_RECEIVER_UNREGISTERED','authority_effect':'NONE'};return dict(body,candidate_root=root(body))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--ucm',type=Path,required=True);p.add_argument('--binary',type=Path,required=True);p.add_argument('--search-evidence',type=Path,required=True);p.add_argument('--evidence-sha256',required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();need(not a.out.resolve().is_relative_to(ROOT),'write outside source');need(sha(a.ucm)==UCM and sha(a.search_evidence)==a.evidence_sha256,'external archive/evidence pin');ev=json.loads(a.search_evidence.read_bytes());b=a.binary.resolve();need(sha(b)==ev['binary_sha256'],'binary identity')
 with tempfile.TemporaryDirectory() as td:
  t=Path(td);archive=frozen_reference();need(sha(archive)==REF,'reference pin');zipfile.ZipFile(archive).extractall(t);zipfile.ZipFile(a.ucm).extractall(t);r=t/'mosaic-cgre';u=t/'mosaic-ucm-main';subprocess.run([sys.executable,'-B',str(r/'VERIFY.py')],check=True,capture_output=True);sys.path[:0]=[str(r/'src'),str(u/'src')];from mosaic_cgre import model,runtime as rt;from uclop.canonical import root,Refusal;from uclop.obligations import inventory,conserve;from uclop.pipeline import validate_contract
  manifest=json.loads((u/'MANIFEST.json').read_bytes());need(root({k:v for k,v in manifest.items() if k!='root'})==manifest['root'] and all(sha(u/x['path'])==x['sha256'] for x in manifest['members']),'UCM manifest')
  results=[]
  for fixture in ev['bindings']:
   q=fixture['request'];z=subprocess.run([str(b),'lower-local',q['expected_root'],model.digest(q)],input=model.canonical(q),capture_output=True,check=True,timeout=60);local=json.loads(z.stdout);need(local==fixture['local'],'native lowering correspondence');candidate=compile_candidate(q,local,model,rt,root,inventory,conserve);results.append({'case':fixture['case'],'candidate':candidate})
  # Actual receiver's existing operation grammar is authoritative. No fake acceptance.
  con=json.loads((u/'fixtures/eligibility-contract.json').read_bytes());con['operation_kind']='CGRE_BOUNDED_REWRITE';refused=None
  try:validate_contract(con)
  except Refusal as exc:refused=str(exc)
  need(refused is not None and 'CONTRACT_OPERATION_UNSUPPORTED' in refused,'receiver operation standing changed')
  body={'schema':'mosaic.cgre.r5.receiver-proposal-court.v1','ucm_manifest_root':manifest['root'],'ucm_members_checked':len(manifest['members']),'binary_sha256':sha(b),'cases':results,'roundtrip_count':len(results),'conservation_maps':sum(len(x['candidate']['maps']) for x in results),'actual_receiver_refusal':refused,'standing':'UNREGISTERED_CGRE_TARGET','authority_effect':'NONE'};a.out.write_text(json.dumps(body,indent=2,sort_keys=True)+'\n');print(len(results),body['conservation_maps'],refused)
if __name__=='__main__':main()
