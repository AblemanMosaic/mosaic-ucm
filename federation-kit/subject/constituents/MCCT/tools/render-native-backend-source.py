from pathlib import Path
import argparse,sys,re,struct
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from mcct_general3.direct import runtime_fragment,STOPS
from mosaic_mcct.hlir2.portable.application import executable
p=argparse.ArgumentParser(description='Render R004 HLIR authoring source and runtime templates; optional provenance tool, not a native build dependency.')
p.add_argument('--out',type=Path,required=True)
D=p.parse_args().out.resolve()
if D==ROOT or ROOT in D.parents:raise ValueError('NEW_OUTPUT_OUTSIDE_SOURCE_REQUIRED')
D.mkdir(parents=True,exist_ok=False)
mods={}; sig={}; current=None
U='u64'; B='bool'; R='ref'; S='rec_rrrrrr'
def module(n,ef='none',exports=None):
 global current
 current=n;mods[n]={'eff':ef,'exports':exports,'fns':[]}
def fn(n,args,ret,body):
 args=[tuple(x.split(':')) if ':' in x else (x,U) for x in args.split()];sig[current,n]=(args,ret);mods[current]['fns'].append((n,args,ret,body))
def u(n):return f'(u64 {n%(1<<64)})'
def x(op,*a):return '('+' '.join([op,*map(str,a)])+')'
def c(mod,n,*a):return x('call',mod,n,*a)
def l(n,v,b):return x('let',n,v,b)
serial=0
def seq(items,b):
 global serial
 for v in reversed(items):
  serial+=1;b=l('zz'+str(serial),v,b)
 return b
def if_(q,a,b):return x('if',q,a,b)
def fold(i,a,n,v,b):return x('fold',i,a,n,v,b)
def wh(i,v,q,b):return x('while',i,v,q,b)
def req(q,b):return x('require',q,b)
def add(a,b):return x('add',a,b)
def sub(a,b):return x('sub',a,b)
def mul(a,b):return x('mul',a,b)
def lt(a,b):return x('lt',a,b)
def eq(a,b):return x('eq',a,b)
def ne(a,b):return x('not',eq(a,b))
def and_(*a):
 if len(a)==1:return a[0]
 return x('and',a[0],and_(*a[1:]))
def or_(*a):
 if len(a)==1:return a[0]
 return x('or',a[0],or_(*a[1:]))
