from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from mcct_portable5 import emit
if len(sys.argv)!=2:raise SystemExit('usage: render-portable-lowerer-source.py OUTDIR')
P=Path(sys.argv[1]);P.mkdir(parents=True,exist_ok=False)
# Tiny authoring DSL. Generates ordinary HLIR, not a runtime prerequisite.
def U(x): return str(x) if isinstance(x,str) else f'(u64 {x%2**64})'
def E(op,*args):return '('+op+(' '+' '.join(U(x) for x in args) if args else '')+')'
def C(mod,fn,*a):return E('call',mod,fn,*a)
def add(a,b):return E('add',a,b)
def sub(a,b):return E('sub',a,b)
def mul(a,b):return E('mul',a,b)
def eq(a,b):return E('eq',a,b)
def lt(a,b):return E('lt',a,b)
def AND(a,b):return E('and',a,b)
def OR(a,b):return E('or',a,b)
def le(a,b):return E('not',lt(b,a))
def IF(c,a,b):return E('if',c,a,b)
def req(c,a):return E('require',c,a)
def fld(n):return E('field',str(n),'s')
def ld(n,i):return E('load',fld(n),i)
def st(n,i,v):return E('store',fld(n),i,v)
def state(i):return C('paout','get','s',i)
def sett(i,v):return st(1,i,v)
counter=0
def seq(*steps):
    global counter
    # Each effect executed exactly once. Names local to expression.
    z=U(steps[-1]);
    for i,x in reversed(list(enumerate(steps[:-1]))):
        counter+=1;k,v=x if isinstance(x,tuple) else ('zz'+str(counter),x);z=E('let',k,v,z)
    return z
def fold(n,acc,lim,init,body):return E('fold',n,acc,lim,init,body)
def wh(n,init,cond,body):return E('while',n,init,cond,body)
R='rec_rrrrrr'; mods={};
def fn(m,n,ps,b,ret='u64'):
    mods.setdefault(m,[]).append((n,ps,b,ret))
def p(*ns):return [('s',R)]+[(n,'u64') for n in ns]
# state layout: action count, num mods/entry same as wire, config same as boot, registers 20..24, layout 25..28, stack size 29, maxframe 30
# field 5 = two cells per action, field 4 = key -> action+1 (module 0 reserved for runtime)
def out(k,d=0,src=0,t=0,v=0):
    if all(isinstance(x,int) for x in (k,d,src,t)):return C('paout','packed','s',k|(d<<8)|(src<<16)|(t<<24),v)
    return C('paout','logical','s',k,d,src,t,v)
def reg(i):return i
def con(d,v):return out(1,d,v=v)
def imm(d,s,v):return out(2,d,s,v=v)
def bin(op,d,s,t):return out(3,d,s,t,('add','sub','mul','band','bor','bxor','shl','lshr').index(op))
def mem(w,d,s,v):return out(5 if w else 4,d,s,v=v)
def slot(w,d,s,v):return out(7 if w else 6,d,s,v=v)
def addr(d,s,v):return out(8,d,s,v=v)
def adj(v):return out(9,v=v)
def byte(w,d,s):return out(11 if w else 10,d,s)
def branch(op,s,t,v):return out(12,('eq','ne','ult','uge').index(op),s,t,v)
def jump(v):return out(13,v=v)
def call(v):return out(14,v=v)
def dest(k):return 2**32+k if isinstance(k,int) else add(2**32,k)
def label(k):return C('paout','label','s',k)
def patch(p):return C('paout','patch','s',p,state(0))
def save(i,b,r=0):return C('paout','tokenslot','s',7,i,b,r)
def load(i,b,r=0):return C('paout','tokenslot','s',6,i,b,r)
def nex(i):return C('wire','next','s','m',i)
def mate(i):return C('wire','mate','s','m',i)
def word(p,n):return C('wire','word',p,n)
def row(j):return C('wire','row','s','m',j)
def lit(i):return C('wire','literal','s','m',i)
def op(i):return ld(3,add(mul('m',16001),i))
def target(i):return word(add(add(ld(2,add(mul('m',8),2)),mul(i,8)),4),4)
# runtime symbol keys
keys={}
def key(n):
    if n not in keys:keys[n]=len(keys)+1
    return keys[n]
