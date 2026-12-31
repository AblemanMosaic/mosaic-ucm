"""Authoring boundary. No runtime computation, effect grants, or upstream execution."""
import hashlib
import json
from fractions import Fraction
from importlib.resources import files
from jsonschema import Draft202012Validator

class Refusal(ValueError): pass

def need(condition, code):
    if not condition: raise Refusal(code)

def canonical(value):
    # Local CGRE JSON profile, not JCS or a THR root. Integers only in model records.
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False).encode('ascii')

def digest(value): return hashlib.sha256(canonical(value)).hexdigest()

def load_contract(name):
    import re
    need(isinstance(name,str) and re.fullmatch(r'[a-z][a-z0-9-]{0,63}',name) is not None,'UNKNOWN_SCHEMA')
    path=files('mosaic_cgre').joinpath('contracts',name+'.json')
    need(path.is_file(),'UNKNOWN_SCHEMA')
    return json.loads(path.read_text(encoding='utf-8'))

def strict_json(text):
    def pairs(seq):
        out={}
        for k,v in seq:
            need(k not in out,'DUPLICATE_JSON_KEY'); out[k]=v
        return out
    def reject(_): raise Refusal('NON_INTEGER_JSON_NUMBER')
    return json.loads(text,object_pairs_hook=pairs,parse_float=reject,parse_constant=reject)

def shape(name, value):
    # jsonschema considers integral floats integers, so also enforce the canonical profile.
    def visit(v):
        if isinstance(v,dict):
            for x in v.values(): visit(x)
        elif isinstance(v,list):
            for x in v: visit(x)
        else: need(type(v) in (str,int,bool,type(None)), 'NON_INTEGER_JSON_NUMBER')
    visit(value)
    err=next(Draft202012Validator(load_contract(name)).iter_errors(value),None)
    if err: raise Refusal('SCHEMA_INVALID')

def ordered(xs): return xs==sorted(xs)

def check_graph(g,m):
    ns=g['nodes']; types=m['types']; relations=m['relations']; es=g['edges']
    need(all(t in types for t in ns.values()),'NODE_TYPE')
    need(ordered(es),'EDGE_ORDER')
    for a,r,b in es:
        need(a in ns and b in ns,'DANGLING_EDGE')
        need(r in relations and [ns[a],ns[b]] in relations[r],'RELATION_TYPE')

def check_counter(g,m):
    ns=g['nodes']; edges=g['edges']; pc=[t for t in ns.values() if t.startswith('pc:')]
    need(len(pc)==1 and pc[0][3:] in m['pc_labels'],'COUNTER_PC')
    used=set(); total=0
    for k in ('A','B'):
        roots=[n for n,t in ns.items() if t=='root:'+k]; cells={n for n,t in ns.items() if t=='cell:'+k}
        need(len(roots)==1,'COUNTER_ROOT'); root=roots[0]
        def next_(a,r):
            ts=[b for x,l,b in edges if (x,l)==(a,r)]; need(len(ts)==1,'COUNTER_LINK'); used.add((a,r,ts[0])); return ts[0]
        cur=next_(root,'top'); seen=set()
        while cur!=root:
            need(cur in cells and cur not in seen,'COUNTER_CHAIN'); seen.add(cur); cur=next_(cur,'prev')
        need(seen==cells,'COUNTER_ORPHAN'); total+=len(seen)
    need(used==set(map(tuple,edges)) and len(ns)==3+total,'COUNTER_EXTRA')

def check_expr(doc):
    ns=doc['nodes']; seen=set(); active=set()
    def visit(k):
        if k in seen:return
        need(k in ns and k not in active,'EXPRESSION_DAG'); active.add(k); n=ns[k]
        need(digest(n)==k,'EXPRESSION_IDENTITY')
        if 'value' in n:
            v=Fraction(n['value']); need(str(v)==n['value'],'NONCANONICAL_RATIONAL')
            need(n['op']!='sqrt' or v>=0,'SQRT_DOMAIN'); need(n['op']!='exp' or abs(v)<=1,'EXP_DOMAIN')
        for a in n['args']:visit(a)
        active.remove(k); seen.add(k)
    visit(doc['root']); need(seen==set(ns),'UNREACHABLE_EXPRESSION_NODE')