def le(a,b):return x('not',lt(b,a))
def get(a,b):return x('load',a,b)
def put(a,b,v):return x('store',a,b,v)
def fld(i,s='s'):return x('field',i,s)
def st(i,s='s'):return get(fld(1,s),u(i))
def ss(i,v,s='s'):return put(fld(1,s),u(i),v)
def modslot(m,i):return add(mul(m,u(8)),u(i))
def md(m,i):return get(fld(2),modslot(m,i))
def ms(m,i,v):return put(fld(2),modslot(m,i),v)
def key(m,i):return add(mul(m,u(16001)),i)
def read(p,n):return c('wire','word',p,u(n))
def word(p):return read(p,8)
def nxt(m,i):return c('wire','next','s',m,i)
def mate(m,i):return c('wire','mate','s',m,i)
def kind(m,i):return c('wire','kind','s',m,i)
def tok(m,i):return c('wire','tok','s',m,i)
def op(m,i):return get(fld(3),key(m,i))
def target(m,i):return read(add(add(md(m,2),mul(i,u(8))),u(4)),4)
def declkey(m,i):return key(m,target(m,i))
def byt(p):return x('input_byte',p)
def lenin():return x('input_len')
# Wire: header 56 byte, link at offset 56; module ordinals 1-based.
module('wire','input',[])
fn('word','p n',U,fold('j','a','n',u(0),x('bor','a',x('shl',byt(add('p','j')),mul('j',u(8))))))
fn('tok','s:'+S+' m i',U,add(add(md('m',1),u(8)),mul(sub('i',u(1)),u(16))))
fn('kind','s:'+S+' m i',U,byt(add(tok('m','i'),u(14))))
fn('mate','s:'+S+' m i',U,read(add(tok('m','i'),u(12)),2))
fn('next','s:'+S+' m i',U,if_(eq(kind('m','i'),u(1)),add(mate('m','i'),u(1)),add('i',u(1))))
# integer literals match frontend grammar: decimal only? confirm later.
fn('digit','b',U,req(and_(le(u(48),'b'),le('b',u(57))),sub('b',u(48))))
fn('literal','s:'+S+' m i',U,l('t',tok('m','i'),l('p',add(md('m',0),read('t',4)),l('n',read(add('t',u(4)),4),fold('j','a','n',u(0),add(mul('a',u(10)),c('wire','digit',byt(add('p','j')))))))))
# module table fields: src, token tape, sem, object pos, row count, dense start, end, nt
fn('module_info','s:'+S+' m p z',U,l('nr',word(add('p',u(48))),l('src',add(add('p',u(88)),mul('nr',u(240))),l('tt',add('src',word(add('p',u(56)))),l('yt',add(add('tt',word(add('p',u(64)))),word(add('p',u(72)))),l('xt',add('yt',word(add('p',u(80)))),l('end',add('p','z'),req(and_(le(u(88),'z'),le('xt','end'),le('end',lenin()),le('nr',u(256)),le(word('tt'),u(16000)),eq(x('band',sub('end','xt'),u(15)),u(0))),seq([ms('m',0,'src'),ms('m',1,'tt'),ms('m',2,'yt'),ms('m',3,'p'),ms('m',4,'nr'),ms('m',5,'xt'),ms('m',6,'end'),ms('m',7,word('tt'))],fold('j','a',x('lshr',sub('end','xt'),u(4)),u(0),l('r',add('xt',mul('j',u(16))),l('i',read('r',4),req(and_(lt(u(0),'i'),le('i',md('m',7))),put(fld(3),key('m','i'),read(add('r',u(4)),4)))))))))))))))
fn('parse_module','s:'+S+' m p',U,l('z',word('p'),l('a',add('p',u(8)),seq([c('wire','module_info','s','m','a','z')],add('a','z')))))
fn('row','s:'+S+' m j',U,add(add(md('m',3),u(88)),mul('j',u(240))))
fn('parse','s:'+S,U,req(and_(le(u(176),lenin()),eq(word(u(0)),u(int.from_bytes(b'MCCTGEN1','little'))),eq(word(u(56)),u(int.from_bytes(b'MCCTLNK1','little'))),eq(word(u(96)),u(int.from_bytes(b'MCCTREQ1','little')))),l('n',word(u(168)),l('nr',word(u(80)),l('ln',word(u(88)),req(and_(lt(u(0),'n'),le('n',u(32)),le('nr',u(4096)),eq(add(add(u(96),'ln'),mul('nr',u(32))),lenin())),l('end',fold('j','a','n',u(176),c('wire','parse_module','s',add('j',u(1)),'a')),req(eq('end',add(u(96),'ln')),seq([ss(3,'n'),ss(4,word(u(64))),ss(5,word(u(72)))],fold('j','a','nr',u(0),l('p',add('end',mul('j',u(32))),l('im',word('p'),l('it',word(add('p',u(8))),l('tm',word(add('p',u(16))),l('tt',word(add('p',u(24))),req(and_(lt(u(0),'im'),le('im','n'),lt(u(0),'tm'),le('tm','n'),lt(u(0),'it'),le('it',md('im',7)),lt(u(0),'tt'),le('tt',md('tm',7))),put(fld(3),key('im','it'),key('tm','tt'))))))))))))))))))
# emit machinery uses mutable pos and fixed relocation table; all output in zero-initialized arena.
module('emit','none',[])
fn('put','s:'+S+' p n v',U,fold('j','a','n',u(0),put(fld(0),add('p','j'),x('band',x('lshr','v',mul('j',u(8))),u(255)))))
fn('bytes','s:'+S+' n v',U,l('p',st(0),l('end',add('p','n'),req(le('end',x('length',fld(0))),seq([c('emit','put','s','p','n','v'),ss(0,'end')],'p')))))
fn('patch','s:'+S+' p dest',U,c('emit','put','s','p',u(4),sub(sub('dest','p'),u(4))))
def emit(b):return c('emit','bytes','s',u(len(b)),u(int.from_bytes(b,'little')))
def eb(h):return emit(bytes.fromhex(h))
def en(n,v):return c('emit','bytes','s',u(n),v)
def patch(p,d):return c('emit','patch','s',p,d)
def branch(cc):return c('emit','branch','s',u(cc))
def known(cc,d):return c('emit','known','s',u(cc),d)
def stop(cc,code):return known(cc,st(32+code))
def rt(code):return known(1,st(32+code)) # runtime helpers 16 alloc,17 length,18 load,19 store
fn('branch','s:'+S+' cc',U,seq([if_(eq('cc',u(0)),eb('e9'),if_(eq('cc',u(1)),eb('e8'),en(2,x('bor',u(15),x('shl','cc',u(8))))))],en(4,u(0))))
fn('known','s:'+S+' cc dest',U,l('p',c('emit','branch','s','cc'),c('emit','patch','s','p','dest')))
fn('reloc','s:'+S+' k',U,l('p',branch(1),l('n',st(1),req(lt('n',u(65536)),seq([put(fld(5),mul('n',u(2)),'p'),put(fld(5),add(mul('n',u(2)),u(1)),'k')],ss(1,add('n',u(1))))))))
fn('resolve','s:'+S,U,fold('j','a',st(1),u(0),l('p',get(fld(5),mul('j',u(2))),l('k',get(fld(5),add(mul('j',u(2)),u(1))),l('dest',get(fld(4),'k'),req(lt(u(0),'dest'),patch('p','dest')))))))
fn('slot','i base',U,sub(u(0),mul(add(sub('i','base'),u(1)),u(8))))
def slot(i,base='base'):return c('emit','slot',i,base)
fn('save','s:'+S+' i base',U,seq([eb('488985')],en(4,slot('i'))))
fn('load','s:'+S+' i base r',U,seq([en(3,x('bor',u(0x858b48),x('shl','r',u(19))))],en(4,slot('i'))))
fn('const','s:'+S+' r v',U,seq([en(2,x('bor',u(0xb848),x('shl','r',u(8))))],en(8,'v')))
fn('tick','s:'+S,U,seq([eb('4d85f6'),stop(0x84,2)],eb('4981ee01000000')))
def save(i):return c('emit','save','s',i,'base')
def load(i,r=0):return c('emit','load','s',i,'base',u(r))
def const(v,r=0):return c('emit','const','s',u(r),v)
# runtime: static template generated from unchanged R003 direct runtime, internal relocs resolved now; dynamic fields patched in HLIR.
module('rtlib','none',[])
markers={'used':0x11110001,'count':0x11110002,'offsets':0x11110003,'lengths':0x11110004,'heap':0x11110005,'input':0x11110006,'output':0x11110007,'stack_start':0x11110008}
lim={'fuel':0x12345670,'heap_cells':0x12345671,'allocations':0x12345672,'call_depth':128,'loop_limit':0x12345673,'input_max':0x12345674}
stack=0x10000000; vals={**{k:v for k,v in markers.items() if k!='stack_start'},**{k:v for k,v in lim.items() if k in ('fuel','heap_cells','allocations','input_max')},'total':markers['stack_start']+stack,'input_plus':lim['input_max']+1}
# used/count offsets are fixed 0/8; other dynamic fields in state table.
cell={'used':16,'count':17,'offsets':18,'lengths':19,'heap':20,'input':21,'output':22,'total':23,'fuel':8,'heap_cells':9,'allocations':10,'input_max':13,'input_plus':24}
metadata={}
# Generate resolved runtime templates with a single unresolved entry relocation.
for mode in ('scalar','record'):
 image={'config':{'limits':lim,'entry':['entry','main']},'objects':[{'module':'entry','functions':{'main':{'returns':'u64' if mode=='scalar' else 'rec_ru'}}}]}
 frag=runtime_fragment(image,markers,stack); b=bytearray.fromhex(frag['code_hex']); entry=None
 for r in frag['relocations']:
  p=r['offset'];t=r['target']
  if t=='fn:entry:main':entry=p
  else:struct.pack_into('<i',b,p,frag['symbols'][t]-p-4)
 assert entry is not None
 records={}
 for k,v in vals.items():
  needle=struct.pack('<I',v);pos=[i for i in range(len(b)-3) if b[i:i+4]==needle];records[k]=pos
  assert pos,(mode,k)
 metadata[mode]={'template_hex':b.hex(),'entry_reloc':entry,'patches':records,'symbols':frag['symbols']}
