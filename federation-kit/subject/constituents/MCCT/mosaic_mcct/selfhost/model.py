"""HLIR-SH1: deterministic, typed, bounded, mutable-region computation.
Source parser and evaluator are the Python bootstrap, not the future native frontend.
All cells contain a typed unsigned value; records are nominal, arenas are disjoint.
"""
import re
from mcct.model import need, root, canonical
from mcct_common import digest

PROFILE='mcct.hlir.selfhost.arena.v1'
SH2_PROFILE='mcct.hlir.selfhost.arena.sh2.v1'
SH2_CAP=262144; SH2_CELLS=600000; SH2_FUNCTIONS=96; SH2_FUEL=150000000; SH2_STACK=1048576
WIDTH={'u8':8,'u32':32,'u64':64,'bool':1}
MAX_SOURCE=131072; MAX_TOKENS=40000; MAX_DEPTH=80; MAX_CAP=65536
MAX_CELLS=131072; MAX_FUNCTIONS=48; MAX_LOCALS=64; MAX_FUEL=5000000
MAX_STACK=262144
STATUSES={0:'OK',2:'INPUT_LIMIT',3:'IO_ERROR',4:'BOUNDS',6:'DIVISION_ZERO',7:'SHIFT_RANGE',8:'FUEL',9:'LOOP_LIMIT',10:'ASSERTION',11:'OUTPUT_LENGTH'}
ARITH={'add','sub','mul','udiv','urem','band','bor','bxor','shl','lshr'}
RESERVED=set(WIDTH)|ARITH|set('module profile entry fuel effects bounded_stream input output arena record fn params locals returns block assign put if while require return call get len cap cast eq lt not bnot and or true false'.split())

def ident(s):
    need(type(s) is str and re.fullmatch('[a-z][a-z0-9_]{0,47}',s) is not None and s not in RESERVED,'SH_IDENTIFIER');return s

def nat(s,limit):
    need(type(s) is str and re.fullmatch('0|[1-9][0-9]{0,19}',s) is not None,'SH_NAT');v=int(s);need(v<=limit,'SH_NAT_LIMIT');return v

def sexpr(raw):
    need(type(raw) is bytes and 0<len(raw)<=MAX_SOURCE,'SH_SOURCE_LIMIT')
    s=raw.decode('ascii');need(all(c in '\t\n\r' or 32<=ord(c)<=126 for c in s),'SH_SOURCE_CHAR')
    s=re.sub(r';[^\n]*','',s);ts=re.findall(r'\(|\)|[^\s()]+',s);need(len(ts)<=MAX_TOKENS,'SH_TOKEN_LIMIT')
    stack=[];top=[]
    for t in ts:
        if t=='(':need(len(stack)<MAX_DEPTH,'SH_DEPTH');stack.append([])
        elif t==')':
            need(stack,'SH_PAREN');x=stack.pop();(stack[-1] if stack else top).append(x)
        else:
            need(stack and re.fullmatch('[a-z][a-z0-9_]{0,47}|0|[1-9][0-9]{0,19}',t),'SH_TOKEN');stack[-1].append(t)
    need(not stack and len(top)==1,'SH_TOP');return top[0]

def form(x,tag,n=None):
    need(type(x) is list and len(x)>0 and x[0]==tag and (n is None or len(x)==n+1),'SH_FORM_'+tag);return x[1:]

def ty(t):need(type(t) is str and t in WIDTH,'SH_TYPE');return t

def fields(xs,limit):
    need(len(xs)<=limit,'SH_FIELDS_LIMIT');out=[];seen=set()
    for x in xs:
        need(type(x) is list and len(x)==2,'SH_FIELD');n=ident(x[0]);need(n not in seen,'SH_DUPLICATE');seen.add(n);out.append([n,ty(x[1])])
    return out

