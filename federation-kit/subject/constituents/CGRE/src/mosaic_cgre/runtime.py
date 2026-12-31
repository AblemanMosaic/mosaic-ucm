"""Batch B standalone reference. All execution is pure, bounded and explicit.
No native authority, external I/O, or revision grant is conferred by a digest.
"""
from collections import deque
from copy import deepcopy
from .model import (need, Refusal, digest, shape, validate, verify_projection,
                    check_graph, check_counter, check_plan)
from ._reference.realize import execute as numeric_execute, policy as numeric_policy
from ._reference.check_precision import verify as numeric_verify

GENESIS='0'*64
HOST_CAPS={'steps':512,'states':512,'match_candidates':100000,'precision_bits':128}
class Held(ValueError): pass

def instructions(rule):
    l,r=rule['lhs'],rule['rhs']; ln,rn=l['nodes'],r['nodes']
    return {'variables':[[v,ln[v]] for v in sorted(ln)],'require_edges':l['edges'],
            'delete':sorted(ln.keys()-rn.keys()),'allocate':[[v,rn[v]] for v in sorted(rn.keys()-ln.keys())],
            'add_edges':r['edges']}

def lower(req):
    shape('lower-request',req); p=req['projection']; verify_projection(p); m=p['model']
    for k,v in HOST_CAPS.items():
        if m['limits'][k]>v: raise Held('HOST_PROFILE_LIMIT')
    if any(len(r['lhs']['nodes'])>128 or len(r['rhs']['nodes'])>128 for r in m['rules'].values()):raise Held('RULE_SIZE_LIMIT')
    for r,g in req['guards'].items():
        need(r in m['rules'] and g['expression'] in m['expressions'],'GUARD_REFERENCE')
        need(g['request']['kind']=='sign' and g['request']['strategy'] in ('field','interval'),'GUARD_STRATEGY')
        check_numeric_request(m,g['request'])
    body={'schema':'mosaic.cgre.executable-ir.v0.1','projection':deepcopy(p),'guards':deepcopy(req['guards']),
          'instructions':{k:instructions(v) for k,v in m['rules'].items()},
          'standing':'STANDALONE_REFERENCE' if m['authority_mode']=='STANDALONE_CANDIDATE' else 'HELD_RECEIVER_BINDING','authority_effect':'NONE'}
    out=dict(body,executable_root=digest(body)); shape('executable-ir',out);return out

def bind(req):
    e=req['executable']; need(e['executable_root']==req['expected_root'],'EXECUTABLE_PIN')
    need(e==lower({'projection':e['projection'],'guards':e['guards']}),'EXECUTABLE_CORRESPONDENCE')
    if e['standing']!='STANDALONE_REFERENCE':raise Held('RECEIVER_UNBOUND')
    return e,e['projection']['model']

def initial(m):return {'graph':deepcopy(m['initial']),'active':list(m['active']),'ceiling':list(m['ceiling']),'epoch':m['initial_epoch']}

def check_numeric_request(m,q):
    shape('numeric-request',q); need(q['bits']<=q['budget']<=m['limits']['precision_bits'],'PRECISION_LIMIT')

def numeric(m,name,q):
    need(name in m['expressions'],'EXPRESSION_UNKNOWN');check_numeric_request(m,q); d=m['expressions'][name]
    r=numeric_execute(d,q);numeric_verify(d,r,digest(numeric_policy()),digest(d),digest(q));return r

def evaluate(req):
    shape('evaluate-request',req);e,m=bind(req);r=numeric(m,req['expression'],req['request'])
    return {'executable_root':e['executable_root'],'expression':req['expression'],'numeric_receipt':r,'authority_effect':'NONE'}

def guard_records(e,m):return {r:numeric(m,g['expression'],g['request']) for r,g in e['guards'].items()}

def graph_check(g,m):
    need(len(g['nodes'])<=4096 and len(g['edges'])<=16384,'GRAPH_LIMIT');check_graph(g,m)
    if m['profile']=='counter':check_counter(g,m)

def state_check(s,m):
    graph_check(s['graph'],m);need(s['ceiling']==m['ceiling'] and s['epoch']==m['initial_epoch'],'AUTHORITY_FIXED')
    need(s['active']==sorted(set(s['active'])) and set(s['active'])<=set(s['ceiling']),'ACTIVE_SCOPE')

def halt(s,m):return any(t.startswith('pc:') and t[3:] in m['halt_labels'] for t in s['graph']['nodes'].values()) if m['profile']=='counter' else False

def reason_guard(e,certs,r):
    if r not in certs:return None
    v=certs[r]['result']
    if v['standing'] not in ('EXACT','ENCLOSURE'):return 'GUARD_UNRESOLVED'
    if v['sign']!=e['guards'][r]['sign']:return 'GUARD_EXCLUDED'
    return None

