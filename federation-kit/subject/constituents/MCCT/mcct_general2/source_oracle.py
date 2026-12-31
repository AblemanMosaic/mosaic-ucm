"""Independent source reader, static judgments, linker and direct evaluation.
No compiler/IR parser, lowering, runtime or checked tree is imported. Candidate
semantics, not organizational independence or a proof of correctness.
"""
from dataclasses import dataclass

class Rejected(ValueError): pass

def assert_source(ok, reason):
    if not ok: raise Rejected(reason)

def read_module(source):
    assert_source(type(source) is bytes and 0 < len(source) <= 65536, 'source size')
    assert_source(all(c in (9,10,13) or 32 <= c <= 126 for c in source), 'source character')
    tokens=[]; buf=bytearray(); comment=False
    def flush():
        if buf: tokens.append(buf.decode('ascii'));buf.clear()
    for c in source:
        if comment:
            if c==10:comment=False
            continue
        if c==59:flush();comment=True
        elif c in (9,10,13,32):flush()
        elif c in (40,41):flush();tokens.append(chr(c))
        else:buf.append(c)
    flush();assert_source(0<len(tokens)<=16000,'token bound')
    cursor=0
    def read(depth):
        nonlocal cursor
        assert_source(cursor<len(tokens),'unterminated')
        t=tokens[cursor];cursor+=1
        assert_source(t!=')','unexpected close')
        if t!='(':return t
        assert_source(depth<48,'nesting')
        result=[]
        while cursor<len(tokens) and tokens[cursor]!=')':result.append(read(depth+1))
        assert_source(cursor<len(tokens),'missing close');cursor+=1
        return result
    result=read(0);assert_source(cursor==len(tokens) and isinstance(result,list),'top level');return result

def ident(s):
    assert_source(type(s) is str and 0<len(s)<=32 and 'a'<=s[0]<='z' and all('a'<=c<='z' or '0'<=c<='9' or c=='_' for c in s),'identifier');return s

def payload(x,tag,n=None):
    assert_source(isinstance(x,list) and len(x)>0 and x[0]==tag and (n is None or len(x)==n+1),'form '+tag);return x[1:]

def natural(s):
    assert_source(type(s) is str and 1<=len(s)<=20 and all('0'<=c<='9' for c in s) and (len(s)==1 or s[0]!='0'),'natural');v=int(s);assert_source(v<2**64,'range');return v

def record_fields(t):
    if type(t) is str and t.startswith('rec_') and 1<=len(t)-4<=8 and all(c in 'ubr' for c in t[4:]):return tuple(dict(u='u64',b='bool',r='ref')[c] for c in t[4:])
    return None

@dataclass
class Func:
    args: tuple
    returns: str
    body: object

@dataclass
class Mod:
    name: str
    effect: str
    imports: dict
    exports: set
    funcs: dict

LIMITS={'fuel':(1,100000000),'heap_cells':(0,262144),'allocations':(0,4096),'call_depth':(1,128),'loop_limit':(0,131072),'input_max':(0,131072)}

