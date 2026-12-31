"""Fresh read-only donor witnesses from exact source pins, not authority."""
import json
from . import model as m
from ucm.native_core import validate_native_program,lower_native_program,execute_native_reference,native_core_profile
from uclop.canonical import Refusal
from mosaic_cgre.model import compile_model,digest
from mosaic_cgre.runtime import lower,execute,rewrite
from mosaic_mcct.substrate2.api import pack_graph,pack_rsc,pack_ucl
from mosaic_mcct.substrate2.campaign import expected_rsc
from mosaic_mcct.substrate3.pipeline import make_rsc

def graph(p,start,count,q):
 ins=p['instructions'];types={'i'+digest(r):r for r in ins};nodes={f'n{i}':'i'+digest(r) for i,r in enumerate(ins)}
 def g(indices):return {'nodes':{f'n{i}':nodes[f'n{i}'] for i in indices},'edges':sorted([[f'n{i}','next',f'n{j}'] for i,j in zip(indices,indices[1:])])}
 full=g(list(range(len(ins))));left=g(list(range(start-1,start+count+1)));right=g([start-1,start+count]);expected=g(list(range(start))+list(range(start+count,len(ins))))
 rel=sorted({(a['nodes'][x],a['nodes'][y]) for a in (full,right) for x,_,y in a['edges']});model={'schema':'mosaic.cgre.semantic-ir.v0.1','model_id':'r2_'+p['program_id'],'model_version':'0.1','profile':'graph','authority_mode':'STANDALONE_CANDIDATE','types':sorted(types),'relations':{'next':[list(x) for x in rel]},'initial':full,'rules':{'reduce':{'lhs':left,'rhs':right}},'active':['reduce'],'ceiling':['reduce'],'edits':{},'initial_epoch':0,'pc_labels':[],'halt_labels':[],'expressions':{},'invariants':['ACTIVE_SUBSET_CEILING','ATOMIC_REWRITE','TYPED_GRAPH'],'limits':{'match_candidates':128,'precision_bits':128,'states':4,'steps':1},'observation':{'identity':'EXACT_LABELS','topology':'REACHABILITY_UPPER_SETS'},'evidence_policy':{'approval_mode':'EXTERNAL_ONLY','external_effects':False,'numeric_standings':['EXACT','ENCLOSURE','DIAGNOSTIC_ONLY','HELD'],'transition_receipts':True}}
 proj=compile_model(model);e=lower({'projection':proj,'guards':{}});match={n:n for n in left['nodes']};req={'executable':e,'expected_root':e['executable_root'],'plan':{'schema':'mosaic.cgre.planning-ir.v0.1','model_root':proj['model_root'],'goal_type':nodes[f'n{len(ins)-1}'],'candidate_rules':['reduce'],'status':'PROPOSED','authority_effect':'NONE'},'actions':[{'rule':'reduce','match':match}]};occ=execute(req)
 m.need(len(occ['events'])==1 and occ['events'][0]['standing']=='APPLIED' and occ['final']['graph']==expected,'CGRE_OCCURRENCE');# Traverse the donor graph, never assume its output ordering.
 cur='n0';seen=[];recovered=[]
 while True:
  m.need(cur not in seen and cur in expected['nodes'],'GRAPH_CHAIN');seen.append(cur);recovered.append(types[expected['nodes'][cur]]);nxt=[y for x,l,y in expected['edges'] if x==cur and l=='next'];m.need(len(nxt)<=1,'GRAPH_BRANCH')
  if not nxt:break
  cur=nxt[0]
 m.need(set(seen)==set(expected['nodes']) and recovered==q['instructions'],'GRAPH_CORRESPONDENCE');wire,binding=pack_graph(full,e['instructions']['reduce'],match)
 return {'request':req,'occurrence':occ,'type_dictionary':types,'wire_hex':wire.hex(),'binding':binding,'expected':{'status':'APPLIED','graph':expected,'fresh':{}},'candidate_program_root':q['program_root']}

def run():
 m.need(native_core_profile()['profile_root']==m.PROFILE,'PROFILE_PIN');base=json.loads((m.ROOT/'contracts/realization-space.json').read_bytes());out={}
 for c in m.roster():
  if c['kind']=='control':continue
  p,s,n,policy=m.decode(c['raw']);q=m.candidate(p,s,n);vs=[];rec={}
  for a in (p,q):
   if a is None:continue
   m.need(validate_native_program(a)==a,'SOURCE');projection=lower_native_program(a);m.need(projection==m.projection(a),'PROJECTION');v=m.outcome(a);checked=m.checked(v,p['expected_result_i64']);
   try:r=execute_native_reference(a);m.need(checked==0 and (r['result_i64'],r['steps'])==(v[1],v[2]),'DONOR_VM')
   except Refusal as ex:r={'status':'REFUSED','reason':ex.code};m.need(m.vm.CODES[ex.code]==checked,'DONOR_VM_REFUSAL')
   vs.append({'root':a['program_root'],'projection_hex':projection.hex(),'wire_hex':pack_ucl(a).hex(),'checked':r,'raw_outcome':list(v),'checked_code':checked})
  rec['programs']=vs
  if q is not None:
   rec['graph']=graph(p,s,n,q);metric='BYTES' if policy else 'STEPS';rows=[{'configuration':{'VARIANT':'BASELINE' if i==0 else 'CANDIDATE','CORRESPONDS':vs[0]['checked_code']==0 and v['checked_code']==0,'PINNED':True,'LOCAL_ONLY':True},'metrics':{metric:len(bytes.fromhex(v['projection_hex'])) if policy else v['raw_outcome'][2] if v['checked_code']==0 else 1000001,'BASELINE_TIE':i}} for i,v in enumerate(vs)]
   contract=make_rsc(base,p,'SIZE' if policy else 'WORK');r,up,t=expected_rsc(contract,rows);decoded=m.unpack_output(bytes.fromhex(m.reference(c['raw'])['output_hex']));m.need(decoded['choice']==(0 if r['selected_index'] is None else r['selected_index']+1),'DONOR_RSC');rec['rsc']={'contract':contract,'rows':rows,'expected':r,'upstream':up,'tessera_projection':t,'wire_hex':pack_rsc(contract,rows).hex()}
  out[c['id']]=rec
 return out
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,separators=(',',':')))
