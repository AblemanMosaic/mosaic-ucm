"""Typed, bounded projections; full donor source validation is an external prerequisite."""
import hashlib, json, re, struct
from pathlib import Path
from mcct_general2 import frontend as f, source_oracle
from mcct_substrate6.model import words, computed, refuse, need
ROOT=Path(__file__).resolve().parents[1]
FIX=ROOT/'fixtures/maturity6r3'
BOUND={'standing':'INFORMATION_ONLY','authority_effect':'NONE','g0':'CLOSED','real_a5':False,'live_effect_grants':0}
OPS=('EQUALS','NOT_EQUALS','IN','RANGE','REQUIRES','FORBIDS_COMBINATION')
CATS=('ACCEPTANCE','CAPABILITY','CM1','EFFECT')
MAGIC={'constraint':b'MCCTCT03','obligation':b'MCCTOB03'}
CAP=524288

def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode('utf-8')
def sources(lane):return [(FIX/(lane+'.hlir')).read_bytes()]+([(ROOT/'fixtures/maturity6r2/sha256.hlir').read_bytes()] if lane=='obligation' else [])
def config(lane):return {'entry':[lane,'main'],'resource_envelope':f.JOURNAL_ENVELOPE,'limits':dict(fuel=1_000_000_000,heap_cells=262144,allocations=4096,call_depth=96,loop_limit=524288,input_max=524288)}
def make(lane):
 ss=sources(lane);cfg=config(lane);return f.link([f.compile_module(s) for s in ss],cfg),source_oracle.check_sources(ss,cfg)