for n in ['rt_alloc','rt_length','rt_load','rt_store']+[emit.stop(v[1]) for v in emit.STOPS.values()]:key(n)
def rt(n):return dest(key(n))
def stop(n):return rt(emit.stop(n))
# output and deferred symbol resolution
fn('paout','act',p('k','d','x','t','v'),seq(('n',state(0)),req(lt('n',43688),seq(st(5,mul('n',2),E('bor','k',E('bor',E('shl','d',8),E('bor',E('shl','x',16),E('shl','t',24))))),st(5,add(mul('n',2),1),'v'),sett(0,add('n',1)),'n'))))
fn('paout','get',p('i'),ld(1,'i'))
fn('paout','physical',p('r'),IF(lt('r',8),add(state(20),'r'),state(add(13,'r'))))
# kinds with register operands: 1 D; 2..8 D,S; 3 D,S,T; 10/11 D,S; 12 S,T with D=condition.
phys=lambda r:C('paout','physical','s',r)
fn('paout','logical',p('k','d','x','t','v'),C('paout','act','s','k',IF(OR(le('k',8),OR(eq('k',10),eq('k',11))),phys('d'),'d'),IF(OR(AND(le(2,'k'),le('k',8)),AND(le(10,'k'),le('k',12))),phys('x'),'x'),IF(OR(eq('k',3),eq('k',12)),phys('t'),'t'),'v'))
fn('paout','packed',p('h','v'),C('paout','logical','s',*[E('band',E('lshr','h',8*i),255) for i in range(4)],'v'))
fn('paout','tokenslot',p('k','i','base','r'),C('paout','logical','s','k','r',10,0,mul(add(sub('i','base'),1),8)))
fn('paout','label',p('k'),req(eq(ld(4,'k'),0),st(4,'k',add(state(0),1))))
fn('paout','patch',p('i','v'),st(5,add(mul('i',2),1),'v'))
fn('paout','put',p('p','n','v'),fold('j','a','n',0,st(0,add('p','j'),E('band',E('lshr','v',mul('j',8)),255))))
fn('paout','finish',p(),seq(('n',state(0)),C('paout','put','s',0,8,int.from_bytes(b'MCCTPA01','little')),C('paout','put','s',8,4,state(19)),C('paout','put','s',12,4,'n'),C('paout','put','s',16,4,add(state(28),state(29))),C('paout','put','s',20,4,0),fold('j','a','n',0,seq(('h',ld(5,mul('j',2))),('v',ld(5,add(mul('j',2),1))),('k',E('band','h',255)),('value',IF(AND(AND(le(12,'k'),le('k',14)),le(2**32,'v')),seq(('l',ld(4,sub('v',2**32))),req(lt(0,'l'),sub('l',1))),'v')),C('paout','put','s',add(24,mul('j',12)),4,'h'),C('paout','put','s',add(28,mul('j',12)),8,'value'))),add(24,mul('n',12))))
# native lowering
A,B,D,T,V=reg(0),reg(1),reg(2),reg(4),reg(5); Z=11;G=8;SP=10
def ex(i):return C('plower','expr','s','m',i,'base')
def savei(i,r=0):return save(i,'base',r)
def loadi(i,r=0):return load(i,'base',r)
fn('plower','tick',p(),seq(mem(False,T,G,0),branch('eq',T,Z,stop('FUEL')),imm(T,T,-1),mem(True,T,G,0)))
fn('plower','letstep',p('m','i','base'),seq(('v',add('i',3)),C('plower','tick','s'),ex('v'),savei(add('i',2)),nex('v')))
fn('plower','ifexpr',p('m','i','base'),seq(('a',add('i',2)),('b',nex('a')),('d',nex('b')),ex('a'),('p',branch('eq',A,Z,0)),ex('b'),('q',jump(0)),patch('p'),ex('d'),patch('q')))
fn('plower','reqexpr',p('m','i','base'),seq(('a',add('i',2)),ex('a'),branch('eq',A,Z,stop('REQUIRE')),ex(nex('a'))))
fn('plower','shortexpr',p('m','i','base','op'),seq(('a',add('i',2)),ex('a'),('p',IF(eq('op',19),branch('eq',A,Z,0),branch('ne',A,Z,0))),ex(nex('a')),patch('p')))
fn('plower','foldexpr',p('m','i','base'),seq(('idx',add('i',2)),('acc',add('i',3)),('cnt',add('i',4)),('ini',nex('cnt')),('body',nex('ini')),ex('cnt'),con(B,state(12)),branch('ult',B,A,stop('LOOP_LIMIT')),savei('cnt'),ex('ini'),savei('acc'),con(A,0),savei('idx'),('start',state(0)),loadi('idx'),loadi('cnt',1),('done',branch('uge',A,B,0)),ex('body'),savei('acc'),loadi('idx'),imm(A,A,1),savei('idx'),jump('start'),patch('done'),loadi('acc')))
fn('plower','whileexpr',p('m','i','base'),seq(('acc',add('i',2)),('ini',add('i',3)),('cond',nex('ini')),('body',nex('cond')),ex('ini'),savei('acc'),con(A,0),savei('i'),('start',state(0)),ex('cond'),('done',branch('eq',A,Z,0)),loadi('i'),con(B,state(12)),branch('uge',A,B,stop('LOOP_LIMIT')),ex('body'),savei('acc'),loadi('i'),imm(A,A,1),savei('i'),jump('start'),patch('done'),loadi('acc')))
fn('plower','evalargs',p('m','i','base','a'),seq(('end',mate('i')),wh('j','a',lt('j','end'),seq(ex('j'),savei('j'),nex('j')))))
# packed loop cursor: low 16 bits token, upper bits argument index. Preserve contiguous argument block in scratch beyond function tokens.
def iterargs(a,body):return wh('j',a,lt(E('band','j',65535),'end'),seq(('k',E('band','j',65535)),('ix',E('lshr','j',16)),body,E('bor',nex('k'),E('shl',add('ix',1),16))))
fn('plower','callexpr',p('m','i','base'),seq(('a',add('i',4)),('end',mate('i')),('key0',add(mul('m',16001),target('i'))),('r',ld(3,'key0')),C('plower','evalargs','s','m','i','base','a'),iterargs('a',seq(loadi('k'),slot(True,A,SP,add(state(31),mul('ix',8))))),addr(A,SP,state(31)),call(dest(IF(eq('r',0),'key0','r')))))
fn('plower','recordexpr',p('m','i','base'),seq(('a',add('i',3)),('end',mate('i')),('packed',wh('j','a',lt(E('band','j',65535),'end'),E('bor',nex(E('band','j',65535)),add(E('band','j',4294901760),65536)))),('n',E('lshr','packed',16)),C('plower','evalargs','s','m','i','base','a'),con(A,'n'),call(rt('rt_alloc')),savei('i'),iterargs('a',seq(loadi('i'),con(B,'ix'),loadi('k',2),call(rt('rt_store')))),loadi('i')))
fn('plower','fieldexpr',p('m','i','base'),seq(ex(add('i',3)),con(B,lit(add('i',2))),call(rt('rt_load'))))
fn('plower','compare',p('op'),seq(('p',IF(eq('op',18),branch('ult',A,B,0),IF(eq('op',21),branch('eq',A,Z,0),branch('eq',A,B,0)))),con(A,0),('q',jump(0)),patch('p'),con(A,1),patch('q')))
# op dispatcher split to limit runtime depth
ops={9:C('plower','compare','s','op'),10:bin('add',A,A,B),11:bin('sub',A,A,B),12:bin('mul',A,A,B),13:bin('band',A,A,B),14:bin('bor',A,A,B),15:bin('bxor',A,A,B),16:seq(con(D,64),branch('uge',B,D,stop('SHIFT_RANGE')),bin('shl',A,A,B)),17:seq(con(D,64),branch('uge',B,D,stop('SHIFT_RANGE')),bin('lshr',A,A,B)),18:C('plower','compare','s','op'),21:C('plower','compare','s','op'),22:call(rt('rt_alloc')),23:call(rt('rt_length')),24:call(rt('rt_load')),25:call(rt('rt_store')),26:mem(False,A,G,32),27:seq(mem(False,B,G,32),branch('uge',A,B,stop('INPUT_BOUNDS')),addr(B,G,state(26)),bin('add',B,B,A),byte(False,A,B))}
def dispatch(mapping,default=req('false',0)):
    z=default
    for k,v in reversed(list(mapping.items())):z=IF(eq('op',k),v,z)
    return z