# Share exact common code spans between the two runtime modes; ordinary native
# compilation does not need a host to regenerate these embedded seed bytes.
import difflib
scalar,record=(bytes.fromhex(metadata[k]['template_hex']) for k in ('scalar','record'))
common=[(i,j,n) for i,j,n in difflib.SequenceMatcher(None,scalar,record,autojunk=False).get_matching_blocks() if n>=32]
def data_groups(prefix,b):
 pieces=[emit(b[i:i+8]) for i in range(0,len(b),8)];groups=[]
 for j in range(0,len(pieces),10):
  n=f'{prefix}_{j//10}';fn(n,'s:'+S,U,seq(pieces[j:j+10],u(0)));groups.append(c('rtlib',n,'s'))
 return groups
shared=[data_groups(f'common_{k}',scalar[i:i+n]) for k,(i,j,n) in enumerate(common)]
for mode,b,side in [('scalar',scalar,0),('record',record,1)]:
 groups=[];pos=0;d=metadata[mode]
 for k,match in enumerate(common):
  start=match[side];size=match[2]
  groups+=data_groups(f'{mode}_gap_{k}',b[pos:start]);groups+=shared[k];pos=start+size
 groups+=data_groups(f'{mode}_tail',b[pos:])
 patches=[c('emit','put','s',u(4096+p),u(4),st(cell[k])) for k,ps in d['patches'].items() for p in ps]
 symbols=[ss(32+i,u(4096+d['symbols']['stop:'+str(i)])) for i in STOPS]
 symbols += [ss(32+i,u(4096+d['symbols']['rt:'+n])) for i,n in ((16,'alloc'),(17,'length'),(18,'load'),(19,'store'))]
 parts=[]
 for j in range(0,len(patches+symbols),10):
  n=f'{mode}_patch_{j//10}';fn(n,'s:'+S,U,seq((patches+symbols)[j:j+10],u(0)));parts.append(c('rtlib',n,'s'))
 fn('rt_'+mode,'s:'+S,U,seq(groups+parts,ss(6,u(4096+d['entry_reloc']))))
