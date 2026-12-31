"""Reverse slice recovery from bytes, not emitter metadata. Acyclic only.
The input arity and ABI are externally declared hypotheses; source names are absent.
"""
from mcct_common import digest
BR={'beq','bne','bltu','bgeu'}
MAX_PATHS=128; MAX_TERMS=12000
OPS={'add':'bvadd','sub':'bvsub','mul':'bvmul','xor':'bvxor','or':'bvor','and':'bvand','sll':'bvshl','srl':'bvlshr','divu':'bvudiv','remu':'bvurem','addi':'bvadd','xori':'bvxor','andi':'bvand','slli':'bvshl','srli':'bvlshr'}
class Held(ValueError):pass

def lift(code,profile,arity):
    from mcct_g.machine import instructions
    from mcct_g.lower import PROFILES
    if profile not in PROFILES or type(arity)!=int or not 0<=arity<=2:raise Held('ABI_HYPOTHESIS_REQUIRED')
    x,m,_,_=PROFILES[profile];rows=instructions(code,x,m)
    edges=[];gaps=[]
    for r in rows:
        pc,op,a=r['offset'],r['op'],r['args'];targets=[] if op=='jalr' else ([pc+a[2]] if op=='beq' and a[0]==a[1] else [pc+4,pc+a[2]] if op in BR else [pc+4]);edges.append({'offset':pc,'targets':sorted(set(targets))})
    reach=set();stack=[0];cyclic=False
    while stack:
        pc=stack.pop()
        if pc in reach:continue
        if pc<0 or pc%4 or pc>=len(code):gaps.append('CONTROL_FLOW_OUTSIDE_REGION');continue
        reach.add(pc)
        for n in edges[pc//4]['targets']:
            if n<=pc:cyclic=True
            stack.append(n)
    body={'schema':'mosaic.mcct.i.byte-lift.v1','code_sha256':digest(code),'profile':profile,'arity_hypothesis':arity,'xlen':x,'instruction_rows':rows,'cfg':edges,'reachable_offsets':sorted(reach),'standing':'INFORMATION_ONLY','authority_effect':'NONE','nonclaims':['NO_SOURCE_INTENT_RECOVERY','NO_MCIR_ADMISSION','NO_EXTERNAL_ISA_PROOF','NO_GENERAL_DECOMPILATION']}
    if cyclic or gaps:return {**body,'status':'HELD_CFG_ONLY','gaps':sorted(set(gaps+(['LOOP_INVARIANT_UNESTABLISHED'] if cyclic else [])))}
    terms=[];memo={}
    def term(op,w,args=(),value=None):
        key=(op,w,tuple(args),value)
        if key in memo:return memo[key]
        if len(terms)>=MAX_TERMS:raise Held('SYMBOLIC_TERM_BUDGET')
        n='v'+str(len(terms));t={'id':n,'op':op,'width':w,'args':list(args)}
        if value is not None:t['value']=value
        terms.append(t);memo[key]=n;return n
    def con(w,v):return term('const',w,value=v%(1<<w) if w else int(bool(v)))
    def isconst(v):return terms[int(v[1:])]['op']=='const'
    def val(v):return terms[int(v[1:])]['value']
    def bop(op,a,b):
        if a==b:return con(0,op in ('eq','uge'))
        if isconst(a) and isconst(b):return con(0,{'eq':val(a)==val(b),'ne':val(a)!=val(b),'ult':val(a)<val(b),'uge':val(a)>=val(b)}[op])
        return term(op,0,[a,b])
    def neg(a):return con(0,not val(a)) if isconst(a) else term('boolnot',0,[a])
    def both(a,b):
        if isconst(a):return b if val(a) else a
        if isconst(b):return a if val(b) else b
        return term('booland',0,[a,b])
    reg=[term('initial',x,value=i) if i else con(x,0) for i in range(32)]
    for i in range(arity):
        v=term('input',32,value=i);reg[10+i]=term('sext',64,[v]) if x==64 else v
    paths=[];pending=[(0,reg,con(0,1),[])];steps=0
    try:
        while pending:
            pc,reg,pred,path=pending.pop()
            if isconst(pred) and not val(pred):continue
            if len(paths)+len(pending)>=MAX_PATHS or steps>MAX_TERMS:raise Held('PATH_BUDGET')
            steps+=1;r=rows[pc//4];op,a=r['op'],r['args'];trace=path+[pc]
            if op=='jalr':
                ret=reg[10] if x==64 else term('concat',64,[reg[11],reg[10]])
                paths.append({'predicate':pred,'return_u64':ret,'offsets':trace});continue
            if op in BR:
                b=bop({'beq':'eq','bne':'ne','bltu':'ult','bgeu':'uge'}[op],reg[a[0]],reg[a[1]])
                pending.append((pc+4,reg.copy(),both(pred,neg(b)),trace));pending.append((pc+a[2],reg.copy(),both(pred,b),trace));continue
            reg=reg.copy();d=a[0]
            if op=='lui':
                v=a[1]<<12;v=v-2**32 if v>=2**31 else v;res=con(x,v)
            elif op in ('addi','andi','xori','slli','srli'):
                res=reg[a[1]] if op=='addi' and a[2]==0 else term(OPS[op],x,[reg[a[1]],con(x,a[2])])
            else:
                rhs=reg[a[2]]
                if op in ('sll','srl'):rhs=term('bvand',x,[rhs,con(x,x-1)])
                res=term(OPS[op],x,[reg[a[1]],rhs])
            reg[d]=res;pending.append((pc+4,reg,pred,trace))
        if not paths:raise Held('NO_RETURN_PATH')
    except Held as e:return {**body,'status':'HELD_CFG_ONLY','gaps':[str(e)]}
    return {**body,'status':'LIFTED_ACYCLIC','terms':terms,'return_paths':paths,'gaps':['SOURCE_NAMES_AND_INTENT_NOT_RECOVERED','ABI_ARITY_EXTERNALLY_DECLARED']}

def smt(l):
    if l['status']!='LIFTED_ACYCLIC':raise Held(l['status'])
    bv=lambda v,w:f'(_ bv{v} {w})';x=l['xlen'];lines=[f'(declare-fun i{i} () (_ BitVec 32))' for i in range(l['arity_hypothesis'])]+[f'(declare-fun r{i} () (_ BitVec {x}))' for i in range(1,32)]
    for t in l['terms']:
        op,w,a,v=t['op'],t['width'],t['args'],t.get('value');typ=f'(_ BitVec {w})' if w else 'Bool'
        if op=='const':rhs=bv(v,w) if w else 'true' if v else 'false'
        elif op in ('input','initial'):rhs=('i' if op=='input' else 'r')+str(v)
        elif op=='sext':rhs=f'((_ sign_extend 32) {a[0]})'
        else:rhs='('+{'eq':'=','ne':'distinct','ult':'bvult','uge':'bvuge','boolnot':'not','booland':'and'}.get(op,op)+' '+' '.join(a)+')'
        lines.append(f'(define-fun {t["id"]} () {typ} {rhs})')
    return '\n'.join(lines)+'\n'

def evaluate_lift(l,values,seed):
    """Evaluate recovered SSA terms, independently of instruction execution."""
    if l['status']!='LIFTED_ACYCLIC':raise Held(l['status'])
    e={};x=l['xlen'];mask=(1<<x)-1
    for t in l['terms']:
        op,w,vs,v=t['op'],t['width'],[e[k] for k in t['args']],t.get('value');a=vs[0] if vs else 0;b=vs[1] if len(vs)>1 else 0
        if op=='const':r=v
        elif op=='input':r=values[v]
        elif op=='initial':r=0x100000 if v==1 else 0x400000 if v==2 else (0x9e3779b9*(v+1)+seed*0x123456789)&mask
        elif op=='sext':r=a-2**32 if a>=2**31 else a
        elif op=='concat':r=(a<<32)|b
        elif op=='eq':r=a==b
        elif op=='ne':r=a!=b
        elif op=='ult':r=a<b
        elif op=='uge':r=a>=b
        elif op=='boolnot':r=not a
        elif op=='booland':r=a and b
        elif op=='bvadd':r=a+b
        elif op=='bvsub':r=a-b
        elif op=='bvmul':r=a*b
        elif op=='bvand':r=a&b
        elif op=='bvor':r=a|b
        elif op=='bvxor':r=a^b
        elif op=='bvshl':r=(a<<b) if b<w else 0
        elif op=='bvlshr':r=(a>>b) if b<w else 0
        elif op=='bvudiv':r=a//b if b else (1<<w)-1
        elif op=='bvurem':r=a%b if b else a
        else:raise Held('UNKNOWN_TERM')
        e[t['id']]=r% (1<<w) if w else bool(r)
    paths=[e[p['return_u64']] for p in l['return_paths'] if e[p['predicate']]]
    if len(paths)!=1:raise Held('PATH_COVERAGE')
    return paths[0]
