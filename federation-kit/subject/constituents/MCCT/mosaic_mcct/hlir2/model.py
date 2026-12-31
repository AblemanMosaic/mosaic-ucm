"""Closed HLIR2 functional computation profile; no host operations or aliases.
Types and expression trees are checked before execution. All resource ceilings
are local profile decisions, not a constitutional admission or physical budget.
"""
import re
from mcct.model import need, Refused, root, canonical
from mcct_common import digest
from copy import deepcopy
PROFILE='mcct.hlir.structured.pure.v1'
UINT={'u8':8,'u16':16,'u32':32}
MAX_NODES=4096; MAX_COST=100000; MAX_DEPTH=40; MAX_FOLD=32; MAX_FN=16
BIN={'add','sub','mul','udiv','urem','band','bor','bxor','shl','lshr','eq','lt','and','or'}
RESERVED={'module','entry','effects','none','fn','requires','ensures','body','result','true','false','if','let','fold','vec','get','set','cast','call','not','bnot'}|BIN|set(UINT)|{'bool'}
class Outcome(ValueError): pass

def name(s):
    need(type(s) is str and re.fullmatch(r'[a-z][a-z0-9_]{0,30}',s) and s not in RESERVED,'IDENTIFIER');return s

def typ(t):
    need(type(t) is str,'TYPE');
    if t in UINT or t=='bool':return t
    m=re.fullmatch(r'(u8|u16|u32|bool)x([1-9][0-9]?)',t)
    need(m is not None and int(m[2])<=32,'TYPE');return t

def vector(t):
    if t in UINT or t=='bool':return None
    k,n=t.split('x');return k,int(n)

def value_ok(t,x):
    v=vector(t)
    if v:return type(x) is list and len(x)==v[1] and all(value_ok(v[0],y) for y in x)
    if t=='bool':return type(x) is bool
    return type(x) is int and 0<=x<1<<UINT[t]

def sexpr(raw):
    need(type(raw) is bytes and 0<len(raw)<=65536,'SOURCE_BUDGET');s=raw.decode('ascii')
    s=re.sub(r';[^\n]*','',s);tokens=re.findall(r'\(|\)|[^\s()]+',s)
    need(len(tokens)<=20000,'TOKEN_BUDGET');stack=[];top=[]
    for t in tokens:
        if t=='(':
            need(len(stack)<MAX_DEPTH,'NESTING');stack.append([])
        elif t==')':
            need(bool(stack),'PAREN');node=stack.pop();(stack[-1] if stack else top).append(node)
        else:
            need(bool(stack) and re.fullmatch(r'[a-z][a-z0-9_]{0,31}|0|[1-9][0-9]{0,9}',t),'TOKEN');stack[-1].append(t)
    need(not stack and len(top)==1,'MODULE_SHAPE');return top[0]

def form(x,op,n):need(type(x) is list and len(x)==n+1 and x[0]==op,'FORM_'+op.upper());return x[1:]
def nat(x,limit):
    need(type(x) is str and re.fullmatch(r'0|[1-9][0-9]{0,9}',x),'NAT');n=int(x);need(n<=limit,'NAT_LIMIT');return n