fn('plower','operlo',p('op'),dispatch({k:v for k,v in ops.items() if k<18}))
fn('plower','operhi',p('op'),dispatch({k:v for k,v in ops.items() if k>=18}))
fn('plower','ordinary',p('m','i','base','op'),seq(('end',mate('i')),('a',add('i',2)),('b',IF(lt('a','end'),nex('a'),'end')),('d',IF(lt('b','end'),nex('b'),'end')),C('plower','evalargs','s','m','i','base','a'),IF(lt('a','end'),loadi('a'),0),IF(lt('b','end'),loadi('b',1),0),IF(lt('d','end'),loadi('d',2),0),IF(lt('op',18),C('plower','operlo','s','op'),C('plower','operhi','s','op'))))
fn('plower','group0',p('m','i','base','op'),dispatch({1:con(A,lit(add('i',2))),3:C('plower','whileexpr','s','m','i','base'),4:C('plower','foldexpr','s','m','i','base'),5:C('plower','recordexpr','s','m','i','base'),6:C('plower','fieldexpr','s','m','i','base'),7:C('plower','ifexpr','s','m','i','base'),8:C('plower','reqexpr','s','m','i','base')}))
fn('plower','group1',p('m','i','base','op'),dispatch({19:C('plower','shortexpr','s','m','i','base','op'),20:C('plower','shortexpr','s','m','i','base','op'),28:C('plower','callexpr','s','m','i','base'),29:con(A,1),30:con(A,0),31:loadi(target('i'))},C('plower','ordinary','s','m','i','base','op')))
fn('plower','terminal',p('m','i','base'),req(AND(lt(0,'i'),le('i',ld(2,add(mul('m',8),7)))),seq(('op',op('i')),C('plower','tick','s'),IF(lt('op',9),C('plower','group0','s','m','i','base','op'),C('plower','group1','s','m','i','base','op')))))
fn('plower','expr',p('m','i','base'),seq(('node',wh('j','i',eq(op('j'),2),C('plower','letstep','s','m','j','base'))),C('plower','terminal','s','m','node','base')))
# Runtime generated from the historical policy, with dynamic operands, no encoded instructions.
class X:
    def __init__(self,s):self.s=s
    def __str__(self):return self.s
    def __add__(self,o):return X(add(self.s,str(o) if isinstance(o,X) else o))
    def __radd__(self,o):return X(add(o,self.s))
    def __sub__(self,o):return X(sub(self.s,str(o) if isinstance(o,X) else o))
    def __rsub__(self,o):return X(sub(o,self.s))