def parse(raw):
    a=form(sexpr(raw),'module');need(len(a)>=7,'SH_MODULE');name=ident(a[0]);extended=len(a)>1 and a[1]==['profile','sh2'];a=[a[0]]+a[2:] if extended else a;cap_limit=SH2_CAP if extended else MAX_CAP;cell_limit=SH2_CELLS if extended else MAX_CELLS;fn_limit=SH2_FUNCTIONS if extended else MAX_FUNCTIONS;fuel_limit=SH2_FUEL if extended else MAX_FUEL;entry=ident(form(a[1],'entry',1)[0]);fuel=nat(form(a[2],'fuel',1)[0],fuel_limit);need(fuel>0 and a[3]==['effects','bounded_stream'],'SH_EFFECT_PROFILE')
    ni=nat(form(a[4],'input',1)[0],cap_limit);no=nat(form(a[5],'output',1)[0],cap_limit);need(ni>0 and no>0,'SH_CAPACITY')
    regions={'input':{'cap':ni,'fields':[['byte','u8']],'mode':'READ'},'output':{'cap':no,'fields':[['byte','u8']],'mode':'STAGED'}}
    fns={};nodes=0;seen_fn=False
    def bump():
        nonlocal nodes
        nodes+=1;need(nodes<=20000,'SH_NODE_LIMIT')
    def E(x,env):
        bump()
        if type(x) is str:
            if x in ('true','false'):return {'op':'lit','t':'bool','v':int(x=='true')}
            need(x in env,'SH_UNBOUND');return {'op':'var','t':env[x],'v':x}
        need(type(x) is list and x and type(x[0]) is str,'SH_EXPR');op=x[0];args=x[1:]
        def ar(n):need(len(args)==n,'SH_ARITY_'+op)
        def ex():return [E(y,env) for y in args]
        def N(t,es,**extra):return {'op':op,'t':t,'args':es,**extra}
        if op in WIDTH and op!='bool':ar(1);return {'op':'lit','t':op,'v':nat(args[0],(1<<WIDTH[op])-1)}
        if op=='cast':
            ar(2);t=ty(args[0]);e=E(args[1],env);need(t!='bool' and e['t']!='bool','SH_CAST');return N(t,[e])
        if op in ARITH|{'eq','lt','and','or'}:
            ar(2);es=ex();t=es[0]['t'];need(t==es[1]['t'],'SH_OPERAND_TYPE');need((op in ('and','or') and t=='bool') or (op=='eq') or (op not in ('and','or') and t!='bool'),'SH_OPERAND_KIND');return N('bool' if op in ('eq','lt','and','or') else t,es)
        if op in ('not','bnot'):
            ar(1);es=ex();t=es[0]['t'];need((op=='not')==(t=='bool'),'SH_UNARY_TYPE');return N(t,es)
        if op in ('len','cap'):
            ar(1);r=args[0];need(type(r) is str and r in regions and (op=='cap' or r=='input'),'SH_REGION_LENGTH');return N('u64',[],region=r)
        if op=='get':
            ar(3);r,f,i=args;need(type(r) is str and r in regions and type(f) is str and f in dict(regions[r]['fields']),'SH_FIELD_LOOKUP');ix=E(i,env);need(ix['t']=='u64','SH_INDEX_TYPE');return N(dict(regions[r]['fields'])[f],[ix],region=r,field=f)
        if op=='call':
            need(args and type(args[0]) is str and args[0] in fns,'SH_FORWARD_OR_RECURSIVE_CALL');f=fns[args[0]];es=[E(y,env) for y in args[1:]];need([e['t'] for e in es]==[p[1] for p in f['params']],'SH_CALL_TYPE');return N(f['returns'],es,function=args[0])
        raise ValueError('SH_UNKNOWN_EXPR_'+op)
    def B(x,env,ret):return [S(y,env,ret) for y in form(x,'block')]
    def S(x,env,ret):
        bump();need(type(x) is list and x and type(x[0]) is str,'SH_STMT');op=x[0];args=x[1:]
        def ar(n):need(len(args)==n,'SH_ARITY_'+op)
        if op=='assign':
            ar(2);n=args[0];need(type(n) is str and n in env,'SH_ASSIGN');e=E(args[1],env);need(e['t']==env[n],'SH_ASSIGN_TYPE');return {'op':op,'var':n,'e':e}
        if op=='put':
            ar(4);r,f,i,v=args;need(type(r) is str and r in regions and r!='input' and type(f) is str and f in dict(regions[r]['fields']),'SH_WRITE_REGION');ix=E(i,env);e=E(v,env);need(ix['t']=='u64' and e['t']==dict(regions[r]['fields'])[f],'SH_STORE_TYPE');return {'op':op,'region':r,'field':f,'index':ix,'e':e}
        if op=='if':
            ar(3);e=E(args[0],env);need(e['t']=='bool','SH_CONDITION');return {'op':op,'e':e,'yes':B(args[1],env,ret),'no':B(args[2],env,ret)}
        if op=='while':
            ar(3);n=nat(args[0],fuel_limit);need(n>0,'SH_LOOP_LIMIT');e=E(args[1],env);need(e['t']=='bool','SH_CONDITION');return {'op':op,'limit':n,'e':e,'body':B(args[2],env,ret)}
        if op in ('return','require'):
            ar(1);e=E(args[0],env);need(e['t']==(ret if op=='return' else 'bool'),'SH_RETURN_OR_ASSERT_TYPE');return {'op':op,'e':e}
        raise ValueError('SH_UNKNOWN_STMT_'+op)
    for decl in a[6:]:
        need(type(decl) is list and decl,'SH_DECL')
        if decl[0]=='arena':
            need(not seen_fn,'SH_ARENA_ORDER');r,n,rec=form(decl,'arena',3);r=ident(r);need(r not in regions,'SH_DUPLICATE_REGION');n=nat(n,cap_limit);fs=fields(form(rec,'record'),16);need(n>0 and fs,'SH_REGION_SIZE');regions[r]={'cap':n,'fields':fs,'mode':'SCRATCH'};need(sum(v['cap']*len(v['fields']) for v in regions.values())<=cell_limit,'SH_CELL_LIMIT')
        else:
            seen_fn=True;n,ps,ls,rs,body=form(decl,'fn',5);n=ident(n);need(n not in fns and len(fns)<fn_limit,'SH_FN_LIMIT_OR_DUPLICATE');ps=fields(form(ps,'params'),6);ls=fields(form(ls,'locals'),MAX_LOCALS);env=dict(ps+ls);need(len(env)==len(ps)+len(ls),'SH_DUPLICATE_LOCAL');ret=ty(form(rs,'returns',1)[0]);b=B(body,env,ret);need(b and b[-1]['op']=='return','SH_FINAL_RETURN');fns[n]={'params':ps,'locals':ls,'returns':ret,'body':b}
    need(entry in fns and not fns[entry]['params'] and fns[entry]['returns']=='u64','SH_ENTRY_SIGNATURE')
    need(sum(v['cap']*len(v['fields']) for v in regions.values())<=cell_limit,'SH_CELL_LIMIT')
    # Canonical order of function definitions is semantic (earlier-call restriction).
    ir={'schema':SH2_PROFILE if extended else PROFILE,'module':name,'entry':entry,'fuel':fuel,'regions':regions,'functions':fns,'function_order':list(fns),'region_order':list(regions),'effects':'bounded_stream'}
    return {'source_sha256':digest(raw),'ir':ir,'ir_root':root(ir),'standing':'INFORMATION_ONLY','authority_effect':'NONE'}

