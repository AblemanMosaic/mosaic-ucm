"""Actual MLIR parser + canonicalize/CSE; local restricted translator, not upstream conversion.
All arithmetic eager but totalized; preserve first undefined reason in i64 envelope.
"""
from mcct_common import need,digest
OPS={'add':'addi','sub':'subi','mul':'muli','and':'andi','or':'ori','xor':'xori','shl':'shli','lshr':'shrui','udiv':'divui','urem':'remui'}
LL={'addi':'add','subi':'sub','muli':'mul','andi':'and','ori':'or','xori':'xor','shli':'shl','shrui':'lshr','divui':'udiv','remui':'urem','shrsi':'ashr','divsi':'sdiv','remsi':'srem'}
SMT={'add':'bvadd','sub':'bvsub','mul':'bvmul','and':'bvand','or':'bvor','xor':'bvxor','shl':'bvshl','lshr':'bvlshr','udiv':'bvudiv','urem':'bvurem','ashr':'bvashr'}
PRED=('eq','ne','slt','sle','sgt','sge','ult','ule','ugt','uge')
PSMT={'slt':'bvslt','sle':'bvsle','sgt':'bvsgt','sge':'bvsge','ult':'bvult','ule':'bvule','ugt':'bvugt','uge':'bvuge','eq':'=','ne':'distinct'}
def bv(x,w):return f'(_ bv{x%(1<<w)} {w})'
def emit(rows):
    from mcct_d.hlir import check_profile
    text=['module {']
    for name,g in rows:
        check_profile(name,g);out=[f'  func.func @{name}('+', '.join(f'%p{i}: i32' for i in range(len(g['inputs'])))+') -> i64 {'];env={};seq=0
        def add(s):
            nonlocal seq
            v=f'%v{seq}';seq+=1;out.append(f'    {v} = {s}');return v
        def c(n,w):return add(f'arith.constant {n} : i{w}')
        z=c(0,64);reason=z
        for n in g['nodes']:
            op=n['op'];a=[env[i] for i in n.get('args',[])];k=n['id']
            if op=='input':v=f'%p{g["inputs"].index(n["name"])}'
            elif op=='const':v=c(n['value'],32)
            elif op=='not':v=add(f'arith.xori {a[0]}, {c(-1,32)} : i32')
            else:
                if op in ('shl','lshr','udiv','urem'):
                    shift=op in ('shl','lshr');valid=add(f'arith.cmpi {"ult" if shift else "ne"}, {a[1]}, {c(32 if shift else 0,32)} : i32');safe=add(f'arith.select {valid}, {a[1]}, {c(0 if shift else 1,32)} : i32');new=add(f'arith.select {valid}, {z}, {c(-1 if shift else -2,64)} : i64');first=add(f'arith.cmpi eq, {reason}, {z} : i64');reason=add(f'arith.select {first}, {new}, {reason} : i64');a[1]=safe
                v=add(f'arith.{OPS[op]} {a[0]}, {a[1]} : i32')
            env[k]=v
        value=add(f'arith.extui {env[g["output"]]} : i32 to i64');ok=add(f'arith.cmpi eq, {reason}, {z} : i64');res=add(f'arith.select {ok}, {value}, {reason} : i64');out.extend([f'    return {res} : i64','  }']);text.extend(out)
    return '\n'.join(text+['}',''])

def source_query(g):
    from mcct_e.proof import OP
    lines=[];env={};reason=bv(0,64)
    for i,n in enumerate(g['nodes']):
        op=n['op'];v='s'+str(i);a=[env[k] for k in n.get('args',[])];expr='p'+str(g['inputs'].index(n['name'])) if op=='input' else bv(n['value'],32) if op=='const' else '('+OP[op]+' '+' '.join(a)+')';lines.append(f'(define-fun {v} () (_ BitVec 32) {expr})');env[n['id']]=v
        if op in ('shl','lshr','udiv','urem'):
            shift=op in ('shl','lshr');good=f'(bvult {a[1]} {bv(32,32)})' if shift else f'(distinct {a[1]} {bv(0,32)})';r='r'+str(i);lines.append(f'(define-fun {r} () (_ BitVec 64) (ite (= {reason} {bv(0,64)}) (ite {good} {bv(0,64)} {bv(-1 if shift else -2,64)}) {reason}))');reason=r
    lines.append(f'(define-fun expected () (_ BitVec 64) (ite (= {reason} {bv(0,64)}) ((_ zero_extend 32) {env[g["output"]]}) {reason}))');return lines

