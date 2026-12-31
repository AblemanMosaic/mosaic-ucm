"""Actual pinned donor validation/compilation; subprocess, no live authority."""
import copy,itertools,json
from . import model as m
from ucm.realization import validate_contract,validate_configuration,trace_preservation,project_to_ucl_tessera
from ucm.amcas import validate_contract as validate_amcas,compile_contract
from uclop.canonical import root,canonical_bytes
from mosaic_mcct.substrate2.fixtures import rsc_contract
from . import ucl_witness
UCL={}; MACHINES={}

def constraint(id,c,b,a,interpret=False):
 c=validate_contract(c);x=validate_configuration(c,b);y=validate_configuration(c,a);t=trace_preservation(c,b,a);proj=project_to_ucl_tessera(c);raw=m.pack_constraint(c,b,a)
 expected={'before_admissible':x['status']=='PASS_ADMISSIBLE','after_admissible':y['status']=='PASS_ADMISSIBLE','preserved':t['status']=='PASS_PRESERVED','changed_axes':t['changed_axes'],'frozen_axis_violations':t['frozen_axis_violations'],'before_checks':x['constraint_checks'],'after_checks':y['constraint_checks'],'hard_ids':[r['obligation_id'] for r in proj['ucl_hard_obligations']]}
 if c['root'] not in MACHINES:UCL[c['root']],MACHINES[c['root']]=ucl_witness.build(c)
 machine=MACHINES[c['root']];checks=[machine.call('checks',[cfg]) for cfg in (b,a)];m.need(checks==[[r['status']=='PASS' for r in expected[key]] for key in ('before_checks','after_checks')],'UCL_EXECUTION');
 v=m.reference('constraint',raw);m.need(m.decode_constraint(bytes.fromhex(v['output_hex']),c)==expected,'CONSTRAINT_DONOR');# full projection reconstructs exact donor commitment, membership from native flags, untouched preferences.
 body={**proj,'ucl_hard_obligations':[{'obligation_id':r['id'],'constraint':r,'subject_root':root(c['subject'])} for r in c['constraints'] if r['id'] in expected['hard_ids']]};body.pop('root');m.need({**body,'root':root(body)}==proj,'PROJECTION')
 return dict(id='constraint/'+id,lane='constraint',raw_hex=raw.hex(),expected=v,interpret=interpret,contract=c,before=b,after=a,donor={'before':x,'after':y,'trace':t,'projection':proj},decoded=expected,ucl_checks=checks)

def obligation(id,c,interpret=False):
 c=validate_amcas(c);ir=compile_contract(c);raw=m.pack_obligation(c);v=m.reference('obligation',raw);m.need(bytes.fromhex(v['output_hex'])==canonical_bytes(ir['obligations']),'AMCAS_DONOR');return dict(id='obligation/'+id,lane='obligation',raw_hex=raw.hex(),expected=v,interpret=interpret,contract=c,donor=ir)

def rebind(c):
 c.pop('contract_root',None);c['contract_root']=root(c);return c

