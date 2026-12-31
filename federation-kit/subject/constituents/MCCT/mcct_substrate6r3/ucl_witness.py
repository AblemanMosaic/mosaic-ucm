"""Compile RSC predicate expressions through the actual pinned UCL-SH toolchain.
This is a hosted source adapter and witness, not a native UCL-SH compiler.
"""
from mcct_d.ucl import L,V,B,I
from uclsh.module import (MODULE_FIELDS,HOLD_FIELDS,EXPECTED_COMPILER_PASS_GRAPH,EXPECTED_GRAMMAR,REQUIRED_EFFECT_HOLDS)
from uclsh.kernel import Kernel
from uclsh.compiler import compile_module_text
from uclsh.diverse_seed import compile_module_text_diverse
from uclsh.vm import Machine
from uclsh.canonical import canonical_bytes
from .model import need

def both(a,b):return B('BOOL_AND',a,b)
def either(a,b):return I(a,L(True),b)
def not_(a):return B('BOOL_NOT',a)
def reduce(op,es,identity):
    result=L(identity)
    for e in reversed(es):result=op(e,result)
    return result

def expr(r):
    op,t=r['operator'],r['terms'];get=lambda axis:B('GET',V('cfg'),L(axis));eq=lambda axis,v:B('EQUAL',get(axis),L(v))
    if op=='EQUALS':return eq(t['axis'],t['value'])
    if op=='NOT_EQUALS':return not_(eq(t['axis'],t['value']))
    if op=='IN':return reduce(either,[eq(t['axis'],x) for x in t['values']],False)
    if op=='RANGE':return both(not_(B('I64_LESS',get(t['axis']),L(t['minimum']))),not_(B('I64_LESS',L(t['maximum']),get(t['axis']))))
    if op=='REQUIRES':return either(not_(eq(t['if']['axis'],t['if']['equals'])),eq(t['then']['axis'],t['then']['equals']))
    need(op=='FORBIDS_COMBINATION','UCL_OPERATOR');return not_(reduce(both,[eq(k,v) for k,v in sorted(t['assignments'].items())],True))

def build(c):
    kernel=Kernel();names=sorted(kernel.primitive_names);doc={'schema':'ucl.selfhost.module.v1','module_id':'mcct.t6r3.predicates','language_version':1,'profile':'UCL-SH-1','imports':[],'effects':{'ceiling':'NONE','allow':[],'forbid':REQUIRED_EFFECT_HOLDS},'resources':{'max_steps':100000,'max_depth':128,'max_value_bytes':1048576},'constants':[],'functions':[{'id':'checks','params':[{'id':'cfg','type':'MAP'}],'returns':'LIST','effect':'NONE','body':{'op':'LIST','items':[expr(r) for r in c['constraints']]}}],'entrypoint':'checks','compiler_contract':{'accepted_schema':'ucl.selfhost.module.v1','grammar':EXPECTED_GRAMMAR,'module_schema':{'exact_fields':sorted(MODULE_FIELDS)},'instruction_signatures':[{'name':n,'arity':kernel.primitive_arities[n],'effect':'NONE','deterministic':True} for n in names],'pass_graph':EXPECTED_COMPILER_PASS_GRAPH,'trusted_primitives':names,'canonicalization':{'profile':'JCS-I64-EXACT-UTF8-V1'}},'holds':{k:'HOLD' if k=='real_a5' else 'CLOSED' if k=='g0' else 'EXCLUDED' for k in HOLD_FIELDS}}
    raw=canonical_bytes(doc);a=compile_module_text(raw);b=compile_module_text_diverse(raw.decode('utf-8'));need(a==b,'UCL_DIVERSE');return {'source':doc,'artifact':a},Machine(a)