class Budget:
    def __init__(self,limit):self.limit=limit;self.used=0
    def spend(self,n=1):
        if self.used+n>self.limit:raise Held('MATCH_BUDGET')
        self.used+=n

def matchings(g,ins,budget):
    by={}
    for n,t in sorted(g['nodes'].items()):by.setdefault(t,[]).append(n)
    edges=set(map(tuple,g['edges'])); vs=ins['variables']
    def go(i,a,used):
        if i==len(vs):yield dict(a);return
        v,t=vs[i]
        for n in by.get(t,[]):
            budget.spend()
            if n in used:continue
            a[v]=n
            if all(x not in a or y not in a or (a[x],l,a[y]) in edges for x,l,y in ins['require_edges']):yield from go(i+1,a,used|{n})
            del a[v]
    yield from go(0,{},set())

def rewrite(g,ins,a):
    nodes=dict(g['nodes']); es=set(map(tuple,g['edges'])); vs=dict(ins['variables'])
    need(set(a)==set(vs) and len(set(a.values()))==len(a),'MATCH_DOMAIN')
    need(all(nodes.get(n)==vs[v] for v,n in a.items()),'MATCH_TYPE')
    removed={(a[x],l,a[y]) for x,l,y in ins['require_edges']};need(removed<=es,'MATCH_EDGE')
    rest=es-removed;deleted={a[v] for v in ins['delete']}
    need(not any(x in deleted or y in deleted for x,l,y in rest),'DELETE_DANGLING')
    # Allocate against the original node set; do not reuse deleted identity within this occurrence.
    fresh={};occupied=set(nodes);serial=0;full=dict(a)
    for v,t in ins['allocate']:
        while 'n'+str(serial) in occupied:serial+=1
        n='n'+str(serial);serial+=1;occupied.add(n);fresh[v]=n;full[v]=n;nodes[n]=t
    for n in deleted:del nodes[n]
    rest|={(full[x],l,full[y]) for x,l,y in ins['add_edges']}
    return {'nodes':nodes,'edges':[list(x) for x in sorted(rest)]},fresh

def step(e,m,s,action,certs,*,rewriter=rewrite):
    r=action['rule'];a=action['match'];fresh={}
    if halt(s,m):return s,'HELD','TERMINAL_STATE',fresh
    if r not in s['active']:return s,'HELD','INACTIVE_RULE',fresh
    try:
        g,f=rewriter(s['graph'],e['instructions'][r],a)
        candidate={'graph':g,'active':list(m['edits'].get(r,s['active'])),'ceiling':list(s['ceiling']),'epoch':s['epoch']}
        if not set(candidate['active'])<=set(s['ceiling']):return s,'HELD','EDIT_EXCEEDS_CEILING',fresh
        state_check(candidate,m)
        reason=reason_guard(e,certs,r)
        if reason:return s,'HELD',reason,fresh
        return candidate,'APPLIED','OK',f
    except Refusal as err:return s,'HELD',str(err),fresh

def goal(s,t):return t in s['graph']['nodes'].values()

def execute(req,*,rewriter=rewrite):
    shape('execute-request',req);e,m=bind(req);p=req['plan'];check_plan(p,m)
    need(p['candidate_rules']==[a['rule'] for a in req['actions']],'PLAN_ACTIONS_MISMATCH')
    certs=guard_records(e,m);s=initial(m);head=GENESIS;events=[];budget=Budget(m['limits']['match_candidates']);stop='PLAN_EXHAUSTED'
    for a in req['actions']:
        try:budget.spend(1+len(a['match']))
        except Held:stop='MATCH_BUDGET';break
        before=digest(s);out,standing,reason,fresh=step(e,m,s,a,certs,rewriter=rewriter)
        body={'seq':len(events),'prev':head,'executable_root':e['executable_root'],'before':before,'after':digest(out),
              'action':deepcopy(a),'standing':standing,'reason':reason,'fresh':fresh,'guard_root':certs[a['rule']]['receipt'] if a['rule'] in certs else None}
        head=digest(body);events.append(dict(body,receipt=head));s=out
        if standing!='APPLIED':stop=reason;break
    if stop=='PLAN_EXHAUSTED':stop='GOAL_REACHED' if goal(s,p['goal_type']) else 'GOAL_NOT_REACHED'
    body={'schema':'mosaic.cgre.occurrence.v0.1','executable_root':e['executable_root'],'request_root':digest(req),'initial_root':digest(initial(m)),
          'events':events,'guard_records':certs,'final':s,'final_root':digest(s),'head':head,'match_work':budget.used,'termination':stop,'authority_effect':'NONE'}
    return dict(body,occurrence_root=digest(body))