def run():
 c=json.loads((m.ROOT/'contracts/amcas-contract.json').read_bytes());ir=compile_contract(c);m.need(ir==json.loads((m.ROOT/'contracts/amcas-compiled-ir.json').read_bytes()),'PARENT_AMCAS_DRIFT');base=validate_contract(c['realization_contract']);default={a['id']:a['default'] for a in base['axes']};rows=[]
 for i,(target,path,profile,evidence) in enumerate(itertools.product(['X86_64','RISCV64','AARCH64'],['GCC_BASELINE','HLIR_CEIR_DIRECT','GCC_CANDIDATE'],['RESEARCH','COMPREHENSIVE'],['BASELINE','FULL'])):
  rows.append(constraint('parent-'+str(i),base,default,{**default,'TARGET_ISA':target,'PATH':path,'PROFILE':profile,'EVIDENCE_MODE':evidence},i in (0,7)))
 p=rsc_contract(base,'EXACT_DEFAULTS');d={'MODE':'BASE','FLAG':False,'COUNT':0}
 for i,(mode,flag,count) in enumerate(itertools.product(['BASE','FAST','COMPACT','OTHER'],[False,True],range(-8,9,2))):
  rows.append(constraint('predicates-'+str(i),p,d,{'MODE':mode,'FLAG':flag,'COUNT':count},i in (0,4,9,17,28)))
 # Root/seed domain projection and full signed boundary cases, actual donor validates values.
 q=copy.deepcopy(p);q.pop('root');q['contract_id']='MCCT.T6R3.ROOT_SEED';q['axes']=[{**p['axes'][0],'id':'ROOT','value_type':'ROOT','domain':{'algorithm':'sha256','length':64},'default':'0'*64,'mutability':'FROZEN'},{**p['axes'][1],'id':'SEED','value_type':'SEED','domain':{},'default':0,'mutability':'INSTANCE'},{**p['axes'][2],'id':'I64','domain':{'minimum':-(1<<63),'maximum':(1<<63)-1},'default':0}];q['constraints']=[{**p['constraints'][0],'id':'ROOT_CHECK','severity':'HARD','operator':'NOT_EQUALS','terms':{'axis':'ROOT','value':'f'*64}},{**p['constraints'][0],'id':'SEED_CHECK','severity':'HARD','operator':'IN','terms':{'axis':'SEED','values':[0,(1<<63)-1]}},{**p['constraints'][0],'id':'SIGNED_RANGE','severity':'HARD','operator':'RANGE','terms':{'axis':'I64','minimum':-(1<<63),'maximum':-1}}];q=validate_contract(q);bd={'ROOT':'0'*64,'SEED':0,'I64':-1}
 for i,(r,s,x) in enumerate(itertools.product(['0'*64,'a'*64,'f'*64],[0,1,(1<<63)-1],[-(1<<63),-1,0,(1<<63)-1])):rows.append(constraint('root-seed-'+str(i),q,bd,{'ROOT':r,'SEED':s,'I64':x},i in (0,8)))
 rows.append(obligation('parent',c,True));v=copy.deepcopy(c)
 for key in ('capabilities','effects','acceptance'):v[key].reverse()
 v['cm1']['requirements'].reverse();rows.append(obligation('reordered',rebind(v)))
 v=copy.deepcopy(c);v['cm1']['requirements'][0]['applicability']='NOT_APPLICABLE';v['cm1']['requirements'][1]['applicability']='CONDITIONAL';v['cm1']['requirements'][1]['evidence_required']=False;v['capabilities'][0]['required']=False;v['acceptance'][0]['required']=False;v['effects']=[{'id':'FIXTURE_ONLY','capability_id':v['capabilities'][0]['id'],'effect_class':v['capabilities'][0]['effect_class'],'operation':'FIXTURE_CHECK','ceiling':'NONE'}];rows.append(obligation('conditional-effect',rebind(v),True))
 v=copy.deepcopy(c);v['cm1']['requirements']=[];v['capabilities']=[];v['effects']=[];v['acceptance']=[];rows.append(obligation('empty',rebind(v),True))
 v=copy.deepcopy(c);v['cm1']['requirements']=[{**c['cm1']['requirements'][0],'id':x} for x in ('a','a-','a.','a0','A','_a','a:' )];v['capabilities']=[];v['effects']=[];v['acceptance']=[];rows.append(obligation('identifier-order',rebind(v),True))
 for r in list(rows):
  if r['lane']=='obligation':
   rc=r['contract']['realization_contract'];defaults={x['id']:x['default'] for x in rc['axes']};pair=constraint('amcas-'+r['id'].split('/')[-1],rc,defaults,defaults,True);rows.append(pair);r['composition_case']=pair['id'];proj=m.project_tessera(rc,pair['decoded']['hard_ids']);m.need(m.assemble_ir(r['contract'],json.loads(bytes.fromhex(r['expected']['output_hex'])),proj)==r['donor'],'FULL_IR_COMPOSITION')
 rows.extend(m.controls());return {'cases':rows,'ucl_modules':UCL}
def pack_request(req):
 lane=req['lane'];contract=req['contract']
 if lane=='constraint':
  c=validate_contract(contract);validate_configuration(c,req['before']);validate_configuration(c,req['after']);raw=m.pack_constraint(c,req['before'],req['after']);binding=c['root']
 else:
  m.need(lane=='obligation','LANE');c=validate_amcas(contract);raw=m.pack_obligation(c);binding=c['contract_root']
 m.need(len(raw)<=m.CAP,'WIRE_LIMIT');return {'lane':lane,'contract_root':binding,'wire_hex':raw.hex(),**m.BOUND}
if __name__=='__main__':
 import sys
 from uclop.canonical import strict_loads
 print(json.dumps(pack_request(strict_loads(sys.stdin.read())) if sys.argv[1:]==['--pack'] else run(),sort_keys=True,separators=(',',':')))

