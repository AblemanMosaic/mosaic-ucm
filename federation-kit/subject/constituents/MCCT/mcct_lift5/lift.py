"""Closed, ASCII C11 fragment. Independent of Clang's AST witness.
Only pure ULL functions, immutable locals, acyclic prior calls and expressions.
"""
import re
MASK=(1<<64)-1
class Outside(ValueError): pass

def need(ok,msg):
    if not ok: raise Outside(msg)
TOKEN=re.compile(r'\s+|//[^\n]*|/\*[\s\S]*?\*/|(?:0|[1-9][0-9]*)ULL\b|[a-z][a-z0-9_]*|\+\+|--|<<=|>>=|\+=|-=|\*=|&=|\|=|\^=|<<|>>|<=|>=|==|!=|&&|\|\||[(){};,?:~!+*\-&|^<>=]')
KEYS=set('unsigned long return if else while for do switch goto break continue int void char short signed float double const static extern typedef struct union enum sizeof volatile register auto default case inline restrict _bool'.split())
PREC={o:i for i,ops in enumerate([['||'],['&&'],['|'],['^'],['&'],['==','!='],['<','>','<=','>='],['<<','>>'],['+','-'],['*']],1) for o in ops}
ARITH={'+':'add','-':'sub','*':'mul','&':'band','|':'bor','^':'bxor','<<':'shl','>>':'lshr'}

def tokens(raw):
    need(type(raw) is bytes and 0<len(raw)<=8192,'SOURCE_SIZE')
    try:s=raw.decode('ascii')
    except UnicodeDecodeError:raise Outside('SOURCE_ASCII')
    need(all(c in '\t\n' or 32<=ord(c)<=126 for c in s) and '\\' not in s and '??' not in s,'SOURCE_CHARACTER')
    out=[];p=0
    while p<len(s):
        m=TOKEN.match(s,p);need(m is not None,'UNSUPPORTED_TOKEN_AT_'+str(p));t=m[0];p=m.end()
        if t.isspace() or t.startswith(('//','/*')):continue
        need(t not in ('++','--','<<=','>>=','+=','-=','*=','&=','|=','^='),'MUTATING_OPERATOR_OUTSIDE_PROFILE')
        out.append(t)
    need(len(out)<=2048,'TOKEN_BUDGET');return out

class Parser:
    def __init__(self,raw): self.t=tokens(raw);self.i=0;self.fns={};self.nodes=0
    def peek(self):return self.t[self.i] if self.i<len(self.t) else ''
    def take(self,x=None):
        t=self.peek();need(t and (x is None or x==t),'EXPECTED_'+str(x));self.i+=1;return t
    def ident(self):
        t=self.take();need(re.fullmatch(r'[a-z][a-z0-9_]{0,30}',t) is not None and t not in KEYS,'IDENTIFIER');return t
    def ull(self):
        for t in ('unsigned','long','long'):self.take(t)
    def atom(self,env,depth):
        need(depth<=20,'EXPRESSION_DEPTH');self.nodes+=1;need(self.nodes<=256,'EXPRESSION_BUDGET')
        t=self.peek()
        if t in ('~','!','-','+'):
            self.take();a=self.atom(env,depth+1);need(t=='!' or a[0]=='u','SIGNED_ARITHMETIC_OUTSIDE_PROFILE');return ('b' if t=='!' else 'u',('un',t,a))
        if t=='(':
            self.take();a=self.expr(env,0,depth+1);self.take(')');return a
        if t.endswith('ULL'):
            self.take();v=int(t[:-3]);need(v<=MASK,'LITERAL_RANGE');return ('u',('lit',v))
        n=self.ident()
        if self.peek()=='(':
            need(n not in env and n in self.fns,'ONLY_PRIOR_PURE_FUNCTION_CALLS');self.take('(');args=[]
            if self.peek()!=')':
                while True:
                    args.append(self.expr(env,0,depth+1))
                    if self.peek()!=',':break
                    self.take(',')
            self.take(')');need(len(args)==len(self.fns[n][0]),'CALL_ARITY');return ('u',('call',n,tuple(args)))
        need(n in env,'UNBOUND_NAME');return ('u',('var',n))
    def expr(self,env,minimum=0,depth=0):
        a=self.atom(env,depth)
        while self.peek() in PREC and PREC[self.peek()]>=minimum:
            op=self.take();b=self.expr(env,PREC[op]+1,depth+1)
            need(op not in ARITH or a[0]=='u' and b[0]=='u','SIGNED_ARITHMETIC_OUTSIDE_PROFILE')
            a=('u' if op in ARITH else 'b',('bin',op,a,b));self.nodes+=1;need(self.nodes<=256,'EXPRESSION_BUDGET')
        if minimum==0 and self.peek()=='?':
            self.take();yes=self.expr(env,0,depth+1);self.take(':');no=self.expr(env,0,depth+1);a=('u' if 'u' in (yes[0],no[0]) else 'b',('if',a,yes,no))
        return a
    def run(self):
        while self.peek():
            self.ull();n=self.ident();need(n not in self.fns and n!='main','FUNCTION_COLLISION');self.take('(');args=[]
            if self.peek()=='void':self.take()
            else:
                while True:
                    self.ull();args.append(self.ident())
                    if self.peek()!=',':break
                    self.take(',')
            self.take(')');need(len(args)<=4 and len(set(args))==len(args),'PARAMETERS');self.take('{');env=set(args);locals=[]
            while self.peek()=='unsigned':
                self.ull();name=self.ident();need(name not in env,'LOCAL_COLLISION');self.take('=');v=self.expr(env);self.take(';');locals.append((name,v));env.add(name);need(len(locals)<=12,'LOCAL_LIMIT')
            self.take('return');body=self.expr(env);self.take(';');self.take('}');self.fns[n]=(tuple(args),tuple(locals),body);need(len(self.fns)<=8,'FUNCTION_LIMIT')
        need('kernel' in self.fns,'KERNEL_REQUIRED');return self.fns