def uints(raw):
 need(len(raw)%8==0,'ALIGNMENT');return struct.unpack('<'+'Q'*(len(raw)//8),raw)
def ident(x):
 need(type(x) is str and re.fullmatch('[A-Za-z0-9._:-]{1,128}',x) is not None,'IDENTIFIER_PROFILE');return x.encode('ascii')

def pack_constraint(c,before,after):
 """Caller must validate both configurations against the pinned donor domains."""
 axes=c['axes'];ids=[a['id'] for a in axes];need(1<=len(axes)<=64 and len(c['constraints'])<=128,'COUNTS');need(len(set(ids))==len(ids) and set(before)==set(after)==set(ids),'AXIS_SET')
 intern={a['id']:{} for a in axes}
 def val(axis,v):
  a=axes[ids.index(axis)];k=a['value_type']
  if k in ('INTEGER','SEED'):
   need(type(v) is int and -(1<<63)<=v<(1<<63),'INTEGER');return v+(1<<63)
  if k=='BOOLEAN':need(type(v) is bool,'BOOL');return int(v)
  if k=='ENUM':need(type(v) is str and v in a['domain']['values'],'ENUM');return a['domain']['values'].index(v)
  need(k=='ROOT' and type(v) is str and re.fullmatch('[a-f0-9]{64}',v),'ROOT');tab=intern[axis];return tab.setdefault(v,len(tab))
 arr=[]
 for a in axes:
  id=a['id'];arr.extend((val(id,before[id]),val(id,after[id]),int(a['mutability']=='FROZEN')))
 for row in c['constraints']:
  code=OPS.index(row['operator']);t=row['terms']
  if code<2:terms=[(t['axis'],t['value'])]
  elif code==2:terms=[(t['axis'],v) for v in t['values']]
  elif code==3:terms=[(t['axis'],t['minimum']),(t['axis'],t['maximum'])]
  elif code==4:terms=[(t[k]['axis'],t[k]['equals']) for k in ('if','then')]
  else:terms=sorted(t['assignments'].items())
  need(1<=len(terms)<=16 and row['severity'] in ('HARD','ADVISORY'),'TERMS_PROFILE');arr.extend((code,int(row['severity']=='HARD'),len(terms)))
  for axis,v in terms:arr.extend((ids.index(axis),val(axis,v)))
  arr.extend([0]*(2*(16-len(terms))))
 return MAGIC['constraint']+words(len(axes),len(c['constraints']),*arr)

def constraint_reference(raw):
 try:
  a=uints(raw);need(raw[:8]==MAGIC['constraint'] and len(a)>=3,'HEADER');na,nc=a[1:3];need(1<=na<=64 and nc<=128 and len(a)==3+3*na+35*nc,'LENGTH')
  ax=[a[3+3*i:6+3*i] for i in range(na)];need(all(x[2]<2 for x in ax),'FROZEN');checks=[]
  for i in range(nc):
   p=3+3*na+35*i;op,hard,n=a[p:p+3];need(op<6 and hard<2 and 1<=n<=16,'ROW');pairs=list(zip(a[p+3:p+3+2*n:2],a[p+4:p+3+2*n:2]));need(all(j<na for j,v in pairs) and not any(a[p+3+2*n:p+35]),'TERMS');need(n==1 if op<2 else n==2 if op in (3,4) else n>=2 if op==5 else True,'ARITY');need(op not in (2,3) or len({j for j,v in pairs})==1,'AXIS');need(op!=3 or pairs[0][1]<=pairs[1][1],'RANGE');need(op!=5 or len({j for j,v in pairs})==n,'DUPLICATE_AXIS')
   def check(side):
    xs=[ax[j][side] for j,v in pairs];ys=[v for j,v in pairs];matches=[x==y for x,y in zip(xs,ys)]
    return (matches[0] if op==0 else not matches[0] if op==1 else any(matches) if op==2 else ys[0]<=xs[0]<=ys[1] if op==3 else not matches[0] or matches[1] if op==4 else not all(matches))
   checks.append((int(check(0)),int(check(1)),hard))
  changed=[(int(x!=y),int(x!=y and z)) for x,y,z in ax];b=all(not h or x for x,y,h in checks);c=all(not h or y for x,y,h in checks);p=c and not any(y for x,y in changed)
  return computed(words(na,nc,int(b),int(c),int(p),*(n for x in changed+checks for n in x)))
 except (ValueError,TypeError,IndexError,struct.error):return refuse()

def decode_constraint(raw,c):
 a=uints(raw);na,nc,b,d,p=a[:5];need(na==len(c['axes']) and nc==len(c['constraints']) and len(a)==5+2*na+3*nc and all(v<2 for v in a[2:]),'OUTPUT');axs=c['axes'];cs=c['constraints'];x=a[5:5+2*na];y=a[5+2*na:];return {'before_admissible':bool(b),'after_admissible':bool(d),'preserved':bool(p),'changed_axes':sorted(axs[i]['id'] for i in range(na) if x[2*i]),'frozen_axis_violations':sorted(axs[i]['id'] for i in range(na) if x[2*i+1]),'before_checks':[{'constraint_id':r['id'],'severity':r['severity'],'status':'PASS' if y[3*i] else 'FAIL','refusal_code':r['refusal_code']} for i,r in enumerate(cs)],'after_checks':[{'constraint_id':r['id'],'severity':r['severity'],'status':'PASS' if y[3*i+1] else 'FAIL','refusal_code':r['refusal_code']} for i,r in enumerate(cs)],'hard_ids':[r['id'] for i,r in enumerate(cs) if y[3*i+2]]}

def pack_obligation(c):
 rows=[]
 for cat,rs in [('CM1',c['cm1']['requirements']),('CAPABILITY',c['capabilities']),('EFFECT',c['effects']),('ACCEPTANCE',c['acceptance'])]:
  for r in rs:
   app={'NOT_APPLICABLE':0,'CONDITIONAL':1,'REQUIRED':2}[r['applicability']] if cat=='CM1' else 2 if cat=='EFFECT' or r['required'] else 1
   evidence=int(r['evidence_required'] if cat=='CM1' else app==2)
   id=ident(r['id']);kind=ident(r['kind']) if cat=='CM1' else b'';ver=ident(r['verifier'] if cat=='CM1' else r['evidence_schema']) if cat in ('CM1','ACCEPTANCE') else b''
   payload=bytes.fromhex(r['subject_root']) if cat=='CM1' else canonical(r);need((cat!='CM1' or len(payload)==32) and 1<=len(payload)<=4096,'PAYLOAD');rows.append((CATS.index(cat),app,evidence,id,kind,ver,payload))
 need(len(rows)<=128,'ROW_COUNT');header=bytearray(MAGIC['obligation']+words(len(rows)));body=bytearray();base=16+88*len(rows)
 for cat,app,evidence,*parts in rows:
  cols=[]
  for part in parts:cols.extend((base+len(body),len(part)));body.extend(part)
  header.extend(words(cat,app,evidence,*cols))
 return bytes(header+body)

def obligation_reference(raw):
 try:
  need(len(raw)>=16 and raw[:8]==MAGIC['obligation'],'HEADER');n=struct.unpack_from('<Q',raw,8)[0];p=16+88*n;need(n<=128 and p<=len(raw),'COUNT');seen=set();out=[]
  for i in range(n):
   cat,app,e,*cols=struct.unpack_from('<11Q',raw,16+i*88);need(cat<4 and app<3 and e<2,'ROW');parts=[]
   for j in range(4):
    at,size=cols[j*2:j*2+2];need(at==p and size<=(4096 if j==3 else 128) and p+size<=len(raw),'SPAN');parts.append(raw[p:p+size]);p+=size
   id,kind,ver,payload=parts;ident(id.decode('ascii'));tag=CATS[cat];key=tag+':'+id.decode('ascii');need(key not in seen,'DUPLICATE');seen.add(key)
   if tag=='CM1':ident(kind.decode('ascii'));ident(ver.decode('ascii'));need(len(payload)==32,'ROOT');root=payload.hex()
   else:
    need(not kind and bool(payload) and app>0 and e==(app==2) and (tag!='EFFECT' or app==2),'ROW_CLASS');need((tag=='ACCEPTANCE' and bool(ident(ver.decode('ascii')))) or (tag!='ACCEPTANCE' and not ver),'VERIFIER');root=sha(payload);kind=tag.encode('ascii');ver={'CAPABILITY':b'AMCAS_CAPABILITY_BINDING_V1','EFFECT':b'UGK_THREE_GATE_RECEIPT_V1'}.get(tag,ver)
   if app:out.append(dict(id=key,kind=kind.decode('ascii'),subject_root=root,verifier=ver.decode('ascii'),evidence_required=bool(e),source=tag,required=app==2))
  need(p==len(raw),'TRAILING');return computed(canonical(sorted(out,key=lambda r:r['id'])))
 except (ValueError,TypeError,IndexError,UnicodeError,struct.error):return refuse()

def reference(lane,raw):
 if len(raw)>CAP:return {'status':'INPUT_REFUSED','reason':'INPUT_LIMIT'}
 return (constraint_reference if lane=='constraint' else obligation_reference)(raw)

def controls():
 for lane in MAGIC:
  for name,raw in [('empty',b''),('short',MAGIC[lane]),('wrong_magic',b'MCCTNO03'+words(0,0)),('count_limit',MAGIC[lane]+words(129,129)),('extra',MAGIC[lane]+words(0)+b'x')]:yield {'id':lane+'/control/'+name,'lane':lane,'raw_hex':raw.hex(),'expected':refuse(),'interpret':True}

# Assembly of the donor envelope from unchanged validated source fields and
# native-computed membership/rows. No donor result is used as a template.
def project_tessera(c, hard_ids):
    need(hard_ids==[r['id'] for r in c['constraints'] if r['severity']=='HARD'],'HARD_MEMBERSHIP')
    b={'schema':'mosaic.ucl-tessera.realization-projection.v0.1','contract_root':c['root'],'ucl_hard_obligations':[{'obligation_id':r['id'],'constraint':r,'subject_root':sha(canonical(c['subject']))} for r in c['constraints'] if r['id'] in hard_ids],'tessera_preferences':c.get('objectives',[]),'correspondence':'VERSIONED_PUBLIC_ADAPTER; RETAINED_LANGUAGE_SEMANTICS_UNCHANGED','non_claims':['NOT_A_COMPILATION','NOT_A_PRESERVATION_PROOF','NOT_TARGET_EXECUTION'],**{k:v for k,v in BOUND.items() if k!='live_effect_grants'}}
    return {**b,'root':sha(canonical(b))}

def assemble_ir(c, obligations, projection):
    need(c['schema'] in ('mosaic.amcas.integration-contract.v0.1','mosaic.amcas.integration-contract.v0.2'),'AMCAS_PROFILE')
    newer=c['schema'].endswith('v0.2');need(projection['contract_root']==c['realization_contract']['root'],'PROJECTION_BINDING')
    b={'schema':'mosaic.amcas.integration-ir.v0.2' if newer else 'mosaic.amcas.integration-ir.v0.1','contract_root':c['contract_root'],'integration_id':c['integration_id'],'application':c['application'],'subject':c['subject'],'identity_policy':c['identities'],'cm1':{'membership_policy':c['cm1']['membership_policy'],'obligation_ids':[r['id'] for r in obligations if r['source']=='CM1']},'cm2':c['cm2'],'obligations':obligations,'realization_contract_root':c['realization_contract']['root'],'realization_projection':projection,'native_proof_route':{'capability':'VERIFY_NATIVE_PROOF','proof_schema':'mosaic.ucm.native-proof.v0.1','policy':'EXACT_OBLIGATION_SUBJECT_AND_FORMULA_ROOT'},'required_report_sections':c['reporting']['required_sections'],'portability':c['portability'],**{k:v for k,v in BOUND.items() if k!='live_effect_grants'}}
    if newer:b['integration_boundary']=c['integration_boundary']
    return {**b,'ir_root':sha(canonical(b))}