def cv(v):return str(v) if isinstance(v,X) else v
class Rec:
    def __init__(self):self.steps=[];self.reg=[reg(i) for i in range(8)];self.g=G;self.sp=SP;self.zero=Z
    def x(self,f,*v):self.steps.append(f(*[cv(i) for i in v]))
    def const(self,d,v):self.x(con,d,v)
    def copy(self,d,s):self.x(imm,d,s,0)
    def imm(self,d,s,v):self.x(imm,d,s,v)
    def mem(self,w,d,s,v):self.x(mem,w,d,s,v)
    def slot(self,w,d,s,v):self.x(slot,w,d,s,v)
    def address(self,d,s,v):self.x(addr,d,s,v)
    def bin(self,o,d,s,t):self.x(bin,o,d,s,t)
    def byte(self,w,d,s):self.x(byte,w,d,s)
    def label(self,n):self.x(label,key(n))
    def call(self,n):self.x(call, dest(add(mul(state(4),16001),state(5))) if n=='fn_5_entry_main' else rt(n))
    def jump(self,n):self.x(jump,rt(n))
    def branch(self,o,s,t,n):self.x(branch,o,s,t,rt(n))
    def syscall(self,n):self.x(out,15,0,0,0,n)
    def ret(self):self.x(out,16)
