"""Independent translation validation: Clang typed C AST vs parsed HLIR source.
The theorem concerns value and definedness of the pure kernel, not resource bounds,
transport, compiler correctness, or arbitrary C. Z3 is a solver witness, not a certificate checker.
"""
import json, subprocess, re
from dataclasses import dataclass
from mcct_general2.source_oracle import read_module, check_sources
from .lift import config
MASK=(1<<64)-1
ULL='unsigned long long'
class Hold(ValueError):pass

def need(v,msg):
    if not v:raise Hold(msg)

def clang_ast(path):
    p=subprocess.run(['clang','--target=x86_64-unknown-linux-gnu','-std=c11','-fno-builtin','-pedantic-errors','-Werror','-fsyntax-only','-Xclang','-ast-dump=json',str(path)],capture_output=True,timeout=20)
    need(p.returncode==0,'CLANG_AST_FAILURE:'+p.stderr.decode('utf8','replace')[:500]);return json.loads(p.stdout)

@dataclass(frozen=True)
class Pair:
    v:object
    d:object

class SMT:
    def __init__(self):self.lines=[];self.n=0
    def num(self,x):return f'(_ bv{x&MASK} 64)'
    def yes(self):return 'true'
    def all(self,*ds):return 'true' if not ds else ds[0] if len(ds)==1 else '(and '+' '.join(ds)+')'
    def truth(self,x):return f'(distinct {x} {self.num(0)})'
    def neg(self,x):return f'(not {x})'
    def ite(self,c,x,y):return f'(ite {c} {x} {y})'
    def boolword(self,b):return self.ite(b,self.num(1),self.num(0))
    def bind(self,v,d):
        self.n+=1;need(self.n<=8192,'SYMBOLIC_EXPANSION_HELD');n=self.n;vn=f'v{n}';dn=f'd{n}';self.lines.extend([f'(define-fun {vn} () (_ BitVec 64) {v})',f'(define-fun {dn} () Bool {d})']);return Pair(vn,dn)
    def op(self,o,x,y):
        if o in ('==','!=','<','>','<=','>='):
            op={"==":"=","!=":"distinct","<":"bvult",">":"bvugt","<=":"bvule",">=":"bvuge"}[o];return self.boolword(f'({op} {x} {y})')
        op={"+":"bvadd","-":"bvsub","*":"bvmul","&":"bvand","|":"bvor","^":"bvxor","<<":"bvshl",">>":"bvlshr"}[o];return f'({op} {x} {y})'
    def shift_ok(self,y):return f'(bvult {y} {self.num(64)})'

class Concrete:
    def __init__(self):self.n=0
    def num(self,x):return x&MASK
    def yes(self):return True
    def all(self,*ds):return all(ds)
    def truth(self,x):return x!=0
    def neg(self,x):return not x
    def ite(self,c,x,y):return x if c else y
    def boolword(self,b):return int(b)
    def bind(self,v,d):
        self.n+=1;need(self.n<=8192,'CONCRETE_EXPANSION_HELD');return Pair(v,d)
    def op(self,o,x,y):
        if o=='+':return (x+y)&MASK
        if o=='-':return (x-y)&MASK
        if o=='*':return (x*y)&MASK
        if o=='&':return x&y
        if o=='|':return x|y
        if o=='^':return x^y
        if o=='<<':return (x<<y)&MASK if y<64 else 0
        if o=='>>':return x>>y if y<64 else 0
        return int({'==':x==y,'!=':x!=y,'<':x<y,'>':x>y,'<=':x<=y,'>=':x>=y}[o])
    def shift_ok(self,y):return y<64

def literal(A,x):return Pair(A.num(x),A.yes())
def strict(A,o,x,y):
    d=A.all(x.d,y.d,A.shift_ok(y.v)) if o in ('<<','>>') else A.all(x.d,y.d)
    return A.bind(A.op(o,x.v,y.v),d)
def branch(A,c,y,n):
    t=A.truth(c.v);return A.bind(A.ite(t,y.v,n.v),A.all(c.d,A.ite(t,y.d,n.d)))
def logic(A,o,x,y):
    # Source && and || (and corresponding HLIR control) evaluate rhs conditionally.
    b=A.bind(A.boolword(A.truth(y.v)),y.d)
    return branch(A,x,b,literal(A,0)) if o=='&&' else branch(A,x,literal(A,1),b)

