"""Closed, pure unsigned bit-vector DAG specimen IR; local identity, not semantic identity."""
from __future__ import annotations
import hashlib, json, re
from itertools import product
SCHEMA='mosaic.mcct.bv-research-graph.v0.1'
BOUNDARY={'standing':'INFORMATION_ONLY','authority_effect':'NONE','g0':'CLOSED','real_a5':False}
OPS={'input':0,'const':0,'add':2,'sub':2,'mul':2,'and':2,'or':2,'xor':2,'not':1,'shl':2,'lshr':2,'udiv':2,'urem':2}
MAX_NODES=64; MAX_INPUTS=4; MAX_CASES=65536; MAX_NODE_EVALS=4_000_000
class Refused(ValueError): pass
class Held(ValueError): pass
class Undefined(ValueError): pass
def need(cond, reason):
    if not cond: raise Refused(reason)
def exact(obj,keys,reason): need(type(obj) is dict and set(obj)==set(keys),reason)
def ident(s): return type(s) is str and re.fullmatch(r'[a-z][a-z0-9_]{0,31}',s) is not None
def integer(x):return type(x) is int
def canonical(x):return json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False).encode('ascii')
def root(x):return hashlib.sha256(canonical(x)).hexdigest()
def load(path):
    def pairs(items):
        d={}
        for k,v in items:
            need(k not in d,'DUPLICATE_KEY');d[k]=v
        return d
    def invalid(x):raise Refused('NONFINITE_NUMBER')
    with open(path,'rb') as f:raw=f.read(256*1024+1)
    need(len(raw)<=256*1024,'FILE_BUDGET');return json.loads(raw,object_pairs_hook=pairs,parse_constant=invalid)
def validate(g):
    exact(g,('schema','width','inputs','nodes','output','effects'),'GRAPH_FIELDS')
    need(g['schema']==SCHEMA,'SCHEMA');w=g['width'];need(integer(w) and 1<=w<=64,'WIDTH')
    need(g['effects']==[],'EFFECTS_UNSUPPORTED');ins=g['inputs'];ns=g['nodes']
    need(type(ins) is list and len(ins)<=MAX_INPUTS and all(ident(n) for n in ins) and len(set(ins))==len(ins),'INPUT_SIGNATURE')
    need(type(ns) is list and 1<=len(ns)<=MAX_NODES,'NODE_BUDGET');seen={};used_inputs=[]
    for n in ns:
        need(type(n) is dict and type(n.get('op')) is str and n['op'] in OPS,'OP_UNSUPPORTED');op=n['op']
        fields={'id','op'}|({'name'} if op=='input' else {'value'} if op=='const' else {'args'})
        exact(n,fields,'NODE_FIELDS');i=n['id'];need(ident(i) and i not in seen,'NODE_ID')
        if op=='input':need(ident(n['name']) and n['name'] in ins and n['name'] not in used_inputs,'INPUT_BINDING');used_inputs.append(n['name'])
        elif op=='const':need(integer(n['value']) and 0<=n['value']<2**w,'CONST_RANGE')
        else:need(type(n['args']) is list and len(n['args'])==OPS[op] and all(ident(a) and a in seen for a in n['args']),'DAG_ORDER_ARITY')
        seen[i]=n
    need(set(used_inputs)==set(ins),'INPUT_COVERAGE');out=g['output'];need(ident(out) and out in seen,'OUTPUT')
    # All computational nodes are live. Unused input declarations are allowed for same-signature rewrites.
    reachable=set();todo=[out]
    while todo:
        i=todo.pop()
        if i not in reachable:reachable.add(i);todo.extend(seen[i].get('args',[]))
    need(all(n['op']=='input' or n['id'] in reachable for n in ns),'UNREACHABLE_COMPUTATION')
    return g
def check_inputs(g,values):
    exact(values,g['inputs'],'INPUT_VALUES');need(all(integer(v) and 0<=v<2**g['width'] for v in values.values()),'INPUT_RANGE')
