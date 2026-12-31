"""Reference semantics v1: independent scanner, type judgments, tree interpretation.

The input is source, not compiler IR. This module imports only the standard
library. Bounds belong to the selected profile; host exhaustion is not a
language outcome. This is a proposed normative candidate, not admitted MCIR.
"""
from dataclasses import dataclass
import hashlib
import json

SCALAR='mcct.hlir.u32.pure.v1'
STRUCTURED='mcct.hlir.structured.pure.v1'
ARENA='mcct.hlir.selfhost.arena.v1'
SH2='mcct.hlir.selfhost.arena.sh2.v1'
PROFILES=(SCALAR,STRUCTURED,ARENA,SH2)
ARITH=set('add sub mul udiv urem band bor bxor shl lshr'.split())
BIN=ARITH|{'eq','lt','and','or'}
WIDTHS={'u8':8,'u16':16,'u32':32,'u64':64,'bool':1}
SCALAR_OPS={'add','sub','mul','and','or','xor','not','shl','lshr','udiv','urem'}
STRUCT_RESERVED=set('module entry effects none fn requires ensures body result true false if let fold vec get set cast call not bnot bool u8 u16 u32'.split())|BIN
ARENA_RESERVED=set('module profile entry fuel effects bounded_stream input output arena record fn params locals returns block assign put if while require return call get len cap cast eq lt not bnot and or true false bool u8 u32 u64'.split())|ARITH

class SourceError(ValueError): pass
class InputError(ValueError): pass
class Held(RuntimeError): pass
class Refusal(Exception):
    def __init__(self, reason): self.reason=reason
class Return(Exception):
    def __init__(self, value): self.value=value

def check(condition, reason):
    if not condition: raise SourceError(reason)
def integer_text(s, limit):
    check(isinstance(s,str) and s and s.isascii() and s.isdecimal() and (s=='0' or s[0]!='0') and len(s)<=20,'NATURAL')
    n=int(s); check(n<=limit,'NATURAL_RANGE'); return n

def identifier(s, size, reserved=()):
    check(isinstance(s,str) and 1<=len(s)<=size and 'a'<=s[0]<='z' and all('a'<=c<='z' or '0'<=c<='9' or c=='_' for c in s) and s not in reserved,'IDENTIFIER')
    return s

def tree(raw, structured):
    # Character scanner (no regex tokenizer or compiler parse tree).
    maxbytes,maxtokens,maxdepth=(65536,20000,40) if structured else (131072,40000,80)
    check(type(raw) is bytes and 0<len(raw)<=maxbytes,'SOURCE_LIMIT')
    try: s=raw.decode('ascii')
    except UnicodeDecodeError as e: raise SourceError('ASCII') from e
    # Structured historical parser permits ASCII whitespace, arena only tab/LF/CR/space.
    if not structured: check(all(c in '\t\r\n' or 32<=ord(c)<=126 for c in s),'SOURCE_CHARACTER')
    tokens=[]; pos=0
    while pos<len(s):
        c=s[pos]
        if c.isspace(): pos+=1; continue
        if c==';':
            j=s.find('\n',pos);pos=len(s) if j<0 else j+1;continue
        if c in '()': tokens.append(c);pos+=1
        else:
            j=pos
            while j<len(s) and not s[j].isspace() and s[j] not in '();':j+=1
            t=s[pos:j];pos=j
            if t and '0'<=t[0]<='9':
                integer_text(t,10**(10 if structured else 20)-1)
            else: identifier(t,32 if structured else 48)
            tokens.append(t)
        check(len(tokens)<=maxtokens,'TOKEN_LIMIT')
    pos=0
    def item(depth):
        nonlocal pos
        check(pos<len(tokens),'UNTERMINATED_LIST');t=tokens[pos];pos+=1
        check(t!=')','PAREN')
        if t!='(':return t
        check(depth<maxdepth,'NESTING_LIMIT');a=[]
        while pos<len(tokens) and tokens[pos]!=')':a.append(item(depth+1))
        check(pos<len(tokens),'UNTERMINATED_LIST');pos+=1;return tuple(a)
    a=item(0);check(pos==len(tokens) and isinstance(a,tuple),'TOP_LEVEL');return a