# Layout dynamic: runtime stack reservation fixed conservative based on max tokens per function and configured depth.
fn('align','v a',U,x('band',add('v',sub('a',u(1))),sub(u(0),'a')))
fn('layout','s:'+S,U,seq([ss(16,u(0)),ss(17,u(8)),ss(18,u(16)),ss(19,add(u(16),mul(add(st(10),u(1)),u(8))))],seq([ss(20,add(st(19),mul(add(st(10),u(1)),u(8))))],seq([ss(21,add(st(20),mul(st(9),u(8)))),ss(24,add(st(13),u(1)))],seq([ss(22,c('rtlib','align',add(st(21),st(24)),u(8)))],ss(23,add(c('rtlib','align',add(st(22),if_(lt(st(9),u(8)),u(8),st(9))),u(4096)),c('rtlib','align',add(mul(st(11),u(128160)),u(4096)),u(4096)))))))))
# ELF header: exact inherited format, native writes size-dependent fields.
header=executable(b'')[:176]
fn('header','s:'+S,U,seq([c('emit','put','s',u(i),u(len(header[i:i+8])),u(int.from_bytes(header[i:i+8],'little'))) for i in range(0,len(header),8)],seq([c('emit','put','s',u(96),u(8),st(0)),c('emit','put','s',u(104),u(8),st(0))],u(0))))
# Lowerer functions, one result in RAX, token slots for spills and lexical bindings.
module('lower','input',[])
def ev(i):return c('lower','expr','s','m',i,'base')
args='s:'+S+' m i base'
def dispatch(v,items,default):
 for k,b in reversed(items):default=if_(eq(v,u(k)),b,default)
 return default