def as_u(e,env):
    v=emit(e,env);return v if e[0]=='u' else f'(if {v} (u64 1) (u64 0))'
def as_b(e,env):
    v=emit(e,env);return v if e[0]=='b' else f'(not (eq {v} (u64 0)))'
def emit(e,env):
    typ,node=e;op,*a=node
    if op=='lit':return f'(u64 {a[0]})'
    if op=='var':return env[a[0]]
    if op=='call':return '(call lifted f'+a[0]+''.join(' '+as_u(x,env) for x in a[1])+')'
    if op=='if':
        c,y,n=a;cv=as_b(c,env);convert=as_u if typ=='u' else as_b;return f'(if {cv} {convert(y,env)} {convert(n,env)})'
    if op=='un':
        o,x=a
        if o=='!':return f'(not {as_b(x,env)})'
        u=as_u(x,env)
        if o=='+':return u
        return f'(sub (u64 0) {u})' if o=='-' else f'(bxor {u} (u64 {MASK}))'
    o,x,y=a
    if o in ('&&','||'):return f'({"and" if o=="&&" else "or"} {as_b(x,env)} {as_b(y,env)})'
    l,r=as_u(x,env),as_u(y,env)
    if o in ARITH:return f'({ARITH[o]} {l} {r})'
    # Avoid duplicated or reordered source computations for <=/>= beyond pure-domain equivalence.
    if o=='==':return f'(eq {l} {r})'
    if o=='!=':return f'(not (eq {l} {r}))'
    if o=='<':return f'(lt {l} {r})'
    if o=='>':return f'(lt {r} {l})'
    if o=='<=':return f'(not (lt {r} {l}))'
    if o=='>=':return f'(not (lt {l} {r}))'
    raise AssertionError(o)

def lift(raw):
    fs=Parser(raw).run();parts=['(module lifted (effects input) (imports) (exports main)']
    for name,(args,locals,body) in fs.items():
        env={n:'p'+str(i) for i,n in enumerate(args)};decl=[]
        for i,(n,x) in enumerate(locals):
            val=as_u(x,env);nm='v'+str(i);decl.append((nm,val));env[n]=nm
        b=as_u(body,env)
        for nm,val in reversed(decl):b=f'(let {nm} {val} {b})'
        parts.append(f' (fn f{name} (params'+''.join(f' (p{i} u64)' for i in range(len(args)))+f') (returns u64) (body {b}))')
    # Entry marshaling intentionally separate from the pure function theorem.
    arity=len(fs['kernel'][0]);parts.append(' (fn readword (params (offset u64)) (returns u64) (body (fold i acc (u64 8) (u64 0) (bor acc (shl (input_byte (add offset i)) (mul i (u64 8)))))))')
    parts.append(f' (fn main (params) (returns u64) (body (require (eq (input_len) (u64 {arity*8})) (call lifted fkernel'+''.join(f' (call lifted readword (u64 {8*i}))' for i in range(arity))+'))))\n)\n')
    return ('\n'.join(parts).encode('ascii'),arity)

def config(arity):return {'entry':['lifted','main'],'limits':dict(fuel=1000000,heap_cells=0,allocations=0,call_depth=32,loop_limit=8,input_max=arity*8)}


def decompose(raw):
    """Local structural proposal; no independent admission or canonical IR claim."""
    fs=Parser(raw).run()
    def calls(x):
        _,(op,*args)=x
        if op in ('lit','var'):return set()
        if op=='call':return {args[0]}|set().union(*(calls(a) for a in args[1]))
        if op=='un':return calls(args[1])
        if op=='bin':return calls(args[1])|calls(args[2])
        return set().union(*(calls(a) for a in args))
    return {'schema':'mcct.legacy.c.ull64.decomposition.v1','entry':'kernel','effects':'none','source_type':'unsigned long long (64 bits, CHAR_BIT=8)','boolean_type':'C int, restricted to 0/1','functions':[{'name':name,'parameters':[{'name':n,'type':'u64'} for n in params],'locals':[{'name':n,'type':'u64','initializer':x} for n,x in locs],'return':body,'direct_dependencies':sorted(calls(body)|set().union(*(calls(x) for n,x in locs)))} for name,(params,locs,body) in fs.items()],'standing':'INFORMATION_ONLY','authority_effect':'NONE'}