def validate(m):
    shape('semantic-ir',m)
    for k in ('types','active','ceiling','pc_labels','halt_labels','invariants'):need(ordered(m[k]),'CANONICAL_ORDER')
    rules=m['rules']; ceiling=set(m['ceiling']); active=set(m['active'])
    need(active<=ceiling<=set(rules),'RULE_CEILING')
    need(set(m['edits'])<=set(rules),'EDIT_SOURCE')
    for edit in m['edits'].values():need(ordered(edit) and set(edit)<=set(rules),'EDIT_TARGET')
    for pairs in m['relations'].values():need(ordered(pairs) and all(set(p)<=set(m['types']) for p in pairs),'SIGNATURE')
    required={'TYPED_GRAPH','ACTIVE_SUBSET_CEILING','ATOMIC_REWRITE'}
    if m['profile']=='counter':
        required.add('COUNTER_CHAIN'); need(set(m['halt_labels'])<=set(m['pc_labels']),'HALT_LABELS')
        need(set(m['types'])=={'root:A','root:B','cell:A','cell:B'}|{'pc:'+p for p in m['pc_labels']},'COUNTER_SIGNATURE')
        expected={'top':sorted([['root:'+k,t+':'+k] for k in ('A','B') for t in ('root','cell')]),'prev':sorted([['cell:'+k,t+':'+k] for k in ('A','B') for t in ('root','cell')])}
        need(m['relations']==expected,'COUNTER_SIGNATURE')
    else: need(not m['pc_labels'] and not m['halt_labels'],'GRAPH_PC_LABELS')
    need(set(m['invariants'])==required,'INVARIANT_PROFILE')
    check_graph(m['initial'],m)
    if m['profile']=='counter':check_counter(m['initial'],m)
    for r in rules.values():
        check_graph(r['lhs'],m); check_graph(r['rhs'],m)
        a,b=r['lhs']['nodes'],r['rhs']['nodes']; need(all(a[k]==b[k] for k in a.keys()&b.keys()),'INTERFACE_TYPE')
    for doc in m['expressions'].values():check_expr(doc)
    return {'model_root':digest(m),'profile':m['profile'],'standing':'MODEL_WELL_FORMED','authority_mode':m['authority_mode'],'rules':len(rules),'expressions':len(m['expressions'])}

OBLIGATIONS=['ADMISSION_AT_POINT_OF_USE','ATOMIC_POST_INVARIANTS','BUDGET_ENFORCEMENT','EXTERNAL_REVISION_APPROVAL','MATCH_AND_DANGLING_CHECK','NUMERIC_CERTIFICATE_CHECK','OBSERVATION_CORRESPONDENCE','REPLAY_AND_PIN_BINDING']

def compile_model(m):
    v=validate(m)
    domains={'state':digest(m['initial']),'program':digest({'active':m['active'],'edits':m['edits']}),'ceiling':digest(m['ceiling']),'rules':digest({'types':m['types'],'relations':m['relations'],'rules':m['rules'],'pc_labels':m['pc_labels'],'halt_labels':m['halt_labels']}),'expressions':digest(m['expressions']),'policy':digest({'evidence':m['evidence_policy'],'invariants':m['invariants'],'authority_mode':m['authority_mode'],'profile':m['profile']}),'observation':digest(m['observation']),'limits':digest(m['limits']),'revision':digest({'initial_epoch':m['initial_epoch']})}
    body={'schema':'mosaic.cgre.execution-ir.v0.1','model_root':v['model_root'],'model':json.loads(canonical(m)),'domains':domains,'obligations':OBLIGATIONS.copy(),'standing':'LOWERED_NOT_EXECUTABLE','authority_effect':'NONE'}
    return dict(body,projection_root=digest(body))

def verify_projection(p):
    shape('execution-ir',p); need(p==compile_model(p['model']),'PROJECTION_MISMATCH')
    return {'projection_root':p['projection_root'],'standing':'PROJECTION_CORRESPONDENCE_ONLY'}

def check_plan(p,m):
    shape('planning-ir',p); v=validate(m); need(p['model_root']==v['model_root'],'MODEL_ROOT_MISMATCH'); need(p['goal_type'] in m['types'],'GOAL_TYPE'); need(len(p['candidate_rules'])<=m['limits']['steps'],'STEP_BUDGET')
    # Check catalogue/ceiling membership; dynamic active program, actual matches, goal attainment and effects remain unproven.
    need(set(p['candidate_rules'])<=set(m['ceiling']),'PLAN_CEILING')
    return {'plan_root':digest(p),'standing':'CANDIDATE_WELL_FORMED','unresolved':OBLIGATIONS.copy()}