limits={n:X(state(i)) for i,n in enumerate(('fuel','heap_cells','allocations','call_depth','loop_limit','input_max'),8)}
lay={n:X(state(i)) for i,n in enumerate(('heap','input','output','stack'),25)}
a=Rec();b=Rec();emit.runtime(a,limits,lay,('entry','main'),'u64',X(state(29)));emit.runtime(b,limits,lay,('entry','main'),'rec_ru',X(state(29)))
# common prefix and suffix factored; bounded function bodies
n=0
while n<min(len(a.steps),len(b.steps)) and a.steps[n]==b.steps[n]:n+=1
j=0
while j<min(len(a.steps)-n,len(b.steps)-n) and a.steps[-j-1]==b.steps[-j-1]:j+=1
assert j>0
parts=[('pre',a.steps[:n]),('scalar',a.steps[n:-j]),('record',b.steps[n:-j]),('post',a.steps[-j:])]
for name,steps in parts:
    calls=[]
    for i in range(0,len(steps),18):
        k=f'{name}{i//18}';fn('prt',k,p(),seq(*steps[i:i+18],0));calls.append(C('prt',k,'s'))
    fn('prt',name,p(),seq(*calls,0))
fn('prt','runtime',p('ty'),seq(C('prt','pre','s'),IF(eq('ty',1),C('prt','scalar','s'),C('prt','record','s')),C('prt','post','s')))
# driver
lr=9
def align(v,n):return E('band',add(v,n-1),-n)
def meta(i):return ld(2,add(mul('m',8),i))
def fcoords(body):return seq(('name',word(add('r',104),8)),('base',sub('name',2)),('end',mate('base')),('ps',add('name',1)),('ret',nex('ps')),('body',add(nex('ret'),2)),('scratch',mul(add(sub('end','base'),2),8)),('frame',align(add('scratch',128),16)),body)
fn('pdriver','measure',p('m','r'),fcoords(IF(lt(state(30),'frame'),sett(30,'frame'),0)))
fn('pdriver','parameters',p('m','ps','base'),seq(('end',mate('ps')),iterargs(add('ps',2),seq(mem(False,B,A,mul('ix',8)),savei(add('k',1),1)))))
fn('pdriver','function',p('m','r'),fcoords(seq(label(add(mul('m',16001),'name')),sett(31,'scratch'),mem(False,T,G,8),con(V,state(11)),branch('uge',T,V,stop('CALL_DEPTH')),imm(T,T,1),mem(True,T,G,8),adj(sub(0,'frame')),mem(True,lr,SP,0),C('pdriver','parameters','s','m','ps','base'),ex('body'),mem(False,T,G,8),imm(T,T,-1),mem(True,T,G,8),mem(False,lr,SP,0),adj('frame'),out(16))))
fn('pdriver','functions',p('m','measure'),fold('j','a',meta(4),0,seq(('r',row('j')),IF(eq(word(add('r',64),8),1),IF(eq('measure',1),C('pdriver','measure','s','m','r'),C('pdriver','function','s','m','r')),0))))
fn('pdriver','entrytype',p('m'),fold('j','a',meta(4),0,seq(('r',row('j')),IF(AND(eq(word(add('r',64),8),1),eq(word(add('r',104),8),state(5))),word(add('r',88),8),'a'))))
# same validated limits as x86 boot4r4
conds=[lt(0,state(8)),le(state(8),1000000000),le(state(9),5000000),le(state(10),131072),lt(0,state(11)),le(state(11),128),le(state(12),524288),le(state(13),524288)]
c=conds[-1]
for x in reversed(conds[:-1]):c=AND(x,c)
fn('pdriver','limits',p(),seq(*[sett(8+i,word(8+8*i,8)) for i in range(6)],req(c,seq(sett(25,align(add(128,mul(16,add(state(10),1))),8)),sett(26,add(state(25),mul(8,state(9)))),sett(27,align(add(add(state(26),state(13)),1),8)),sett(28,align(add(state(27),IF(lt(state(9),8),8,state(9))),16))))))
fn('pdriver','run',p('machine'),seq(sett(19,'machine'),sett(20,IF(eq('machine',183),0,10)),sett(21,IF(eq('machine',183),19,18)),sett(22,IF(eq('machine',183),30,1)),sett(23,IF(eq('machine',183),31,2)),sett(24,IF(eq('machine',183),31,0)),C('wire','parse','s'),C('pdriver','limits','s'),('ty',C('pdriver','entrytype','s',state(4))),req(OR(eq('ty',1),eq('ty',23)),seq(fold('j','a',state(3),0,C('pdriver','functions','s',add('j',1),1)),sett(29,align(add(mul(state(30),state(11)),4096),16)),req(AND(le(state(29),4194304),lt(add(state(28),state(29)),67108864)),seq(C('prt','runtime','s','ty'),fold('j','a',state(3),0,C('pdriver','functions','s',add('j',1),0)),C('paout','finish','s')))))))
for name,mach in [('main',req(le(8,E('input_len')),IF(eq(word(0,8),3552853328700588877),183,243)))]:
    fn('pdriver',name,[],seq(('o',E('alloc',524288)),('st',E('alloc',64)),('mods',E('alloc',264)),('ops',E('alloc',528033)),('syms',E('alloc',528033)),('actions',E('alloc',87376)),('s',E('record',R,'o','st','mods','ops','syms','actions')),('n',C('pdriver','run','s',mach)),E('record','rec_ru','o','n')),'rec_ru')