def _int_eval(g,values):
    mod=2**g['width'];env={}
    for n in g['nodes']:
        op=n['op'];a=[env[k] for k in n.get('args',[])];x=a[0] if a else 0;y=a[1] if len(a)>1 else 0
        if op=='input':v=values[n['name']]
        elif op=='const':v=n['value']
        elif op=='add':v=x+y
        elif op=='sub':v=x-y
        elif op=='mul':v=x*y
        elif op=='and':v=x&y
        elif op=='or':v=x|y
        elif op=='xor':v=x^y
        elif op=='not':v=~x
        elif op in ('shl','lshr'):
            if y>=g['width']:raise Undefined('SHIFT_RANGE')
            v=x<<y if op=='shl' else x>>y
        elif op in ('udiv','urem'):
            if y==0:raise Undefined('DIVISION_BY_ZERO')
            v=x//y if op=='udiv' else x%y
        else:raise AssertionError(op)
        env[n['id']]=v%mod
    return env[g['output']]
def outcome(fn,g,values):
    try:return {'status':'DEFINED','value':fn(g,values)}
    except Undefined as e:return {'status':'UNDEFINED','reason':str(e)}
def evaluate(g,values):
    from .oracle import bit_eval
    validate(g);check_inputs(g,values);a=outcome(_int_eval,g,values);b=outcome(bit_eval,g,values)
    if a!=b:raise Refused('EVALUATOR_DIVERGENCE')
    return a
def compare(a,b,*,max_cases=4096,max_node_evals=1_000_000):
    from .oracle import bit_eval
    validate(a);validate(b);need(a['width']==b['width'] and a['inputs']==b['inputs'] and a['effects']==b['effects'],'SIGNATURE_MISMATCH')
    need(integer(max_cases) and 1<=max_cases<=MAX_CASES and integer(max_node_evals) and 1<=max_node_evals<=MAX_NODE_EVALS,'BUDGET_PROFILE')
    count=2**(a['width']*len(a['inputs']));cost=count*2*(len(a['nodes'])+len(b['nodes']))
    body={'schema':'mosaic.mcct.finite-comparison.v0.1','source_root':root(a),'candidate_root':root(b),'domain':{'width':a['width'],'inputs':a['inputs'],'cardinality':count,'effects':[],'undefined_policy':'EXACT_OUTCOME_AND_REASON'},'budgets':{'max_cases':max_cases,'max_node_evals':max_node_evals,'required_node_evals_upper_bound':cost},'verifier':'INT_DAG_PLUS_INDEPENDENT_BOOLEAN_DIGIT_ORACLE_V1','nonclaims':['NO_GENERAL_WIDTH_PROOF','NO_COMPILER_OR_ISA_PROOF','NO_PROFITABILITY','NO_ADMISSION'],**BOUNDARY}
    if count>max_cases or cost>max_node_evals:return {**body,'status':'HELD','reason':'FINITE_BUDGET_EXCEEDED','cases_checked':0,'defined_cases':0,'undefined_cases':0,'transcript_sha256':None}
    h=hashlib.sha256();defined=undefined=checked=0
    for v in product(range(2**a['width']),repeat=len(a['inputs'])):
        vals=dict(zip(a['inputs'],v));x=outcome(_int_eval,a,vals);y=outcome(_int_eval,b,vals);ox=outcome(bit_eval,a,vals);oy=outcome(bit_eval,b,vals);checked+=1
        h.update(canonical([vals,x,y,ox,oy])+b'\n')
        if x!=ox or y!=oy or x!=y:
            return {**body,'status':'REFUSED','reason':'EVALUATOR_DIVERGENCE' if x!=ox or y!=oy else 'COUNTEREXAMPLE','cases_checked':checked,'defined_cases':defined,'undefined_cases':undefined,'counterexample':{'inputs':vals,'source':x,'target':y,'oracle_source':ox,'oracle_target':oy},'transcript_sha256':h.hexdigest()}
        if x['status']=='DEFINED':defined+=1
        else:undefined+=1
    return {**body,'status':'PASS_BOUNDED_EXACT_OUTCOME','cases_checked':checked,'defined_cases':defined,'undefined_cases':undefined,'transcript_sha256':h.hexdigest()}