def translate(module,rows):
    from jaxlib.mlir import ir
    gs=dict(rows);irlines=['; MCCT J restricted post-pass MLIR projection','source_filename = "mcct-j-mlir"'];proofs={};counts={}
    def width(v):
        t=str(v.type);need(t in ('i1','i32','i64'),'MLIR_TYPE');return int(t[1:])
    def attrs(o):return {k:str(o.operation.attributes[k]) for k in o.operation.attributes}
    for f in module.body.operations:
        need(f.operation.name=='func.func' and len(f.regions)==1 and len(f.regions[0].blocks)==1,'MLIR_FUNCTION');name=ir.StringAttr(f.operation.attributes['sym_name']).value;need(name in gs and name not in proofs,'MLIR_SYMBOL');g=gs[name];b=f.regions[0].blocks[0];need(len(b.arguments)==len(g['inputs']) and all(width(v)==32 for v in b.arguments),'MLIR_SIGNATURE');env={v:(f'%p{i}',f'p{i}') for i,v in enumerate(b.arguments)};ls=[f'define i64 @{name}('+', '.join(f'i32 %p{i}' for i in range(len(b.arguments)))+') {','entry:'];ss=['(set-logic QF_BV)','(set-option :timeout 2500)']+[f'(declare-fun p{i} () (_ BitVec 32))' for i in range(len(b.arguments))];bad=[];n=0;ret=None
        for o in b.operations:
            op=o.operation.name;at=attrs(o);a=list(o.operands);t=[width(v) for v in a];lv=[env[v][0] for v in a];sv=[env[v][1] for v in a]
            if op=='func.return':
                need(not at and t==[64] and ret is None,'MLIR_RETURN');ls.append(f'  ret i64 {lv[0]}');ret=sv[0];continue
            need(ret is None and len(o.results)==1,'MLIR_RESULT');v=o.results[0];w=width(v);nv='m'+str(n);n+=1;counts[op]=counts.get(op,0)+1
            if op=='arith.constant':
                need(set(at)=={'value'} and not a,'MLIR_CONST');val=ir.IntegerAttr(o.operation.attributes['value']).value;env[v]=(str(val),bv(val,w));continue
            if op=='arith.cmpi':
                need(set(at)=={'predicate'} and len(a)==2 and t[0]==t[1] and w==1,'MLIR_CMP');pred=PRED[ir.IntegerAttr(o.operation.attributes['predicate']).value];ll=f'icmp {pred} i{t[0]} {lv[0]}, {lv[1]}';s=f'(ite ({PSMT[pred]} {sv[0]} {sv[1]}) {bv(1,1)} {bv(0,1)})'
            elif op=='arith.select':
                need(not at and t==[1,w,w],'MLIR_SELECT');ll=f'select i1 {lv[0]}, i{w} {lv[1]}, i{w} {lv[2]}';s=f'(ite (= {sv[0]} {bv(1,1)}) {sv[1]} {sv[2]})'
            elif op in ('arith.extui','arith.extsi','arith.trunci'):
                need(not at and len(t)==1,'MLIR_CAST');old=t[0];cast={'arith.extui':'zext','arith.extsi':'sext','arith.trunci':'trunc'}[op];need((old<w) if cast!='trunc' else (old>w),'MLIR_CAST_WIDTH');ll=f'{cast} i{old} {lv[0]} to i{w}';s=f'((_ {"zero_extend" if cast=="zext" else "sign_extend"} {w-old}) {sv[0]})' if cast!='trunc' else f'((_ extract {w-1} 0) {sv[0]})'
            else:
                opname=op.removeprefix('arith.');need(op.startswith('arith.') and opname in LL and LL[opname] in SMT and t==[w,w],'MLIR_OPCODE:'+op);need(not at or at=={'overflowFlags':'#arith.overflow<none>'},'MLIR_FLAGS:'+str(at));p=LL[opname];ll=f'{p} i{w} {lv[0]}, {lv[1]}';s=f'({SMT[p]} {sv[0]} {sv[1]})'
                if p in ('shl','lshr','ashr'):bad.append(f'(bvuge {sv[1]} {bv(w,w)})')
                if p in ('udiv','urem'):bad.append(f'(= {sv[1]} {bv(0,w)})')
            ls.append(f'  %{nv} = {ll}');ss.append(f'(define-fun {nv} () (_ BitVec {w}) {s})');env[v]=('%'+nv,nv)
        need(ret is not None,'MLIR_RETURN_MISSING');ls.append('}');irlines.extend(ls);ss+=source_query(g);ss+=['(assert (or '+ ' '.join(bad+[f'(distinct {ret} expected)'])+'))' if bad else f'(assert (distinct {ret} expected))','(check-sat)'];proofs[name]='\n'.join(ss)+'\n'
    need(set(proofs)==set(gs),'MLIR_MODULE_COVERAGE');return '\n'.join(irlines)+'\n',proofs,counts

def compile_mlir(rows):
    from jax._src.interpreters import mlir
    from jaxlib.mlir import ir,passmanager
    src=emit(rows)
    with mlir.make_ir_context():
        m=ir.Module.parse(src);need(m.operation.verify(),'MLIR_VERIFY_BEFORE');before=str(m);pm=passmanager.PassManager.parse('builtin.module(canonicalize,cse)');pm.run(m.operation);need(m.operation.verify(),'MLIR_VERIFY_AFTER');after=str(m);ll,queries,counts=translate(m,rows)
        try:passmanager.PassManager.parse('builtin.module(convert-arith-to-llvm,convert-func-to-llvm,reconcile-unrealized-casts)');conv='AVAILABLE_NOT_EXECUTED'
        except Exception:conv='HELD_PASSES_UNREGISTERED'
    return {'source':src,'before':before,'after':after,'llvm':ll,'queries':queries,'counts':counts,'upstream_conversion':conv}