# module emission: compute cross-module imports from actual call text; each module input effect except paout/prt (none)
import re
effects={'paout':'none','plower':'input','prt':'none','pdriver':'input_output','wire':'input'}
wire={'word':(['u64','u64'],'u64'),'mate':([R,'u64','u64'],'u64'),'next':([R,'u64','u64'],'u64'),'literal':([R,'u64','u64'],'u64'),'row':([R,'u64','u64'],'u64'),'parse':([R],'u64')}
for m,fs in mods.items():
    refs=sorted({(a,b) for _,_,body,_ in fs for a,b in re.findall(r'\(call ([a-z0-9_]+) ([a-z0-9_]+)',body) if a!=m})
    imports=[]
    for a,b in refs:
        if a=='wire':ps,ret=wire[b]
        else:_,params,_,ret=next(z for z in mods[a] if z[0]==b);ps=[t for _,t in params]
        imports.append(f'(import {a} {b} (params {" ".join(ps)}) (returns {ret}) (effects {effects[a]}))')
    # exported only if used across modules or entry points
    exports=sorted({b for mm,ff in mods.items() if mm!=m for _,_,body,_ in ff for a,b in re.findall(r'\(call ([a-z0-9_]+) ([a-z0-9_]+)',body) if a==m}|({'main'} if m=='pdriver' else set()))
    text=f'; R007 native symbolic lowering; generated by reviewable authoring helper.\n(module {m} (effects {effects[m]})\n (imports '+ '\n  '.join(imports)+')\n (exports '+' '.join(exports)+')\n'
    for name,ps,body,ret in fs:text+=f' (fn {name} (params '+ ' '.join(f'({n} {t})' for n,t in ps)+f') (returns {ret})\n  (body {body}))\n'
    (P/(m+'.hlir')).write_text((text+')\n').replace('(call wire ', '(call pwire ').replace('(import wire ', '(import pwire '))
wiretext=(ROOT/'fixtures/maturity4r4/wire.hlir').read_text().replace('(module wire ', '(module pwire ').replace('(call wire ', '(call pwire ').replace('(eq (call pwire word (u64 0) (u64 8)) (u64 3552853328700588877))','(or (eq (call pwire word (u64 0) (u64 8)) (u64 3552853328700588877)) (eq (call pwire word (u64 0) (u64 8)) (u64 3624910922738516813)))');(P/'pwire.hlir').write_text(wiretext)
print({p.name:p.stat().st_size for p in P.glob('*.hlir')},'runtime keys',keys)