def candidates(e,m,s,certs,budget,*,matcher=matchings):
    if halt(s,m):return
    for r in s['active']:
        budget.spend() # rule scan including empty lhs
        for a in matcher(s['graph'],e['instructions'][r],budget):
            action={'rule':r,'match':a};out,standing,reason,_=step(e,m,s,action,certs)
            yield action,out,standing,reason

def search(req,stop_at_goal,*,matcher=matchings):
    shape('search-request',req);e,m=bind(req);t=req['goal_type'];need(t in m['types'],'GOAL_TYPE')
    certs=guard_records(e,m);s=initial(m);states=[s];roots={digest(s):0};paths=[[]];todo=deque([0]);edges=[];holds={};budget=Budget(m['limits']['match_candidates']);cuts=set();found=None
    # Exact labeled augmented state, never an isomorphism quotient for execution.
    while todo:
        i=todo.popleft();s=states[i];path=paths[i]
        if goal(s,t) and found is None:
            found=i
            if stop_at_goal:cuts.add('GOAL_EARLY_STOP');break
        if len(path)>=m['limits']['steps']:
            if not halt(s,m):cuts.add('STEP_BUDGET')
            continue
        try:
            for a,out,standing,reason in candidates(e,m,s,certs,budget,matcher=matcher):
                if standing!='APPLIED':holds[reason]=holds.get(reason,0)+1;continue
                key=digest(out);j=roots.get(key)
                if j is None:
                    if len(states)>=m['limits']['states']:cuts.add('STATE_BUDGET');continue
                    j=len(states);roots[key]=j;states.append(out);paths.append(path+[a]);todo.append(j)
                edges.append([i,j,a])
        except Held as er:cuts.add(str(er));break
    result={'executable_root':e['executable_root'],'complete':not cuts,'cutoffs':sorted(cuts),'match_work':budget.used,'held_candidates':holds,
            'states':[{'root':digest(s),'types':sorted(set(s['graph']['nodes'].values())),'active':s['active'],'ceiling':s['ceiling'],'epoch':s['epoch']} for s in states],
            'edges':edges,'goal_index':found,'actions':None if found is None else paths[found],
            'standing':'GOAL_FOUND' if found is not None else ('NO_PATH_IN_DECLARED_GRAPH' if not cuts else 'INCOMPLETE'), 'authority_effect':'NONE'}
    if found is not None:result['plan']={'schema':'mosaic.cgre.planning-ir.v0.1','model_root':e['projection']['model_root'],'goal_type':t,'candidate_rules':[a['rule'] for a in paths[found]],'status':'PROPOSED','authority_effect':'NONE'}
    else:result['plan']=None
    return result

def topology(req,*,matcher=matchings):
    result=search(req,False,matcher=matcher);n=len(result['states']);adj=[{i} for i in range(n)]
    for a,b,_ in result['edges']:adj[a].add(b)
    reach=[]
    for i in range(n):
        seen={i};todo=[i]
        while todo:
            for j in adj[todo.pop()]-seen:seen.add(j);todo.append(j)
        reach.append(sorted(seen))
    result['minimal_open_sets']=reach;result['topology_scope']='WITNESSED_AUGMENTED_GRAPH';return result

def inspect(req):
    shape('runtime-subject',req);e,m=bind(req);s=initial(m)
    return {'executable_root':e['executable_root'],'state':s,'state_root':digest(s),'terminal':halt(s,m),'authority_effect':'NONE'}

def match(req):
    shape('runtime-subject',req);e,m=bind(req);s=initial(m);budget=Budget(m['limits']['match_candidates']);rows=[];complete=True
    try:
        for a,_,standing,reason in candidates(e,m,s,guard_records(e,m),budget):rows.append({'action':a,'standing':standing,'reason':reason})
    except Held:complete=False
    return {'executable_root':e['executable_root'],'matches':rows,'match_work':budget.used,'complete':complete,'authority_effect':'NONE'}


def explain(req):
    shape('explain-request',req);e,m=bind(req);s=initial(m);a=req['action']
    if 1+len(a['match'])>m['limits']['match_candidates']:
        return {'standing':'HELD','reason':'MATCH_BUDGET','source_root':digest(s),'candidate_root':digest(s),'authority_effect':'NONE'}
    out,standing,reason,_=step(e,m,s,a,guard_records(e,m))
    return {'standing':'PREVIEW_ONLY' if standing=='APPLIED' else 'HELD','reason':reason,'source_root':digest(s),'candidate_root':digest(out),'authority_effect':'NONE'}