fn('let_step',args,U,l('binder',add('i',u(2)),l('v',add('i',u(3)),seq([c('emit','tick','s'),ev('v'),save('binder')],nxt('m','v')))))
fn('if_expr',args,U,l('a',add('i',u(2)),l('b',nxt('m','a'),l('d',nxt('m','b'),seq([ev('a'),eb('4885c0')],l('p',branch(0x84),seq([ev('b')],l('q',branch(0),seq([patch('p',st(0)),ev('d')],patch('q',st(0)))))))))))
fn('require_expr',args,U,l('a',add('i',u(2)),seq([ev('a'),eb('4885c0'),stop(0x84,7)],ev(nxt('m','a')))))
fn('short_expr',args+' op',U,l('a',add('i',u(2)),seq([ev('a'),eb('4885c0')],l('p',c('emit','branch','s',if_(eq('op',u(19)),u(0x84),u(0x85))),seq([ev(nxt('m','a'))],patch('p',st(0)))))))
# fold idx/acc slots; count expr slot stores loop limit. while own expr slot counter.
fn('fold_expr',args,U,l('idx',add('i',u(2)),l('acc',add('i',u(3)),l('cnt',add('i',u(4)),l('init',nxt('m','cnt'),l('body',nxt('m','init'),seq([ev('cnt'),eb('4881f8'),en(4,st(12)),stop(0x87,4),save('cnt'),ev('init'),save('acc'),eb('31c0'),save('idx')],l('start',st(0),seq([load('idx'),load('cnt',1),eb('4839c8')],l('done',branch(0x83),seq([ev('body'),save('acc'),load('idx'),eb('4881c001000000'),save('idx'),known(0,'start'),patch('done',st(0))],load('acc'))))))))))))
fn('while_expr',args,U,l('acc',add('i',u(2)),l('init',add('i',u(3)),l('cond',nxt('m','init'),l('body',nxt('m','cond'),seq([ev('init'),save('acc'),eb('31c0'),save('i')],l('start',st(0),seq([ev('cond'),eb('4885c0')],l('done',branch(0x84),seq([load('i'),eb('4881f8'),en(4,st(12)),stop(0x83,4),ev('body'),save('acc'),load('i'),eb('4881c001000000'),save('i'),known(0,'start'),patch('done',st(0))],load('acc')))))))))))
fn('evalargs',args+' a',U,l('end',mate('m','i'),wh('j','a',lt('j','end'),seq([ev('j'),save('j')],nxt('m','j')))))
fn('argc','s:'+S+' m i a',U,l('end',mate('m','i'),l('v',wh('j','a',lt(x('band','j',u(65535)),'end'),x('bor',nxt('m',x('band','j',u(65535))),add(x('band','j',u(0xffff0000)),u(65536)))),x('lshr','v',u(16)))))
fn('call_expr',args,U,l('a',add('i',u(4)),l('end',mate('m','i'),l('k',declkey('m','i'),l('resolved',get(fld(3),'k'),seq([c('lower','evalargs','s','m','i','base','a'),wh('j','a',lt('j','end'),seq([load('j'),eb('50')],nxt('m','j'))),c('emit','reloc','s',if_(eq('resolved',u(0)),'k','resolved'))],l('n',c('lower','argc','s','m','i','a'),if_(eq('n',u(0)),u(0),seq([eb('4881c4')],en(4,mul('n',u(8))))))))))))
fn('record_expr',args,U,l('a',add('i',u(3)),l('end',mate('m','i'),l('n',c('lower','argc','s','m','i','a'),seq([c('lower','evalargs','s','m','i','base','a'),const('n'),rt(16),save('i')],seq([wh('j','a',lt(x('band','j',u(65535)),'end'),l('k',x('band','j',u(65535)),seq([load('i'),const(x('lshr','j',u(16)),1),load('k',2),rt(19)],x('bor',nxt('m','k'),add(x('band','j',u(0xffff0000)),u(65536))))))],load('i')))))))
fn('field_expr',args,U,seq([ev(add('i',u(3))),const(c('wire','literal','s','m',add('i',u(2))),1)],rt(18)))
# For ordinary unary/binary/ternary operators, evaluate all args in order, spill, then restore registers.
fn('oper','s:'+S+' op',U,dispatch('op',[(9,seq([eb('4839c8')],eb('0f94c00fb6c0'))),(10,eb('4801c8')),(11,eb('4829c8')),(12,eb('480fafc1')),(13,eb('4821c8')),(14,eb('4809c8')),(15,eb('4831c8')),(16,seq([eb('4881f940000000'),stop(0x83,8)],eb('48d3e0'))),(17,seq([eb('4881f940000000'),stop(0x83,8)],eb('48d3e8'))),(18,seq([eb('4839c8')],eb('0f92c00fb6c0'))),(21,seq([eb('4885c0')],eb('0f94c00fb6c0'))),(22,rt(16)),(23,rt(17)),(24,rt(18)),(25,rt(19)),(26,eb('4c89e8')),(27,seq([eb('4c39e8'),stop(0x83,10),eb('4c01e0'),eb('0fb680')],en(4,st(21))))],req('false',u(0))))
fn('ordinary',args+' op',U,l('end',mate('m','i'),l('a',add('i',u(2)),l('b',if_(lt('a','end'),nxt('m','a'),'end'),l('d',if_(lt('b','end'),nxt('m','b'),'end'),seq([c('lower','evalargs','s','m','i','base','a'),if_(lt('a','end'),load('a'),u(0)),if_(lt('b','end'),load('b',1),u(0)),if_(lt('d','end'),load('d',2),u(0))],c('lower','oper','s','op')))))))
fn('group0',args+' op',U,dispatch('op',[(1,const(c('wire','literal','s','m',add('i',u(2))))),(3,c('lower','while_expr','s','m','i','base')),(4,c('lower','fold_expr','s','m','i','base')),(5,c('lower','record_expr','s','m','i','base')),(6,c('lower','field_expr','s','m','i','base')),(7,c('lower','if_expr','s','m','i','base')),(8,c('lower','require_expr','s','m','i','base'))],req('false',u(0))))
fn('group1',args+' op',U,dispatch('op',[(19,c('lower','short_expr','s','m','i','base','op')),(20,c('lower','short_expr','s','m','i','base','op')),(28,c('lower','call_expr','s','m','i','base')),(29,const(u(1))),(30,const(u(0))),(31,load(target('m','i')))],c('lower','ordinary','s','m','i','base','op')))
fn('terminal',args,U,req(and_(lt(u(0),'i'),le('i',md('m',7))),l('op',op('m','i'),seq([c('emit','tick','s')],if_(lt('op',u(9)),c('lower','group0','s','m','i','base','op'),c('lower','group1','s','m','i','base','op'))))))
fn('expr',args,U,l('node',wh('j','i',eq(op('m','j'),u(2)),c('lower','let_step','s','m','j','base')),c('lower','terminal','s','m','node','base')))
# Compiler orchestrator: functions in source interface order; resolve call relocs after all functions emitted.
module('compiler','input_output',['main'])
fn('parameters','s:'+S+' m ps base n',U,l('end',mate('m','ps'),l('a',add('ps',u(2)),wh('j','a',lt(x('band','j',u(65535)),'end'),l('k',x('band','j',u(65535)),l('ix',x('lshr','j',u(16)),seq([eb('488b85'),en(4,add(u(16),mul(sub(sub('n','ix'),u(1)),u(8)))),save(add('k',u(1)))],x('bor',nxt('m','k'),x('shl',add('ix',u(1)),u(16))))))))))
fn('function','s:'+S+' m r',U,l('name',word(add('r',u(104))),l('base',sub('name',u(2)),l('end',mate('m','base'),l('ps',add('name',u(1)),l('ret',nxt('m','ps'),l('body',add(nxt('m','ret'),u(2)),l('frame',c('rtlib','align',mul(add(sub('end','base'),u(1)),u(8)),u(16)),seq([put(fld(4),key('m','name'),st(0)),eb('4981ff'),en(4,st(11)),stop(0x83,3),eb('4981c701000000'),eb('554889e54881ec'),en(4,'frame'),c('compiler','parameters','s','m','ps','base',word(add('r',u(96))))],seq([ev('body'),eb('4981ef01000000'),eb('4889ec5dc3')],u(0)))))))))))
fn('functions','s:'+S+' m',U,fold('j','a',md('m',4),u(0),l('r',c('wire','row','s','m','j'),if_(eq(word(add('r',u(64))),u(1)),c('compiler','function','s','m','r'),'a'))))
fn('entrytype','s:'+S,U,fold('j','a',md(st(4),4),u(0),l('r',c('wire','row','s',st(4),'j'),if_(and_(eq(word(add('r',u(64))),u(1)),eq(word(add('r',u(104))),st(5))),word(add('r',u(88))),'a'))))
fn('limits','s:'+S,U,seq([ss(i+8,word(u(8+8*i))) for i in range(6)],req(and_(lt(u(0),st(8)),le(st(8),u(1000000000)),le(st(9),u(5000000)),le(st(10),u(131072)),lt(u(0),st(11)),le(st(11),u(128)),le(st(12),u(524288)),le(st(13),u(524288))),u(0))))
fn('main','', 'rec_ru', l('o',x('alloc',u(2000000)),l('state',x('alloc',u(64)),l('mods',x('alloc',u(264)),l('ops',x('alloc',u(528033)),l('syms',x('alloc',u(528033)),l('fix',x('alloc',u(131072)),l('s',x('record',S,'o','state','mods','ops','syms','fix'),seq([c('wire','parse','s'),c('compiler','limits','s'),c('rtlib','layout','s'),ss(0,u(4096))],l('ty',c('compiler','entrytype','s'),req(or_(eq('ty',u(1)),eq('ty',u(23))),seq([if_(eq('ty',u(1)),c('rtlib','rt_scalar','s'),c('rtlib','rt_record','s')),fold('j','a',st(3),u(0),c('compiler','functions','s',add('j',u(1)))),c('emit','resolve','s'),patch(st(6),get(fld(4),key(st(4),st(5)))),c('rtlib','header','s')],x('record','rec_ru','o',st(0))))))))))))))
# Export all cross-module functions, derive explicit imports from source.
for n,data in mods.items():
 exports=set(data['exports'] or [])
 for other,v in mods.items():
  if other==n:continue
  for _,_,_,body in v['fns']:
   exports.update(re.findall(r'\(call '+n+r' ([a-z0-9_]+)(?=[ )])',body))
 data['exports']=sorted(exports)
for n,data in mods.items():
 calls=sorted(set(t for _,_,_,body in data['fns'] for t in re.findall(r'\(call ([a-z0-9_]+) ([a-z0-9_]+)(?=[ )])',body) if t[0]!=n))
 imports=[]
 for m,f in calls:
  ps,rt=sig[m,f];imports.append(f'(import {m} {f} (params {" ".join(t for _,t in ps)}) (returns {rt}) (effects {mods[m]["eff"]}))')
 lines=[f'; R004 native general-HLIR backend. Local wire; not canonical MCIR.',f'(module {n} (effects {data["eff"]})', ' (imports '+'\n  '.join(imports)+')',' (exports '+' '.join(data['exports'])+')']
 for k,ps,rt,b in data['fns']:
  lines.append(f' (fn {k} (params {" ".join(f"({p} {t})" for p,t in ps)}) (returns {rt})\n  (body {b}))')
 lines.append(')');(D/(n+'.hlir')).write_text('\n'.join(lines)+'\n')
import json
(D/'runtime-template.json').write_text(json.dumps(metadata,sort_keys=True,separators=(',',':'))+'\n')