def c_functions(ast):
    fs={}
    for n in ast['inner']:
        if n['kind']=='TypedefDecl' and n.get('isImplicit'):continue
        need(n['kind']=='FunctionDecl' and n['name'] not in fs,'C_TOP_LEVEL_OUTSIDE_PROFILE')
        ch=n['inner'];ps,body=ch[:-1],ch[-1];need(body['kind']=='CompoundStmt' and all(p['kind']=='ParmVarDecl' and p['type']['qualType']==ULL for p in ps),'C_SIGNATURE')
        need(n['type']['qualType'].startswith(ULL+' ('),'C_RETURN');fs[n['name']]=(ps,body)
    need('kernel' in fs,'C_KERNEL');return fs

def c_eval(fs,A,args):
    def call(name,vals,active):
        need(name in fs and name not in active,'C_CALL_CYCLE_OR_UNRESOLVED');ps,body=fs[name];need(len(ps)==len(vals),'C_CALL_ARITY')
        # Incoming argument definedness is carried once at call entry, not at each use.
        env={p['id']:Pair(x.v,A.yes()) for p,x in zip(ps,vals)};ds=[x.d for x in vals];stmts=body['inner'];need(stmts and stmts[-1]['kind']=='ReturnStmt','C_RETURN_STMT')
        for stmt in stmts[:-1]:
            need(stmt['kind']=='DeclStmt' and len(stmt['inner'])==1,'C_LOCAL_STMT');v=stmt['inner'][0];need(v['kind']=='VarDecl' and v['type']['qualType']==ULL and len(v['inner'])==1,'C_LOCAL_DECL');x=ev(v['inner'][0],env,active+(name,));ds.append(x.d);env[v['id']]=Pair(x.v,A.yes())
        ret=stmts[-1];need(len(ret['inner'])==1,'C_RETURN_SHAPE');r=ev(ret['inner'][0],env,active+(name,));return A.bind(r.v,A.all(*ds,r.d))
    def ev(n,env,active):
        k=n['kind'];t=n.get('type',{}).get('qualType');ch=n.get('inner',[]);need(t in (ULL,'int'),'C_TYPE_OUTSIDE_PROFILE:'+str(t))
        if k=='IntegerLiteral':need(t==ULL,'C_LITERAL_TYPE');return literal(A,int(n['value']))
        if k=='DeclRefExpr':return env[n['referencedDecl']['id']]
        if k in ('ParenExpr','ImplicitCastExpr'):
            need(len(ch)==1,'C_CAST_SHAPE')
            if k=='ImplicitCastExpr':need(n['castKind']=='LValueToRValue' or n['castKind']=='IntegralCast' and t==ULL and ch[0]['type']['qualType']=='int','C_CAST_OUTSIDE_PROFILE')
            return ev(ch[0],env,active)
        if k=='CallExpr':
            target=ch[0];need(target['kind']=='ImplicitCastExpr' and target['castKind']=='FunctionToPointerDecay','C_DIRECT_CALL');ref=target['inner'][0];need(ref['kind']=='DeclRefExpr','C_DIRECT_TARGET');return call(ref['referencedDecl']['name'],[ev(x,env,active) for x in ch[1:]],active)
        if k=='ConditionalOperator':return branch(A,*(ev(x,env,active) for x in ch))
        if k=='UnaryOperator':
            o=n['opcode'];x=ev(ch[0],env,active);need(o in ('!','~','-','+'),'C_UNARY')
            if o=='!':return A.bind(A.boolword(A.neg(A.truth(x.v))),x.d)
            need(t==ULL,'C_SIGNED_UNARY');return x if o=='+' else strict(A,'-',literal(A,0),x) if o=='-' else strict(A,'^',x,literal(A,MASK))
        if k=='BinaryOperator':
            o=n['opcode'];x,y=[ev(q,env,active) for q in ch];need(o in ('+','-','*','&','|','^','<<','>>','<','>','<=','>=','==','!=','&&','||'),'C_BINARY')
            if o in ('&&','||'):return logic(A,o,x,y)
            if o in ('+','-','*','&','|','^','<<','>>'):need(t==ULL and all(q['type']['qualType']==ULL for q in ch),'C_SIGNED_BINARY')
            return strict(A,o,x,y)
        raise Hold('C_AST_OUTSIDE_PROFILE:'+k)
    return call('kernel',[Pair(x,A.yes()) for x in args],())