def check_sources(sources,config,version=2):
    assert_source(version in (1,2),'version')
    ranks={'none':0,'input':1};
    if version==2:ranks['input_output']=2
    def type_name(t):
        assert_source(type(t) is str and (t in ('u64','bool','ref') or version==2 and record_fields(t) is not None),'type');return t
    def effects(x):
        e=payload(x,'effects',1)[0];assert_source(type(e) is str and e in ranks,'effect');return e
    def parse_mod(s):
        a=payload(read_module(s),'module');assert_source(len(a)>=5,'module fields')
        n=ident(a[0]);e=effects(a[1]);im={};fns={}
        for row in payload(a[2],'imports'):
            m,f,p,r,ef=payload(row,'import',5);key=(ident(m),ident(f));ie=effects(ef)
            assert_source(key[0]!=n and key not in im and ranks[ie]<=ranks[e],'import declaration')
            im[key]=(tuple(type_name(t) for t in payload(p,'params')),type_name(payload(r,'returns',1)[0]),ie)
        ex=[ident(x) for x in payload(a[3],'exports')];assert_source(len(set(ex))==len(ex),'exports')
        for fn in a[4:]:
            nm,p,r,b=payload(fn,'fn',4);nm=ident(nm);assert_source(nm not in fns,'function duplicate');args=[]
            for pair in payload(p,'params'):
                assert_source(type(pair) is list and len(pair)==2,'param');x,t=pair;args.append((ident(x),type_name(t)))
            assert_source(len(args)<=16 and len({x for x,t in args})==len(args) and not {'true','false'}&{x for x,t in args},'param binding')
            fns[nm]=Func(tuple(args),type_name(payload(r,'returns',1)[0]),payload(b,'body',1)[0])
        assert_source(1<=len(fns)<=128 and len(im)<=128 and set(ex)<=set(fns),'module limits')
        return Mod(n,e,im,set(ex),fns)
    assert_source(isinstance(sources,(tuple,list)) and 1<=len(sources)<=32,'module count');mods={}
    for raw in sources:
        m=parse_mod(raw);assert_source(m.name not in mods,'duplicate module');mods[m.name]=m
    assert_source(sum(len(m.funcs) for m in mods.values())<=512,'function count')
    def sig(m,f):
        assert_source(f in m.funcs,'missing local function');v=m.funcs[f];return tuple(t for x,t in v.args),v.returns,m.effect
    for m in mods.values():
        for (other,f),s in m.imports.items():
            assert_source(other in mods and f in mods[other].exports and sig(mods[other],f)==s,'link signature')
        def judge(x,scope):
            if type(x) is str:
                if x in ('true','false'):return 'bool'
                assert_source(x in scope,'unbound');return scope[x]
            assert_source(type(x) is list and x and type(x[0]) is str,'expression');op,*a=x
            def count(n):assert_source(len(a)==n,'arity '+op)
            def j(y):return judge(y,scope)
            def typed(y,t):assert_source(j(y)==t,'type '+op)
            def binder(y):
                z=ident(y);assert_source(z not in scope and z not in ('true','false'),'binding');return z
            if op=='u64':count(1);natural(a[0]);return 'u64'
            if op=='let':count(3);z=binder(a[0]);return judge(a[2],{**scope,z:j(a[1])})
            if op=='if':count(3);typed(a[0],'bool');t=j(a[1]);typed(a[2],t);return t
            if op=='require':count(2);typed(a[0],'bool');return j(a[1])
            if op=='fold':
                count(5);i,z=binder(a[0]),binder(a[1]);assert_source(i!=z,'fold binding');typed(a[2],'u64');t=j(a[3]);assert_source(judge(a[4],{**scope,i:'u64',z:t})==t,'fold body');return t
            if op=='while' and version==2:
                count(4);z=binder(a[0]);t=j(a[1]);ext={**scope,z:t};assert_source(judge(a[2],ext)=='bool' and judge(a[3],ext)==t,'while body');return t
            if op=='record' and version==2:
                assert_source(bool(a),'record type');t=type_name(a[0]);fs=record_fields(t);assert_source(fs is not None and len(fs)==len(a)-1,'record arity')
                for y,u in zip(a[1:],fs):typed(y,u)
                return t
            if op=='field' and version==2:
                count(2);i=natural(a[0]);fs=record_fields(j(a[1]));assert_source(fs is not None and i<len(fs),'field');return fs[i]
            if op=='call':
                assert_source(len(a)>=2,'call');other,f=ident(a[0]),ident(a[1]);key=(other,f)
                assert_source(other==m.name or key in m.imports,'undeclared call');p,r,_=sig(m,f) if other==m.name else m.imports[key]
                assert_source(len(a)-2==len(p),'call arity')
                for y,t in zip(a[2:],p):typed(y,t)
                return r
            if op=='eq':
                count(2);t=j(a[0]);assert_source(record_fields(t) is None,'record eq');typed(a[1],t);return 'bool'
            signatures={**{o:(('u64','u64'),'u64') for o in ('add','sub','mul','band','bor','bxor','shl','lshr')},'lt':(('u64','u64'),'bool'),'and':(('bool','bool'),'bool'),'or':(('bool','bool'),'bool'),'not':(('bool',),'bool'),'alloc':(('u64',),'ref'),'length':(('ref',),'u64'),'load':(('ref','u64'),'u64'),'store':(('ref','u64','u64'),'u64'),'input_len':((),'u64'),'input_byte':(('u64',),'u64')}
            assert_source(op in signatures,'unknown expression');ps,t=signatures[op];count(len(ps))
            if op.startswith('input_'):assert_source(ranks[m.effect]>=1,'input effect')
            for y,u in zip(a,ps):typed(y,u)
            return t
        for f in m.funcs.values():assert_source(judge(f.body,dict(f.args))==f.returns,'return type')
    assert_source(type(config) is dict and set(config) in ({'entry','limits'},{'entry','limits','resource_envelope'}),'config');lim=config['limits'];entry=config['entry']
    caps=LIMITS
    if 'resource_envelope' in config:
        assert_source(version==2 and config['resource_envelope']=='mcct.general.resources.journal.v1','resource envelope')
        caps={'fuel':(1,1000000000),'heap_cells':(0,5000000),'allocations':(0,131072),'call_depth':(1,128),'loop_limit':(0,524288),'input_max':(0,524288)}
    assert_source(type(lim) is dict and set(lim)==set(LIMITS),'limits')
    for k,(lo,hi) in caps.items():assert_source(type(lim[k]) is int and lo<=lim[k]<=hi,'limit '+k)
    assert_source(type(entry) is list and len(entry)==2,'entry');m,f=map(ident,entry);assert_source(m in mods and f in mods[m].exports,'entry export');p,r,e=sig(mods[m],f);assert_source(not p and (r=='u64' or version==2 and r=='rec_ru' and e=='input_output'),'entry signature')
    return mods,tuple(entry),dict(lim)