def parse(raw):
    ast=sexpr(raw);need(len(ast)>=5 and ast[0]=='module','MODULE');mn=name(ast[1]);entry=name(form(ast[2],'entry',1)[0]);need(ast[3]==['effects','none'],'EFFECTS');fs={};nodes=0
    def E(e,env):
        nonlocal nodes
        nodes+=1;need(nodes<=MAX_NODES,'NODE_LIMIT')
        if type(e) is str:
            if e in ('true','false'):return {'op':'lit','type':'bool','value':e=='true','cost':1}
            need(e in env,'UNBOUND');return {'op':'var','type':env[e],'name':e,'cost':1}
        need(type(e) is list and len(e)>=1 and type(e[0]) is str,'EXPR');op=e[0];a=e[1:]
        def ar(n):need(len(a)==n,'ARITY_'+op.upper())
        def node(t,**kw):return {'op':op,'type':t,**kw}
        def seq():return [E(x,env) for x in a]
        def pack(t,es,extra=0):return node(t,args=es,cost=1+sum(x['cost'] for x in es)+extra)
        if op in UINT:
            ar(1);return {'op':'lit','type':op,'value':nat(a[0],(1<<UINT[op])-1),'cost':1}
        if op=='let':
            ar(3);n=name(a[0]);need(n not in env,'SHADOW');v=E(a[1],env);b=E(a[2],{**env,n:v['type']});return node(b['type'],name=n,value=v,body=b,cost=1+v['cost']+b['cost'])
        if op=='if':
            ar(3);c,y,z=seq();need(c['type']=='bool' and y['type']==z['type'],'IF_TYPE');return node(y['type'],args=[c,y,z],cost=1+c['cost']+max(y['cost'],z['cost']))
        if op=='fold':
            ar(5);i,acc=name(a[0]),name(a[1]);need(i!=acc and i not in env and acc not in env,'FOLD_BINDING');n=nat(a[2],MAX_FOLD);v=E(a[3],env);step=E(a[4],{**env,i:'u32',acc:v['type']});need(step['type']==v['type'],'FOLD_TYPE');return node(v['type'],index=i,acc=acc,count=n,init=v,step=step,cost=1+v['cost']+n*step['cost'])
        if op=='vec':
            need(len(a)>=2,'VECTOR_ARITY');t=typ(a[0]);v=vector(t);need(v and len(a)-1==v[1],'VECTOR_LENGTH');es=[E(x,env) for x in a[1:]];need(all(x['type']==v[0] for x in es),'VECTOR_TYPE');return pack(t,es)
        if op in ('get','set'):
            ar(2 if op=='get' else 3);es=seq();v=vector(es[0]['type']);need(v and es[1]['type']=='u32' and (op=='get' or es[2]['type']==v[0]),'INDEX_TYPE');return pack(v[0] if op=='get' else es[0]['type'],es)
        if op=='cast':
            ar(2);t=typ(a[0]);v=E(a[1],env);need(t in UINT and v['type'] in UINT,'CAST_TYPE');return pack(t,[v])
        if op=='call':
            need(len(a)>=1 and type(a[0]) is str and a[0] in fs,'CALL_FORWARD_RECURSIVE_OR_UNKNOWN');f=fs[a[0]];es=[E(x,env) for x in a[1:]];need([x['type'] for x in es]==[p['type'] for p in f['params']],'CALL_TYPE');return node(f['returns'],function=a[0],args=es,cost=1+sum(x['cost'] for x in es)+f['cost'])
        if op in ('not','bnot'):
            ar(1);es=seq();t=es[0]['type'];need(t=='bool' if op=='not' else t in UINT,'UNARY_TYPE');return pack(t,es)
        need(op in BIN,'UNKNOWN_OPERATION');ar(2);es=seq();t,u=[x['type'] for x in es]
        if op in ('and','or'):need(t==u=='bool','BOOL_TYPE');r='bool'
        elif op=='eq':need(t==u,'EQUALITY_TYPE');r='bool'
        elif op=='lt':need(t==u and t in UINT,'ORDER_TYPE');r='bool'
        elif op in ('shl','lshr'):need(t in UINT and u=='u32','SHIFT_TYPE');r=t
        else:need(t==u and t in UINT,'ARITH_TYPE');r=t
        return pack(r,es)
    need(1<=len(ast[4:])<=MAX_FN,'FUNCTION_COUNT')
    for d in ast[4:]:
        n,ps,t,pre,post,body=form(d,'fn',6);n=name(n);need(n not in fs,'FUNCTION_DUPLICATE');t=typ(t);need(type(ps) is list and len(ps)<=8,'PARAM_COUNT');env={};params=[]
        for p in ps:
            need(type(p) is list and len(p)==2,'PARAM');k=name(p[0]);v=typ(p[1]);need(k not in env,'PARAM_DUPLICATE');env[k]=v;params.append({'name':k,'type':v})
        a=E(form(pre,'requires',1)[0],env);b=E(form(body,'body',1)[0],env);c=E(form(post,'ensures',1)[0],{**env,'result':t});need(a['type']==c['type']=='bool' and b['type']==t,'CONTRACT_TYPE');cost=a['cost']+b['cost']+c['cost'];need(cost<=MAX_COST,'STATIC_COST_LIMIT');fs[n]={'name':n,'params':params,'returns':t,'requires':a,'body':b,'ensures':c,'cost':cost}
    need(entry in fs,'ENTRY');ir={'schema':'mosaic.mcct.hlir2.local-ir.v1','profile':PROFILE,'module':mn,'entry':entry,'effects':[],'functions':list(fs.values())};norm=render_ast(ast);return {'source_sha256':digest(raw),'normalized_hlir':norm,'ir':ir,'ir_root':root(ir),'standing':'INFORMATION_ONLY','authority_effect':'NONE'}

def render_ast(x):
    def e(x):return '('+' '.join(e(a) for a in x)+')' if type(x) is list else x
    return '(module '+x[1]+'\n  '+e(x[2])+'\n  '+e(x[3])+'\n'+''.join('  '+e(d)+'\n' for d in x[4:])+')\n'
def render(raw):return parse(raw)['normalized_hlir']

def check_inputs(f,values):
    need(type(values) is dict and set(values)=={p['name'] for p in f['params']},'INPUT_SIGNATURE');need(all(value_ok(p['type'],values[p['name']]) for p in f['params']),'INPUT_TYPE_OR_RANGE')

