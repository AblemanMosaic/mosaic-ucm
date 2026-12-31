"""Compare recovered machine return relation with independently encoded source outcome."""
from .lift import smt
from mcct_common import digest
OP={'add':'bvadd','sub':'bvsub','mul':'bvmul','and':'bvand','or':'bvor','xor':'bvxor','not':'bvnot','shl':'bvshl','lshr':'bvlshr','udiv':'bvudiv','urem':'bvurem'}
def bv(v,w):return f'(_ bv{v} {w})'
def query(l,g,timeout=750):
    from mcct.model import validate
    validate(g)
    if g['width']!=32 or len(g['inputs'])!=l['arity_hypothesis']:raise ValueError('SIGNATURE')
    lines=['(set-logic QF_BV)',f'(set-option :timeout {timeout})',smt(l)];env={};reason=bv(0,2)
    for i,n in enumerate(g['nodes']):
        op=n['op'];v='src'+str(i);a=[env[k] for k in n.get('args',[])];rhs='i'+str(g['inputs'].index(n['name'])) if op=='input' else bv(n['value'],32) if op=='const' else '('+OP[op]+' '+' '.join(a)+')'
        lines.append(f'(define-fun {v} () (_ BitVec 32) {rhs})');env[n['id']]=v
        if op in ('shl','lshr','udiv','urem'):
            bad=f'(bvuge {a[1]} {bv(32,32)})' if op in ('shl','lshr') else f'(= {a[1]} {bv(0,32)})';r='reason'+str(i);lines.append(f'(define-fun {r} () (_ BitVec 2) (ite (= {reason} {bv(0,2)}) (ite {bad} {bv(1 if op in ("shl","lshr") else 2,2)} {bv(0,2)}) {reason}))');reason=r
    lines.append(f'(define-fun expected () (_ BitVec 64) (ite (= {reason} {bv(1,2)}) {bv(2**64-1,64)} (ite (= {reason} {bv(2,2)}) {bv(2**64-2,64)} ((_ zero_extend 32) {env[g["output"]]}))))')
    paths=l['return_paths'];coverage='(or '+' '.join(p['predicate'] for p in paths)+')' if len(paths)>1 else paths[0]['predicate'];bad=[f'(and {p["predicate"]} (distinct {p["return_u64"]} expected))' for p in paths]
    lines+=['(assert (or (not '+coverage+') '+' '.join(bad)+'))','(check-sat)'];return '\n'.join(lines)+'\n'

def prove(l,g,solver):
    if l['status']!='LIFTED_ACYCLIC':return None,{'status':'HELD_CFG_ONLY','gaps':l['gaps']}
    q=query(l,g);raw=solver.run(q).strip();status={'unsat':'UNSAT_ENCODED_RETURN_DIVERGENCE','sat':'SAT_ENCODED_DIVERGENCE','unknown':'HELD_SOLVER_UNKNOWN'}.get(raw,'HELD_SOLVER_UNEXPECTED')
    return q,{'status':status,'solver_raw':raw,'query_sha256':digest(q.encode()),'nonclaims':['NO_PROOF_CERTIFICATE','NO_FORMAL_ISA_TRANSLATION_PROOF','NO_ORIGINAL_INTENT','NO_ADMISSION']}
