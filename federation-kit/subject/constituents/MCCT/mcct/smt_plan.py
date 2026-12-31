"""A proposed QF_BV translation for external review, not a verified proof checker."""
from .model import validate,need,root,BOUNDARY,integer
import hashlib

def plan(a,b,timeout_ms):
    validate(a);validate(b);need(a['width']==b['width'] and a['inputs']==b['inputs'],'SIGNATURE_MISMATCH');need(integer(timeout_ms) and 1<=timeout_ms<=60000,'SOLVER_BUDGET')
    w=a['width'];sort=f'(_ BitVec {w})';lines=['; MCCT B-r001 candidate counterexample query; unqualified translator','(set-logic QF_BV)'];sym={n:f'i_{j}' for j,n in enumerate(a['inputs'])}
    for s in sym.values():lines.append(f'(declare-fun {s} () {sort})')
    bv=lambda v:f'(_ bv{v} {w})';mapping={'add':'bvadd','sub':'bvsub','mul':'bvmul','and':'bvand','or':'bvor','xor':'bvxor','not':'bvnot','shl':'bvshl','lshr':'bvlshr','udiv':'bvudiv','urem':'bvurem'}
    def emit(g,p):
        env={};reason='#b00'
        for j,n in enumerate(g['nodes']):
            op=n['op'];s=f'{p}_{j}';args=[env[x] for x in n.get('args',[])];expr=sym[n['name']] if op=='input' else bv(n['value']) if op=='const' else '('+mapping[op]+' '+' '.join(args)+')'
            lines.append(f'(define-fun {s} () {sort} {expr})');env[n['id']]=s
            if op in ('shl','lshr','udiv','urem'):
                fault=f'(bvuge {args[1]} {bv(w)})' if op in ('shl','lshr') else f'(= {args[1]} {bv(0)})';code='#b01' if op in ('shl','lshr') else '#b10';r=f'{p}_reason_{j}'
                lines.append(f'(define-fun {r} () (_ BitVec 2) (ite (= {reason} #b00) (ite {fault} {code} #b00) {reason}))');reason=r
        return env[g['output']],reason
    av,ar=emit(a,'src');bv_,br=emit(b,'dst');lines.extend([f'(assert (or (distinct {ar} {br}) (and (= {ar} #b00) (= {br} #b00) (distinct {av} {bv_}))))','(check-sat)']);query='\n'.join(lines)+'\n'
    return {'schema':'mosaic.mcct.smt-proof-plan.v0.1','source_root':root(a),'candidate_root':root(b),'query_sha256':hashlib.sha256(query.encode('ascii')).hexdigest(),'query':query,'logic':'QF_BV','budget_ms':timeout_ms,'standing_detail':'HELD_TRANSLATOR_AND_SOLVER_UNQUALIFIED','interpretation':'SAT = candidate counterexample to check independently; UNSAT is not accepted proof absent qualified translation and checking policy; UNKNOWN/TIMEOUT stays HELD','solver_invoked':False,'nonclaims':['NO_SOLVER_RESULT','NO_FORMAL_EQUIVALENCE','NO_AUTHORITY'],**BOUNDARY}