def execute(raw,values):
    d=parse(raw);fs={f['name']:f for f in d['ir']['functions']};f=fs[d['ir']['entry']];check_inputs(f,values);steps=0
    def ev(e,env):
        nonlocal steps
        steps+=1;need(steps<=MAX_COST,'EXECUTION_BUDGET');op=e['op'];t=e['type']
        if op=='lit':return e['value']
        if op=='var':return env[e['name']]
        if op=='let':return ev(e['body'],{**env,e['name']:ev(e['value'],env)})
        if op=='if':return ev(e['args'][1] if ev(e['args'][0],env) else e['args'][2],env)
        if op=='fold':
            v=ev(e['init'],env)
            for i in range(e['count']):v=ev(e['step'],{**env,e['index']:i,e['acc']:v})
            return v
        a=[ev(x,env) for x in e['args']]
        if op=='call':return call(fs[e['function']],a)
        if op=='vec':return a
        if op in ('get','set'):
            if a[1]>=len(a[0]):raise Outcome('INDEX_RANGE')
            if op=='get':return a[0][a[1]]
            r=list(a[0]);r[a[1]]=a[2];return r
        if op=='eq':return a[0]==a[1]
        if op=='lt':return a[0]<a[1]
        if op=='and':return a[0] and a[1]
        if op=='or':return a[0] or a[1]
        if op=='not':return not a[0]
        m=1<<UINT[t];x=a[0];y=a[1] if len(a)>1 else 0
        if op in ('udiv','urem') and y==0:raise Outcome('DIVISION_BY_ZERO')
        if op in ('shl','lshr') and y>=UINT[t]:raise Outcome('SHIFT_RANGE')
        v={'add':lambda:x+y,'sub':lambda:x-y,'mul':lambda:x*y,'udiv':lambda:x//y,'urem':lambda:x%y,'band':lambda:x&y,'bor':lambda:x|y,'bxor':lambda:x^y,'shl':lambda:x<<y,'lshr':lambda:x>>y,'bnot':lambda:~x,'cast':lambda:x}[op]()
        return v%m
    def call(f,args):
        env={p['name']:v for p,v in zip(f['params'],args)}
        if not ev(f['requires'],env):raise Outcome('PRECONDITION_'+f['name'])
        val=ev(f['body'],env);need(value_ok(f['returns'],val),'INTERNAL_TYPE')
        if not ev(f['ensures'],{**env,'result':val}):raise Outcome('POSTCONDITION_'+f['name'])
        return val
    try:o={'status':'OK','value':call(f,[deepcopy(values[p['name']]) for p in f['params']])}
    except Outcome as ex:o={'status':'REFUSED','reason':str(ex)}
    need(steps<=f['cost'],'STATIC_COST_EXCEEDED');return {'outcome':o,'steps':steps,'static_cost_ceiling':f['cost'],'ir_root':d['ir_root'],'input_root':root(values),'standing':'INFORMATION_ONLY','authority_effect':'NONE'}
def evaluate(raw,values):return execute(raw,values)['outcome']

def composition(raw):
    d=parse(raw);rows=[];calls=[];guards=[]
    def walk(e,path,fn):
        op=e['op']
        if op=='call':calls.append({'caller':fn,'callee':e['function'],'path':path,'argument_types':[a['type'] for a in e['args']],'obligations':['callee_requires','callee_ensures']})
        if op in ('get','set','udiv','urem','shl','lshr'):guards.append({'function':fn,'path':path,'operation':op,'obligation':{'get':'INDEX_RANGE','set':'INDEX_RANGE','udiv':'DIVISION_BY_ZERO','urem':'DIVISION_BY_ZERO','shl':'SHIFT_RANGE','lshr':'SHIFT_RANGE'}[op]})
        for k,v in e.items():
            if type(v) is dict:walk(v,path+'/'+k,fn)
            if k=='args':
                for i,a in enumerate(v):walk(a,path+'/args/'+str(i),fn)
    for f in d['ir']['functions']:
        rows.append({'function':f['name'],'signature':{'params':f['params'],'returns':f['returns']},'requires_root':root(f['requires']),'ensures_root':root(f['ensures']),'body_root':root(f['body']),'static_cost_ceiling':f['cost']})
        for k in ('requires','body','ensures'):walk(f[k],'/'+k,f['name'])
    return {'schema':'mosaic.mcct.hlir2.composition.v1','ir_root':d['ir_root'],'functions':rows,'calls':calls,'dynamic_guards':guards,'memory_model':'FIXED_TYPED_VALUES_NO_ALIAS','standing':'INFORMATION_ONLY','authority_effect':'NONE','discharged':False}