class Halt(Exception):
    def __init__(self,status,reason):self.result={'status':status,'reason':reason}

@dataclass(eq=False)
class Ref:
    data: list

@dataclass(eq=False)
class Record:
    values: tuple

def execute(program,raw):
    mods,entry,limits=program;fuel=limits['fuel'];active=0;cells=allocs=0
    if type(raw) is not bytes or len(raw)>limits['input_max']:return {'status':'INPUT_REFUSED','reason':'INPUT_LIMIT'}
    def refuse(reason):raise Halt('REFUSED',reason)
    def hold(reason):raise Halt('RESOURCE_HELD',reason)
    def reserve(n):
        nonlocal cells,allocs
        if cells+n>limits['heap_cells']:hold('HEAP_CELLS')
        if allocs==limits['allocations']:hold('ALLOCATIONS')
        cells+=n;allocs+=1
    def call(m,f,args):
        nonlocal active
        if active==limits['call_depth']:hold('CALL_DEPTH')
        active+=1;fn=mods[m].funcs[f]
        try:return eval_expr(fn.body,dict(zip((x for x,t in fn.args),args)))
        finally:active-=1
    def eval_expr(x,env):
        nonlocal fuel
        if fuel==0:hold('FUEL')
        fuel-=1
        if isinstance(x,str):
            if x=='true':return True
            if x=='false':return False
            return env[x]
        op=x[0];a=x[1:]
        if op=='u64':return int(a[0])
        if op=='let':return eval_expr(a[2],{**env,a[0]:eval_expr(a[1],env)})
        if op=='if':return eval_expr(a[1] if eval_expr(a[0],env) else a[2],env)
        if op=='require':
            if not eval_expr(a[0],env):refuse('REQUIRE')
            return eval_expr(a[1],env)
        if op=='fold':
            count=eval_expr(a[2],env)
            if count>limits['loop_limit']:hold('LOOP_LIMIT')
            val=eval_expr(a[3],env)
            for i in range(count):val=eval_expr(a[4],{**env,a[0]:i,a[1]:val})
            return val
        if op=='while':
            val=eval_expr(a[1],env);i=0
            while True:
                ext={**env,a[0]:val}
                if not eval_expr(a[2],ext):return val
                if i>=limits['loop_limit']:hold('LOOP_LIMIT')
                val=eval_expr(a[3],ext);i+=1
        if op=='and':return bool(eval_expr(a[0],env) and eval_expr(a[1],env))
        if op=='or':return bool(eval_expr(a[0],env) or eval_expr(a[1],env))
        if op=='call':return call(a[0],a[1],[eval_expr(y,env) for y in a[2:]])
        if op=='record':
            vals=tuple(eval_expr(y,env) for y in a[1:]);reserve(len(vals));return Record(vals)
        if op=='field':return eval_expr(a[1],env).values[int(a[0])]
        v=[eval_expr(y,env) for y in a]
        if op=='alloc':reserve(v[0]);return Ref([0]*v[0])
        if op=='length':return len(v[0].data)
        if op in ('load','store'):
            r,i=v[:2]
            if i>=len(r.data):refuse('BOUNDS')
            if op=='load':return r.data[i]
            r.data[i]=v[2];return v[2]
        if op=='input_len':return len(raw)
        if op=='input_byte':
            if v[0]>=len(raw):refuse('INPUT_BOUNDS')
            return raw[v[0]]
        if op=='not':return not v[0]
        l,r=v
        if op=='eq':return l==r
        if op=='lt':return l<r
        if op=='add':return (l+r)%2**64
        if op=='sub':return (l-r)%2**64
        if op=='mul':return (l*r)%2**64
        if op=='band':return l&r
        if op=='bor':return l|r
        if op=='bxor':return l^r
        if r>=64:refuse('SHIFT_RANGE')
        if op=='shl':return (l<<r)%2**64
        if op=='lshr':return l>>r
        raise AssertionError(op)
    try:
        ans=call(*entry,[])
        if isinstance(ans,Record):
            ref,n=ans.values
            if n>len(ref.data):refuse('OUTPUT_BOUNDS')
            if any(x>255 for x in ref.data[:n]):refuse('OUTPUT_BYTE')
            return {'status':'COMPUTED','output_hex':bytes(ref.data[:n]).hex()}
        return {'status':'COMPUTED','value':ans}
    except Halt as h:return h.result
    except (MemoryError,RecursionError):return {'status':'ENVIRONMENT_FAILURE','reason':'HOST_RESOURCE'}