def form(x, name, n=None):
    check(isinstance(x,tuple) and bool(x) and x[0]==name and (n is None or len(x)==n+1),'FORM_'+name);return x[1:]

def vec_type(t):
    if isinstance(t,str) and 'x' in t:
        base,_,length=t.partition('x')
        if base in ('u8','u16','u32','bool') and length.isascii() and length.isdecimal() and not length.startswith('0') and 1<=int(length)<=32:return base,int(length)
    return None

@dataclass
class Function:
    params: tuple
    result: str
    body: tuple
    locals: tuple=()
    pre: object=None
    post: object=None
    cost: int=0

@dataclass
class Program:
    profile:str
    source:bytes
    syntax:object
    name:str
    entry:str
    functions:dict
    regions:dict
    fuel:int=0
    # Only type judgments, not the compiler's IR; expressions are interpreted as source trees.
    types:dict=None
    def identity(self):
        body={'schema':'mcct.reference.syntax.v1','profile':self.profile,'syntax':self.syntax}
        return hashlib.sha256(json.dumps(body,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')).hexdigest()

class Checker:
    def __init__(self, raw, ast, profile):
        self.raw=raw;self.ast=ast;self.profile=profile;self.structured=profile==STRUCTURED
        self.extended=profile==SH2;self.functions={};self.regions={};self.types={};self.nodes=0
        self.numeric=('u8','u16','u32') if self.structured else ('u8','u32','u64')
        self.reserved=STRUCT_RESERVED if self.structured else ARENA_RESERVED
    def name(self,s):return identifier(s,31 if self.structured else 48,self.reserved)
    def typ(self,t):
        check(isinstance(t,str) and (t in (*self.numeric,'bool') or self.structured and vec_type(t)),'TYPE');return t
    def fields(self,rows,maxn):
        check(isinstance(rows,tuple) and len(rows)<=maxn,'FIELD_COUNT');res=[]
        for row in rows:
            check(isinstance(row,tuple) and len(row)==2,'FIELD');res.append((self.name(row[0]),self.typ(row[1])))
        check(len(dict(res))==len(res),'DUPLICATE_BINDING');return tuple(res)
    def bump(self):
        self.nodes+=1;check(self.nodes<=(4096 if self.structured else 20000),'NODE_LIMIT')
    def expr(self,x,env):
        self.bump()
        if isinstance(x,str):
            if x in ('true','false'):return 'bool',1
            check(x in env,'UNBOUND');return env[x],1
        check(isinstance(x,tuple) and x and isinstance(x[0],str),'EXPRESSION');op,*a=x
        def ar(n):check(len(a)==n,'ARITY_'+op)
        def args():return [self.expr(y,env) for y in a]
        def ret(t,c=1):self.types[id(x)]=t;return t,c
        if op in self.numeric:
            ar(1);integer_text(a[0],2**WIDTHS[op]-1);return ret(op)
        if op=='cast':
            ar(2);t=self.typ(a[0]);v,c=self.expr(a[1],env);check(t in self.numeric and v in self.numeric,'CAST_TYPE');return ret(t,1+c)
        if op=='call':
            check(a and isinstance(a[0],str) and a[0] in self.functions,'CALL_ORDER');f=self.functions[a[0]];ts=[self.expr(y,env) for y in a[1:]];check(tuple(t for t,c in ts)==tuple(t for n,t in f.params),'CALL_TYPE');return ret(f.result,1+sum(c for t,c in ts)+f.cost)
        if op in ('not','bnot'):
            ar(1);t,c=self.expr(a[0],env);check(t=='bool' if op=='not' else t in self.numeric,'UNARY_TYPE');return ret(t,1+c)
        if self.structured:
            if op=='let':
                ar(3);n=self.name(a[0]);check(n not in env,'SHADOW');t,c=self.expr(a[1],env);u,d=self.expr(a[2],{**env,n:t});return ret(u,1+c+d)
            if op=='if':
                ar(3);[(t,c),(u,d),(v,e)]=args();check(t=='bool' and u==v,'IF_TYPE');return ret(u,1+c+max(d,e))
            if op=='fold':
                ar(5);i,k=self.name(a[0]),self.name(a[1]);check(i!=k and i not in env and k not in env,'FOLD_BINDING');n=integer_text(a[2],32);t,c=self.expr(a[3],env);u,d=self.expr(a[4],{**env,i:'u32',k:t});check(t==u,'FOLD_TYPE');return ret(t,1+c+n*d)
            if op=='vec':
                check(len(a)>=2,'VEC_ARITY');t=self.typ(a[0]);v=vec_type(t);es=[self.expr(y,env) for y in a[1:]];check(v and len(es)==v[1] and all(t==v[0] for t,c in es),'VECTOR_TYPE');return ret(t,1+sum(c for t,c in es))
            if op in ('get','set'):
                ar(2 if op=='get' else 3);ts=args();t=ts[0][0];v=vec_type(t);check(v and ts[1][0]=='u32' and (op=='get' or ts[2][0]==v[0]),'INDEX_TYPE');return ret(v[0] if op=='get' else t,1+sum(c for t,c in ts))
        else:
            if op in ('len','cap'):
                ar(1);check(isinstance(a[0],str) and a[0] in self.regions and (op=='cap' or a[0]=='input'),'REGION_LENGTH');return ret('u64')
            if op=='get':
                ar(3);r,f,i=a;ty=self.field(r,f);t,c=self.expr(i,env);check(t=='u64','INDEX_TYPE');return ret(ty,1+c)
        check(op in BIN,'UNKNOWN_EXPRESSION');ar(2);[(t,c),(u,d)]=args()
        if op in ('and','or'):check(t==u=='bool','BOOL_TYPE');v='bool'
        elif op=='eq':check(t==u,'EQUALITY_TYPE');v='bool'
        elif op=='lt':check(t==u and t in self.numeric,'ORDER_TYPE');v='bool'
        elif self.structured and op in ('shl','lshr'):check(t in self.numeric and u=='u32','SHIFT_TYPE');v=t
        else:check(t==u and t in self.numeric,'ARITH_TYPE');v=t
        return ret(v,1+c+d)
    def field(self,r,f):
        check(isinstance(r,str) and r in self.regions and isinstance(f,str) and f in self.regions[r][1],'FIELD_LOOKUP');return self.regions[r][1][f]
    def block(self,b,env,ret):
        for s in form(b,'block'):
            self.bump();check(isinstance(s,tuple) and s and isinstance(s[0],str),'STATEMENT');op,*a=s
            def ex(e,t):check(self.expr(e,env)[0]==t,'STATEMENT_TYPE')
            if op=='assign':
                check(len(a)==2 and isinstance(a[0],str) and a[0] in env,'ASSIGN');ex(a[1],env[a[0]])
            elif op=='put':
                check(len(a)==4 and a[0]!='input','WRITE_REGION');t=self.field(a[0],a[1]);ex(a[2],'u64');ex(a[3],t)
            elif op=='if':
                check(len(a)==3,'IF_ARITY');ex(a[0],'bool');self.block(a[1],env,ret);self.block(a[2],env,ret)
            elif op=='while':
                check(len(a)==3 and integer_text(a[0],150000000 if self.extended else 5000000)>0,'LOOP_LIMIT');ex(a[1],'bool');self.block(a[2],env,ret)
            elif op in ('return','require'):
                check(len(a)==1,'STATEMENT_ARITY');ex(a[0],ret if op=='return' else 'bool')
            else:raise SourceError('UNKNOWN_STATEMENT')
    def module(self):
        a=list(form(self.ast,'module'));check(len(a)>=4,'MODULE');mn=self.name(a.pop(0))
        if not self.structured and self.extended:check(a.pop(0)==('profile','sh2'),'PROFILE')
        entry=self.name(form(a.pop(0),'entry',1)[0]);fuel=0
        if self.structured:check(a.pop(0)==('effects','none'),'EFFECTS');check(1<=len(a)<=16,'FUNCTION_COUNT')
        else:
            check(len(a)>=5,'MODULE');fuel=integer_text(form(a.pop(0),'fuel',1)[0],150000000 if self.extended else 5000000);check(fuel>0,'FUEL');check(a.pop(0)==('effects','bounded_stream'),'EFFECTS')
            cap=262144 if self.extended else 65536
            for r in ('input','output'):
                n=integer_text(form(a.pop(0),r,1)[0],cap);check(n>0,'CAPACITY');self.regions[r]=(n,{'byte':'u8'})
        for d in a:
            check(isinstance(d,tuple) and d,'DECLARATION')
            if not self.structured and d[0]=='arena':
                check(not self.functions,'ARENA_ORDER');n,c,f=form(d,'arena',3);n=self.name(n);c=integer_text(c,cap);fields=dict(self.fields(form(f,'record'),16));check(n not in self.regions and c>0 and fields,'ARENA');self.regions[n]=(c,fields);continue
            if self.structured:
                n,p,t,pre,post,b=form(d,'fn',6);n=self.name(n);check(n not in self.functions,'FUNCTION_DUPLICATE');p=self.fields(p,8);t=self.typ(t);env=dict(p);pre=form(pre,'requires',1)[0];post=form(post,'ensures',1)[0];b=form(b,'body',1)[0];x,c=self.expr(pre,env);y,e=self.expr(b,env);z,h=self.expr(post,{**env,'result':t});check(x==z=='bool' and y==t,'CONTRACT_TYPE');check(c+e+h<=100000,'STATIC_COST_LIMIT');self.functions[n]=Function(p,t,b,pre=pre,post=post,cost=c+e+h)
            else:
                n,p,l,t,b=form(d,'fn',5);n=self.name(n);check(n not in self.functions and len(self.functions)<(96 if self.extended else 48),'FUNCTION_COUNT_OR_DUPLICATE');p=self.fields(form(p,'params'),6);l=self.fields(form(l,'locals'),64);t=self.typ(form(t,'returns',1)[0]);env=dict(p+l);check(len(env)==len(p)+len(l),'DUPLICATE_LOCAL');self.block(b,env,t);stmts=form(b,'block');check(stmts and stmts[-1][0]=='return','FINAL_RETURN');self.functions[n]=Function(p,t,b,l)
        check(entry in self.functions,'ENTRY')
        if not self.structured:
            f=self.functions[entry];check(not f.params and f.result=='u64','ENTRY_SIGNATURE');check(sum(n*len(fs) for n,fs in self.regions.values())<=(600000 if self.extended else 131072),'CELL_LIMIT')
        return Program(self.profile,self.raw,self.ast,mn,entry,self.functions,self.regions,fuel,self.types)

def scalar_parse(raw):
    check(type(raw) is bytes and 0<len(raw)<=16384,'SOURCE_LIMIT')
    try:s=raw.decode('ascii')
    except UnicodeDecodeError as e:raise SourceError('ASCII') from e
    check(all(c in '\r\n\t' or 32<=ord(c)<=126 for c in s) and '\r' not in s.replace('\r\n',''),'SOURCE_CHARACTER')
    ls=[line.strip() for line in s.splitlines() if line.strip() and not line.lstrip().startswith('#')];check(4<=len(ls)<=28,'LINE_COUNT')
    check(ls[0].startswith('computation '),'HEADER');name=identifier(ls[0][12:],32);check(ls[1:3]==['profile '+SCALAR,'effects NONE'],'PROFILE')
    bindings={};ins=[];instructions=[];lets=False
    for line in ls[3:-1]:
        if line.startswith('input '):
            check(not lets and line.endswith(': u32'),'INPUT_ORDER');n=identifier(line[6:-5],32);check(len(ins)<2,'INPUT_COUNT');args=();op='input';ins.append(n)
        else:
            lets=True;check(line.startswith('let ') and ': u32 = ' in line,'LET');n,exp=line[4:].split(': u32 = ',1);n=identifier(n,32);op,sep,arg=exp.partition('(');check(sep and exp.endswith(')') and '(' not in arg and ')' not in arg[:-1],'CALL');arg=arg[:-1]
            if op=='const':args=(integer_text(arg,2**32-1),)
            else:
                check(op in SCALAR_OPS,'OPERATION');args=tuple(x.strip() for x in arg.split(','));check(len(args)==(1 if op=='not' else 2) and all(x in bindings for x in args),'OPERAND')
        check(n not in bindings,'DUPLICATE_NODE');bindings[n]=(op,args);instructions.append((n,op,args))
    check(ls[-1].startswith('return '),'RETURN');out=identifier(ls[-1][7:],32);check(out in bindings and len(instructions)<=24,'OUTPUT');live={out};todo=[out]
    while todo:
        x=todo.pop();op,args=bindings[x]
        if op not in ('input','const'):
            for y in args:
                if y not in live:live.add(y);todo.append(y)
    check(all(op=='input' or n in live for n,op,args in instructions),'UNREACHABLE_COMPUTATION')
    return Program(SCALAR,raw,(name,tuple(ins),tuple(instructions),out),name,out,{},{} )

def parse(raw,profile=None):
    if profile==SCALAR or profile is None and any(line.lstrip().startswith(b'computation ') for line in raw.splitlines() if not line.lstrip().startswith(b'#')):return scalar_parse(raw)
    if profile not in (None,STRUCTURED,ARENA,SH2):raise SourceError('UNKNOWN_PROFILE')
    if profile is None:
        # Explicit profile detection from S-expression header, after comment removal.
        try:
            a=tree(raw,True)
        except SourceError:
            a=tree(raw,False)
        p=SH2 if len(a)>2 and a[2]==('profile','sh2') else STRUCTURED if ('effects','none') in a[:5] else ARENA
        a=tree(raw,p==STRUCTURED)
    else:p=profile;a=tree(raw,p==STRUCTURED)
    return Checker(raw,a,p).module()

def value_valid(t,v):
    q=vec_type(t)
    if q:return type(v) is list and len(v)==q[1] and all(value_valid(q[0],x) for x in v)
    if t=='bool':return type(v) is bool
    return type(v) is int and 0<=v<2**WIDTHS[t]

def arithmetic(op,t,x,y=None):
    if op=='eq':return x==y
    if op=='lt':return x<y
    if op=='not':return not x
    if op=='and':return bool(x and y)
    if op=='or':return bool(x or y)
    w=WIDTHS[t];m=1<<w
    if op in ('udiv','urem') and y==0:raise Refusal('DIVISION_BY_ZERO')
    if op in ('shl','lshr') and y>=w:raise Refusal('SHIFT_RANGE')
    if op=='cast':v=x
    elif op=='bnot':v=~x
    elif op=='add':v=x+y
    elif op=='sub':v=x-y
    elif op=='mul':v=x*y
    elif op=='udiv':v=x//y
    elif op=='urem':v=x%y
    elif op=='band':v=x&y
    elif op=='bor':v=x|y
    elif op=='bxor':v=x^y
    elif op=='shl':v=x<<y
    elif op=='lshr':v=x>>y
    else:raise AssertionError(op)
    return v%m

class Machine:
    def __init__(self,p,data,step_budget):
        self.p=p;self.data=data;self.fuel=p.fuel;self.visits=0;self.step_budget=step_budget;self.memory={};self.struct=p.profile==STRUCTURED
        if not self.struct:
            # Sparse zero-default fields: no host allocation proportional to declared capacity.
            self.memory={r:{f:{} for f in fs} for r,(n,fs) in p.regions.items()}
    def visit(self):
        self.visits+=1
        if self.visits>self.step_budget:raise Held('REFERENCE_EXECUTION_BUDGET')
    def tick(self):
        self.visit()
        if self.fuel==0:raise Refusal('FUEL')
        self.fuel-=1
    def bound(self,r,i):
        if i>=(len(self.data) if r=='input' else self.p.regions[r][0]):raise Refusal('BOUNDS')
    def ev(self,x,env):
        self.visit()
        if isinstance(x,str):return x=='true' if x in ('true','false') else env[x]
        op,*a=x;t=self.p.types[id(x)]
        if op in WIDTHS:return int(a[0])
        if op=='cast':return arithmetic(op,t,self.ev(a[1],env))
        if op=='call':return self.call(a[0],[self.ev(y,env) for y in a[1:]])
        if self.struct:
            if op=='let':return self.ev(a[2],{**env,a[0]:self.ev(a[1],env)})
            if op=='if':return self.ev(a[1] if self.ev(a[0],env) else a[2],env)
            if op=='fold':
                v=self.ev(a[3],env)
                for i in range(int(a[2])):v=self.ev(a[4],{**env,a[0]:i,a[1]:v})
                return v
            if op=='vec':return tuple(self.ev(y,env) for y in a[1:])
            if op in ('get','set'):
                vals=[self.ev(y,env) for y in a];v,i=vals[:2]
                if i>=len(v):raise Refusal('INDEX_RANGE')
                return v[i] if op=='get' else v[:i]+(vals[2],)+v[i+1:]
        else:
            if op=='len':return len(self.data)
            if op=='cap':return self.p.regions[a[0]][0]
            if op=='get':
                r,f,i=a;i=self.ev(i,env);self.bound(r,i);return self.data[i] if r=='input' else self.memory[r][f].get(i,False if t=='bool' else 0)
        vals=[self.ev(y,env) for y in a];return arithmetic(op,t,*vals)
    def block(self,b,env):
        for op,*a in b[1:]:
            self.tick()
            if op=='assign':env[a[0]]=self.ev(a[1],env)
            elif op=='put':
                r,f,i,v=a;i=self.ev(i,env);self.bound(r,i);self.memory[r][f][i]=self.ev(v,env)
            elif op=='if':self.block(a[1] if self.ev(a[0],env) else a[2],env)
            elif op=='while':
                count=0
                while True:
                    self.tick()
                    if not self.ev(a[1],env):break
                    if count==int(a[0]):raise Refusal('LOOP_LIMIT')
                    count+=1;self.block(a[2],env)
            elif op=='require':
                if not self.ev(a[0],env):raise Refusal('ASSERTION')
            elif op=='return':raise Return(self.ev(a[0],env))
            else:raise AssertionError(op)
    def call(self,n,vals):
        f=self.p.functions[n];env={k:False if t=='bool' else 0 for k,t in f.locals};env.update(zip((k for k,t in f.params),vals))
        if self.struct:
            if not self.ev(f.pre,env):raise Refusal('PRECONDITION_'+n)
            v=self.ev(f.body,env)
            if not self.ev(f.post,{**env,'result':v}):raise Refusal('POSTCONDITION_'+n)
            return v
        try:self.block(f.body,env)
        except Return as r:return r.value
        raise AssertionError('FALLTHROUGH')

STATUS={'INPUT_LIMIT':2,'BOUNDS':4,'DIVISION_BY_ZERO':6,'SHIFT_RANGE':7,'FUEL':8,'LOOP_LIMIT':9,'ASSERTION':10,'OUTPUT_LENGTH':11}
def run(p,inputs,*,step_budget=20_000_000):
    if type(step_budget) is not int or step_budget<1:raise InputError('REFERENCE_BUDGET')
    if p.profile==SCALAR:
        _,names,ns,out=p.syntax
        if type(inputs) is not dict or set(inputs)!=set(names) or not all(value_valid('u32',v) for v in inputs.values()):raise InputError('INPUT_SIGNATURE_OR_RANGE')
        env={}
        try:
            for n,op,a in ns:
                if op=='input':env[n]=inputs[n]
                elif op=='const':env[n]=a[0]
                else:env[n]=arithmetic({'and':'band','or':'bor','xor':'bxor','not':'bnot'}.get(op,op),'u32',*(env[x] for x in a))
            return {'status':'DEFINED','value':env[out]}
        except Refusal as e:return {'status':'UNDEFINED','reason':e.reason}
    if p.profile==STRUCTURED:
        f=p.functions[p.entry]
        if type(inputs) is not dict or set(inputs)!={n for n,t in f.params} or not all(value_valid(t,inputs[n]) for n,t in f.params):raise InputError('INPUT_SIGNATURE_OR_RANGE')
        m=Machine(p,None,step_budget)
        try:
            v=m.call(p.entry,[tuple(inputs[n]) if vec_type(t) else inputs[n] for n,t in f.params]);return {'status':'OK','value':list(v) if isinstance(v,tuple) else v}
        except Refusal as e:return {'status':'REFUSED','reason':e.reason}
    if type(inputs) is not bytes:raise InputError('INPUT_BYTES')
    if len(inputs)>p.regions['input'][0]:return {'status':2,'output':b'','fuel_used':0}
    m=Machine(p,inputs,step_budget)
    try:
        n=m.call(p.entry,[])
        if n>p.regions['output'][0]:raise Refusal('OUTPUT_LENGTH')
        return {'status':0,'output':bytes(m.memory['output']['byte'].get(i,0) for i in range(n)),'fuel_used':p.fuel-m.fuel}
    except Refusal as e:return {'status':STATUS[e.reason],'output':b'','fuel_used':p.fuel-m.fuel}