# The target encoder consumes the independently parsed emitted source, not lift's AST.
# All supported target scalar operations are interpreted as 64-bit words; bools 0/1.
def h_eval(raw,A,args):
    m=read_module(raw);fs={x[1]:x for x in m[5:]}
    def call(n,vals,active):
        need(n not in active and n in fs,'HLIR_PROOF_CALL');fn=fs[n];ps=fn[2][1:];need(len(ps)==len(vals),'HLIR_PROOF_ARITY');env={p[0]:Pair(v.v,A.yes()) for p,v in zip(ps,vals)};r=ev(fn[4][1],env,active+(n,));return A.bind(r.v,A.all(*(v.d for v in vals),r.d))
    def ev(x,env,active):
        if isinstance(x,str):return literal(A,int(x=='true')) if x in ('true','false') else env[x]
        op,*ch=x
        if op=='u64':return literal(A,int(ch[0]))
        if op=='let':
            nm,val,body=ch;a=ev(val,env,active);r=ev(body,{**env,nm:Pair(a.v,A.yes())},active);return A.bind(r.v,A.all(a.d,r.d))
        if op=='call':need(ch[0]=='lifted','HLIR_PROOF_MODULE');return call(ch[1],[ev(q,env,active) for q in ch[2:]],active)
        if op=='if':return branch(A,*(ev(q,env,active) for q in ch))
        if op=='not':
            a=ev(ch[0],env,active);return A.bind(A.boolword(A.neg(A.truth(a.v))),a.d)
        a,b=[ev(q,env,active) for q in ch]
        if op=='and' or op=='or':return logic(A,'&&' if op=='and' else '||',a,b)
        ops={'add':'+','sub':'-','mul':'*','band':'&','bor':'|','bxor':'^','shl':'<<','lshr':'>>','eq':'==','lt':'<'};need(op in ops,'HLIR_PROOF_OPCODE');return strict(A,ops[op],a,b)
    return call('fkernel',[Pair(x,A.yes()) for x in args],())

def query(ast,raw,arity):
    check_sources([raw],config(arity));fs=c_functions(ast);need(len(fs['kernel'][0])==arity,'KERNEL_ARITY')
    m=read_module(raw);need(m[1]=='lifted','TARGET_MODULE');kernels=[x for x in m[5:] if x[1]=='fkernel'];need(len(kernels)==1 and kernels[0][3]==['returns','u64'] and len(kernels[0][2][1:])==arity and all(x[1]=='u64' for x in kernels[0][2][1:]),'TARGET_KERNEL_SIGNATURE')
    A=SMT();names=[f'i{i}' for i in range(arity)];c=c_eval(fs,A,names);h=h_eval(raw,A,names)
    return '\n'.join(['(set-logic QF_BV)','(set-option :timeout 10000)','(set-option :produce-models true)']+[f'(declare-fun {n} () (_ BitVec 64))' for n in names]+A.lines+[f'(assert (or (distinct {c.d} {h.d}) (and {c.d} {h.d} (distinct {c.v} {h.v}))))','(check-sat)'])+'\n'

def expected(ast,inputs):
    v=c_eval(c_functions(ast),Concrete(),inputs)
    return {'status':'COMPUTED','value':v.v} if v.d else {'status':'C_UNDEFINED_BEHAVIOR','reason':'SHIFT_COUNT_OUT_OF_RANGE'}

def counterexample(z,q,ast,raw,arity):
    """Reproduce a SAT witness from the solver model without executing either program."""
    if arity:
        names=[f'i{i}' for i in range(arity)];model=z.run(q+'(get-value ('+' '.join(names)+'))\n')
        pairs=re.findall(r'\(\s*(i\d+)\s+(#x[0-9a-fA-F]+|#b[01]+|\(_ bv\d+ 64\))\s*\)',model)
        def value(s):return int(s[2:],16) if s.startswith('#x') else int(s[2:],2) if s.startswith('#b') else int(re.search(r'bv(\d+)',s)[1])
        vals={k:value(v) for k,v in pairs};need(model.splitlines()[0]=='sat' and set(vals)==set(names),'MODEL_UNAVAILABLE');inputs=[vals[n] for n in names]
    else:model='sat\n';inputs=[]
    source=expected(ast,inputs);target=h_eval(raw,Concrete(),inputs);defined=source['status']=='COMPUTED'
    kind='DEFINEDNESS_DIVERGENCE' if defined!=target.d else 'DEFINED_VALUE_DIVERGENCE' if defined and source['value']!=target.v else 'COUNTEREXAMPLE_NOT_REPRODUCED'
    need(kind!='COUNTEREXAMPLE_NOT_REPRODUCED','MODEL_DIVERGENCE_NOT_REPRODUCED')
    return {'classification':kind,'inputs':inputs,'source':source,'target':{'status':'COMPUTED','value':target.v} if target.d else {'status':'REFUSED','reason':'SHIFT_RANGE'},'raw_model':model}
