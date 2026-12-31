"""Local source-complete binary object and linked-image witness contract.
No canonical MCIR claim. Binary frames are trusted-builder artifacts, not admission tokens.
"""
import struct
from pathlib import Path
from mcct_boot4 import parser as scan, declarations as decl
from mcct_boot4r2 import semantic as sem
from mcct_general2 import frontend as f, source_oracle as oracle
ROOT=scan.ROOT;DIR=ROOT/'fixtures/maturity4r3';BOUND=sem.BOUND
OBJ=b'MCCTOBJ1';REQ=b'MCCTREQ1';LNK=b'MCCTLNK1'
H=struct.Struct('<8s32s6Q');ROW=struct.Struct('<32s32s22Q');EXPR=struct.Struct('<4I');LINKROW=struct.Struct('<4Q');Q=struct.Struct('<Q');LH=struct.Struct('<8s4Q')
assert H.size==88 and ROW.size==240 and LH.size==40
OP={n:i for i,n in enumerate('u64 let while fold record field if require eq add sub mul band bor bxor shl lshr lt and or not alloc length load store input_len input_byte call true false var'.split(),1)}
LIMIT=524288
CONFIGS={
 'object':{'entry':['obj','main'],'resource_envelope':f.JOURNAL_ENVELOPE,'limits':{'fuel':1000000000,'heap_cells':3000000,'allocations':64,'call_depth':128,'loop_limit':524288,'input_max':65536}},
 'link':{'entry':['linker','main'],'resource_envelope':f.JOURNAL_ENVELOPE,'limits':{'fuel':1000000000,'heap_cells':1000000,'allocations':8192,'call_depth':128,'loop_limit':524288,'input_max':LIMIT}}}
REFUSED={'status':'REFUSED','reason':'REQUIRE'}
def computed(b):return {'status':'COMPUTED','output_hex':b.hex()}
def raw(v):return bytes.fromhex(v['output_hex'])
def name(n):return f.name(n).encode('ascii').ljust(32,b'\0')
def make(lane):
 src=sem.sources()+[(DIR/'obj.hlir').read_bytes()] if lane=='object' else [(DIR/'linker.hlir').read_bytes()]
 cfg=CONFIGS[lane];return f.link([f.compile_module(x) for x in src],cfg),oracle.check_sources(src,cfg)

def object_reference(source):
 """Use inherited hosted checked object and independent regex/tree projections;
 the native byte-layout builder is not used to derive expectations."""
 st=scan.reference(source);dt=decl.reference(source);yt=sem.reference(source)
 if any(v['status']!='COMPUTED' for v in (st,dt,yt)):return REFUSED.copy()
 obj=f.compile_module(source);t,d,y=map(raw,(st,dt,yt));tree=sem.tree(source,t)
 _,m,eff,imports,exports,*funcs=tree.children
 e=f.EFFECT_RANK[obj['effects']];rows=[]
 for n in imports.children[1:]:
  _,mn,fn,*_=n.children;v=next(i for i in obj['imports'] if (i['module'],i['function'])==(mn.atom,fn.atom));types=v['params']
  if len(types)>16:return REFUSED.copy() # wire profile limit; not a source judgment
  rows.append(ROW.pack(name(mn.atom),name(fn.atom),2,0,f.EFFECT_RANK[v['effects']],sem.code(v['returns']),len(types),fn.index,*([sem.code(z) for z in types]+[0]*(16-len(types)))))
 for n in funcs:
  fn=n.children[1];v=obj['functions'][fn.atom];types=[t for _,t in v['params']]
  rows.append(ROW.pack(name(m.atom),name(fn.atom),1,int(fn.atom in obj['exports']),e,sem.code(v['returns']),len(types),fn.index,*([sem.code(z) for z in types]+[0]*(16-len(types)))))
 nodes={}
 def visit(n):
  nodes[n.index]=n
  for c in n.children or ():visit(c)
 visit(tree);expr=[]
 for i,(ty,target) in enumerate(sem.ROW.iter_unpack(y[8:]),1):
  if not ty:continue
  node=nodes[i];op=node.children[0].atom if node.children is not None else node.atom if node.atom in ('true','false') else 'var'
  expr.append(EXPR.pack(i,OP[op],ty,target))
 return computed(H.pack(OBJ,name(m.atom),e,len(rows),len(source),len(t),len(d),len(y))+b''.join(rows)+source+t+d+y+b''.join(expr))

def unpack_object(b,verify=True):
 """Passive trust-boundary receiver: regenerate exact object from embedded source."""
 if len(b)<H.size:raise ValueError('OBJECT_HEADER')
 magic,m,ef,n,sl,tl,dl,yl=H.unpack_from(b);off=H.size+n*ROW.size
 if magic!=OBJ or not 1<=n<=256 or not 1<=sl<=65536 or off+sl+tl+dl+yl>len(b):raise ValueError('OBJECT_SHAPE')
 source=b[off:off+sl]
 if verify and object_reference(source)!=computed(b):raise ValueError('OBJECT_CORRESPONDENCE')
 return source,m,tuple(ROW.unpack_from(b,H.size+i*ROW.size) for i in range(n))

def frame(objects,entry):return REQ+name(entry[0])+name(entry[1])+Q.pack(len(objects))+b''.join(Q.pack(len(b))+b for b in objects)