class Halt(Exception):
    def __init__(self,status):self.status=status
class Returned(Exception):
    def __init__(self,v):self.v=v

def evaluate(raw,data):
    need(type(data) is bytes,'SH_INPUT_BYTES');p=parse(raw);ir=p['ir'];regs=ir['regions'];fuel=ir['fuel'];initial=fuel
    if len(data)>regs['input']['cap']:return {'status':2,'output':b'','fuel_used':0}
    mem={r:[[0]*len(v['fields']) for _ in range(v['cap'])] for r,v in regs.items()}
    for i,b in enumerate(data):mem['input'][i][0]=b
    def tick():
        nonlocal fuel
        if fuel==0:raise Halt(8)
        fuel-=1
    def ix(r,f,i):
        if i>=(len(data) if r=='input' else regs[r]['cap']):raise Halt(4)
        return mem[r][i],list(dict(regs[r]['fields'])).index(f)
    def E(e,env):
        op=e['op'];t=e['t'];mask=(1<<WIDTH[t])-1
        if op=='lit':return e['v']
        if op=='var':return env[e['v']]
        if op=='len':return len(data)
        if op=='cap':return regs[e['region']]['cap']
        a=[E(x,env) for x in e['args']]
        if op=='get':row,f=ix(e['region'],e['field'],a[0]);return row[f]
        if op=='call':return F(e['function'],a)
        if op=='cast':return a[0]&mask
        if op=='not':return int(not a[0])
        if op=='bnot':return ~a[0]&mask
        x,y=a
        if op in ('udiv','urem') and not y:raise Halt(6)
        if op in ('shl','lshr') and y>=WIDTH[t]:raise Halt(7)
        if op=='eq':return int(x==y)
        if op=='lt':return int(x<y)
        if op=='add':return (x+y)&mask
        if op=='sub':return (x-y)&mask
        if op=='mul':return (x*y)&mask
        if op=='udiv':return x//y
        if op=='urem':return x%y
        if op in ('and','band'):return x&y
        if op in ('or','bor'):return x|y
        if op=='bxor':return x^y
        if op=='shl':return (x<<y)&mask
        if op=='lshr':return x>>y
        raise ValueError('SH_EVAL_OP')
    def B(body,env):
        for s in body:
            tick();op=s['op']
            if op=='assign':env[s['var']]=E(s['e'],env)
            elif op=='put':
                row,f=ix(s['region'],s['field'],E(s['index'],env));row[f]=E(s['e'],env)
            elif op=='if':B(s['yes'] if E(s['e'],env) else s['no'],env)
            elif op=='while':
                count=0
                while True:
                    tick()
                    if not E(s['e'],env):break
                    if count==s['limit']:raise Halt(9)
                    count+=1;B(s['body'],env)
            elif op=='require':
                if not E(s['e'],env):raise Halt(10)
            elif op=='return':raise Returned(E(s['e'],env))
    def F(n,args):
        f=ir['functions'][n];env={k:0 for k,t in f['locals']};env.update(zip((p[0] for p in f['params']),args))
        try:B(f['body'],env)
        except Returned as r:return r.v
        raise ValueError('SH_FALLTHROUGH')
    try:
        n=F(ir['entry'],[])
        if n>regs['output']['cap']:raise Halt(11)
        return {'status':0,'output':bytes(x[0] for x in mem['output'][:n]),'fuel_used':initial-fuel}
    except Halt as e:return {'status':e.status,'output':b'','fuel_used':initial-fuel}
