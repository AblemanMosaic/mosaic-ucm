"""Source-bound I64 validation, UCLN projection and matched chain proposals."""
import hashlib,json,struct,re
from pathlib import Path
from mcct_general2 import frontend as f, source_oracle
from mcct_substrate6 import model as vm
ROOT=Path(__file__).resolve().parents[1]
FILES=['fixtures/maturity3r2/jsonscan.hlir','fixtures/maturity3r2/jsontree.hlir','fixtures/maturity3r2/jsonemit.hlir','fixtures/maturity6r2/sha256.hlir','fixtures/maturity6r1/i64vm.hlir','fixtures/maturity6r2/srcvalid.hlir','fixtures/maturity6r2/srcproj.hlir','fixtures/maturity6r2/srcrun.hlir']
CONFIG={'entry':['srcrun','main'],'resource_envelope':f.JOURNAL_ENVELOPE,'limits':dict(fuel=1_000_000_000,heap_cells=3_000_000,allocations=131072,call_depth=96,loop_limit=524288,input_max=262144)}
MAGIC=b'MCCTSR02';PROFILE='d10c48780ee769b5dbd2ba8f1c15712d927dff1736a2f80e63a3ce8abcf9a932'
BOUND={'standing':'INFORMATION_ONLY','authority_effect':'NONE','real_a5':False,'g0':'CLOSED'}
KEYS={'schema','program_id','profile_root','registers','max_steps','instructions','expected_result_i64','program_root',*BOUND}
need=vm.need
sha=lambda b:hashlib.sha256(b).hexdigest()
canonical=lambda p:json.dumps(p,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode('utf-8')
def sources():return [(ROOT/p).read_bytes() for p in FILES]
def make():
 ss=sources();return f.link([f.compile_module(s) for s in ss],CONFIG),source_oracle.check_sources(ss,CONFIG)
def program(id,regs,ins,budget,expect):
 p=dict(schema='mosaic.ucm.native-core-program.v0.1',program_id=id,profile_root=PROFILE,registers=regs,instructions=ins,max_steps=budget,expected_result_i64=expect,**BOUND);return {**p,'program_root':sha(canonical(p))}
def pack(p,start=0,count=0,policy=0):return MAGIC+vm.words(start,count,policy)+canonical(p)
def validate(p):
 need(type(p) is dict and set(p)==KEYS,'KEYS');need(p['schema']=='mosaic.ucm.native-core-program.v0.1' and p['profile_root']==PROFILE,'PROFILE');need(type(p['program_id']) is str and re.fullmatch('[A-Za-z_][A-Za-z0-9_.:-]{0,127}',p['program_id']) is not None,'ID')
 need(all(type(p[k]) is type(v) and p[k]==v for k,v in BOUND.items()),'BOUNDARY');need(type(p['expected_result_i64']) is int and vm.MIN<=p['expected_result_i64']<=vm.MAX,'EXPECT');vm.pack_vm(p['registers'],p['instructions'],p['max_steps']);need(p['program_root']==sha(canonical({k:v for k,v in p.items() if k!='program_root'})),'ROOT');return p
def projection(p):
 ins=p['instructions'];code=(''.join(r['op']+('\t'+str(r['arg']) if 'arg' in r else '')+'\n' for r in ins)).encode('ascii');rows=p['registers'];header=f'UCM-NATIVE-CORE\t1\tI64\nPROGRAM\t{p["program_id"]}\nREGISTERS\t{len(rows)}'+''.join('\t'+str(v) for v in rows)+f'\nMAX_STEPS\t{p["max_steps"]}\nINSTRUCTIONS\t{len(ins)}\nCODE_SHA256\t{sha(code)}\nBEGIN\n';body=header.encode('ascii')+code;return body+f'END\t{len(ins)}\t{sha(body)}\n'.encode('ascii')
def decode(raw):
 need(len(raw)>32 and raw[:8]==MAGIC,'WIRE');start,count,policy=struct.unpack_from('<3Q',raw,8);need(policy<2 and (start==0)==(count==0),'REQUEST');p=json.loads(raw[32:].decode('ascii'));need(canonical(p)==raw[32:],'CANONICAL');validate(p);return p,start,count,policy
def candidate(p,start,count):
 if not count:return None
 ins=p['instructions'];need(0<start<len(ins) and 0<count<len(ins)-start and all(r['op'] not in ('JZ','JMP','HALT') for r in ins[:-1]),'CHAIN');return program(p['program_id'],p['registers'],ins[:start]+ins[start+count:],p['max_steps'],p['expected_result_i64'])
def outcome(p):return vm.execute(p['registers'],p['instructions'],p['max_steps']) if p is not None else (10,0,0)
def checked(v,e):return v[0] or (0 if v[1]==e else 9)
def reference(raw):
 if len(raw)>CONFIG['limits']['input_max']:return {'status':'INPUT_REFUSED','reason':'INPUT_LIMIT'}
 try:
  p,start,count,policy=decode(raw);q=candidate(p,start,count);a,b=outcome(p),outcome(q);ap,bp=projection(p),projection(q) if q else b'';ac,bc=checked(a,p['expected_result_i64']),checked(b,p['expected_result_i64']);choice=0 if ac else 2 if not bc and (len(bp)<len(ap) if policy else b[2]<a[2]) else 1
  return vm.computed(vm.words(choice,*a,ac,*b,bc,len(ap),len(bp))+bytes.fromhex(p['program_root'])+ap+bp)
 except (ValueError,TypeError,KeyError,IndexError,UnicodeError,OverflowError):return vm.refuse()
def unpack_output(b):
 need(len(b)>=120,'RESULT_HEADER');vals=struct.unpack_from('<11Q',b);a,c=vals[-2:];need(len(b)==120+a+c,'RESULT_LENGTH');return {'choice':vals[0],'baseline':(vals[1],vm.signed(vals[2]),vals[3]),'baseline_checked':vals[4],'candidate':(vals[5],vm.signed(vals[6]),vals[7]),'candidate_checked':vals[8],'source_root':b[88:120].hex(),'baseline_projection':b[120:120+a],'candidate_projection':b[120+a:]}

def roster():
 from mosaic_mcct.substrate1.fixtures import vm_cases,row,MIN,MAX
 from mosaic_mcct.substrate3.fixtures import cases
 for c in vm_cases():
  p=program('r2_'+c['name'],c['registers'],c['instructions'],c['max_steps'],c['expected_result_i64']);raw=pack(p)
  yield {'id':'vm/'+c['name'],'kind':'vm','raw':raw,'interpret':c['name'] in ('ADD_5_5','DIV_0_4','registers','jmp_forward','terminal_empty','loop_2','duplicate_drop','step_limit_short')}
 for c in cases():
  if not c['compute']:continue
  p=program(c['id'],[c['value']],vm.programs(c)[0],c['max_steps'],c['expected']);yield {'id':'chain/'+c['id'],'kind':'chain','raw':pack(p,1,2,int(c['policy']=='SIZE')),'interpret':c['id'] in ('add_0','nonneutral_add','baseline_step_refusal','wrong_expectation')}
 ins=[row('LOAD',0),row('DUP'),row('DROP'),row('PUSH',0),row('ADD'),row('STORE',1),row('LOAD',1),row('HALT')]
 for s,n in ((1,2),(3,2),(1,4),(5,2),(2,1),(4,1),(1,6)):
  for policy in (0,1):yield {'id':f'chain/extended_{s}_{n}_{policy}','kind':'chain','raw':pack(program(f'extended_{s}_{n}_{policy}',[42,0],ins,8,42),s,n,policy),'interpret':s==1 and policy==0}
 p=program('_id.1:-',[MIN,MAX], [row('LOAD',0),row('HALT')],2,MIN);yield {'id':'vm/identifier_punctuation','kind':'vm','raw':pack(p),'interpret':True}
 p=program('a'*128,[42],[row('LOAD',0),row('HALT')],2,42);yield {'id':'vm/identifier_limit','kind':'vm','raw':pack(p),'interpret':False}
 p=program('source_control',[42],[row('LOAD',0),row('DUP'),row('DROP'),row('HALT')],4,42)
 def changed(**kw):
  v={**p,**kw};v.pop('program_root');return {**v,'program_root':sha(canonical(v))}
 controls={'empty':b'','short-header':MAGIC,'wrong-magic':b'MCCTNO02'+pack(p)[8:],'noncanonical':pack(p)[:32]+json.dumps(p).encode(),'root-mismatch':pack({**p,'program_root':'0'*64}),'wrong-profile':pack(changed(profile_root='0'*64)),'bad-id':pack(changed(program_id='1invalid')),'bad-op':pack(changed(instructions=[row('UNKNOWN'),row('HALT')])),'bad-register':pack(changed(instructions=[row('LOAD',1),row('HALT')])),'bad-budget':pack(changed(max_steps=0)),'nonterminal':pack(changed(instructions=[row('LOAD',0)])),'effect-boundary':pack(changed(real_a5=True)),'wrong-arity':pack(changed(instructions=[{'op':'DUP','arg':0},row('HALT')])),'rewrite-terminal':pack(p,1,3),'rewrite-entry':pack(p,0,1),'rewrite-branch':pack(program('branch',[],[row('JMP',1),row('PUSH',42),row('HALT')],3,42),1,1),'rewrite-policy':pack(p,1,2,2)}
 for id,raw in controls.items():yield {'id':'control/'+id,'kind':'control','raw':raw,'interpret':id in ('root-mismatch','bad-register','rewrite-terminal','effect-boundary')}