def link_reference(request):
 """Exact source regeneration + inherited linker; independent source checker
 separately judges the same complete linked program. No native decisions used."""
 if len(request)>LIMIT:return {'status':'INPUT_REFUSED','reason':'INPUT_LIMIT'}
 try:
  if len(request)<80 or request[:8]!=REQ:raise ValueError('REQUEST_HEADER')
  entry=tuple(x.rstrip(b'\0').decode('ascii') for x in (request[8:40],request[40:72]));
  if name(entry[0])+name(entry[1])!=request[8:72]:raise ValueError('ENTRY_NAME')
  n=Q.unpack_from(request,72)[0];p=80
  if not 1<=n<=32:raise ValueError('MODULE_COUNT')
  objects=[]
  for _ in range(n):
   z=Q.unpack_from(request,p)[0];p+=8;b=request[p:p+z]
   if len(b)!=z:raise ValueError('FRAME_LENGTH')
   source,m,rows=unpack_object(b);objects.append((m,source,rows,b));p+=z
  if p!=len(request):raise ValueError('TRAILING')
  cfg={'entry':list(entry),'limits':{'fuel':1,'heap_cells':0,'allocations':0,'call_depth':1,'loop_limit':0,'input_max':0}}
  def judge(fn):
   try:fn();return True
   except (f.SourceError,oracle.Rejected):return False
  hosted=judge(lambda:f.link([f.compile_module(x[1]) for x in objects],cfg))
  independent=judge(lambda:oracle.check_sources([x[1] for x in objects],cfg))
  if hosted!=independent:raise AssertionError('LINK_STATIC_WITNESS_DISAGREEMENT')
  if not hosted:return REFUSED.copy()
  objects.sort();lookup={m:i for i,(m,*_) in enumerate(objects,1)}
  defs={(m,row[1]):(i,row[7]) for i,(m,_,rows,_) in enumerate(objects,1) for row in rows if row[2]==1}
  links=[LINKROW.pack(i,row[7],*defs[row[:2]]) for i,(_,_,rows,_) in enumerate(objects,1) for row in rows if row[2]==2]
  canonical=frame([x[3] for x in objects],entry);ei,et=defs[name(entry[0]),name(entry[1])]
  return computed(LH.pack(LNK,ei,et,len(links),len(canonical))+canonical+b''.join(links))
 except (ValueError,struct.error,UnicodeError,KeyError,oracle.Rejected):return REFUSED.copy()

def simple(m,expression='(u64 9)',*,effects='none',imports='',exports='main',more='',ret='u64',params=''):
 return sem.sample(expression,ret=ret,params=params,eff=effects,imports=imports,exports=exports,more=more,name=m)
def object_cases():
 # Exact fixed roster; prior source-limit and resource cases remain in R002.
 base=sem.roster();return base+[{'id':p.name,'raw':p.read_bytes(),'file':p.relative_to(ROOT).as_posix(),'interpret':False} for p in sorted(DIR.glob('*.hlir'))]

def link_cases():
 a=simple('a','(call b main)',imports='(import b main (params) (returns u64) (effects none))');b=simple('b');c=simple('c','(call a main)',imports='(import a main (params) (returns u64) (effects none))')
 b2=simple('b',effects='input');b3=simple('b','x',params='(x u64)');b4=simple('b','true',ret='bool');b5=simple('b',exports='');rec=simple('r','(record rec_ru (alloc (u64 0)) (u64 0))',effects='input_output',ret='rec_ru');badentry=simple('r','true',ret='bool')
 def case(id,ss,entry=('a','main'),interpret=True):return {'id':id,'sources':ss,'entry':entry,'interpret':interpret}
 out=[case('one',[b],('b','main')),case('two',[a,b]),case('permuted',[b,a]),case('transitive',[c,b,a],('c','main')),case('missing_donor',[a]),case('duplicate_module',[a,b,b]),case('effect_mismatch',[a,b2]),case('parameter_mismatch',[a,b3]),case('return_mismatch',[a,b4]),case('private_export',[a,b5]),case('missing_entry',[b]),case('private_entry',[b5],('b','main')),case('entry_has_params',[b3],('b','main')),case('entry_bool',[badentry],('r','main')),case('record_entry',[rec],('r','main'))]
 # real source groups assembled exactly from prior application manifests
 from mcct_general4 import journal as j4
 from mcct_general5 import journal as j5
 ob=sem.sources()+[(DIR/'obj.hlir').read_bytes()];li=(DIR/'linker.hlir').read_bytes()
 out += [case('r004_whole_journal',j4.sources(),('journalapp','main'),False),case('r005_reusable_journal',j5.sources(),('journalapp','observe'),False),case('r002_semantic_compiler',sem.sources(),('sem','main'),False),case('r003_object_compiler',ob,('obj','main'),False),case('r003_linker',[li],('linker','main'),False),case('aggregate_input_boundary',ob+[li],('obj','main'),False)]
 return out

def frame_cases():
 b=raw(object_reference(simple('b')));request=frame([b],('b','main'))
 return [('empty_frame',b''),('wrong_magic',b'NOTAREQ1'+request[8:]),('truncated_frame',request[:-1]),('trailing_frame',request+b'0')]

