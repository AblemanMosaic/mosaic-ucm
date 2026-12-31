"""Finite integer-slot scheduling and scenario investigation, not a production scheduler.
Independent Cartesian oracle checks optimality; checked incumbent != optimality.
"""
from itertools import product
from math import prod
import re
from .core import need, root, canonical, validate as graph_validate, query, verify_query, check
from . import reasoning

PROFILE='mosaic.aclab.system-scenario.v1'
CERT='mosaic.aclab.schedule-certificate.v1'
NAME=re.compile(r'[A-Za-z][A-Za-z0-9_.-]{0,47}\Z')
MAX_SPACE=250000

def name(x):return type(x) is str and NAME.fullmatch(x) is not None

def integer(x,a,b):return type(x) is int and a<=x<=b

def validate(p):
    need(type(p) is dict and set(p)=={'schema','id','horizon','resources','tasks','dependencies','gate','max_probes','scope'},'SYSTEM_SCHEMA')
    need(p['schema']==PROFILE and p['scope']=='HYPOTHETICAL_FINITE_NO_EFFECTS' and name(p['id']),'SYSTEM_PROFILE')
    h=p['horizon'];need(integer(h,1,16) and integer(p['max_probes'],1,1000000),'SYSTEM_BOUNDS')
    rs=p['resources'];need(type(rs) is dict and 1<=len(rs)<=4 and all(name(k) for k in rs),'RESOURCE_ROSTER')
    for r in rs.values():
        need(type(r) is dict and set(r)=={'capacity','rate'} and all(type(r[k]) is list and len(r[k])==h for k in r),'RESOURCE_CALENDAR')
        need(all(integer(x,0,16) for x in r['capacity']) and all(integer(x,0,1000000) for x in r['rate']),'RESOURCE_VALUE')
    ts=p['tasks'];need(type(ts) is list and 1<=len(ts)<=8,'TASK_ROSTER');ids=[];widths=[]
    for t in ts:
        need(type(t) is dict and set(t)=={'id','duration','release','deadline','demand','fixed_cost'} and name(t['id']),'TASK_SCHEMA')
        need(integer(t['duration'],1,h) and integer(t['release'],0,h) and integer(t['deadline'],0,h) and integer(t['fixed_cost'],0,1000000),'TASK_VALUE')
        need(type(t['demand']) is dict and set(t['demand'])<=set(rs) and all(integer(x,1,16) for x in t['demand'].values()),'TASK_DEMAND')
        ids.append(t['id']);widths.append(max(0,t['deadline']-t['duration']-t['release']+1))
    need(ids==sorted(set(ids)),'TASK_ORDER');need(prod(widths)<=MAX_SPACE,'ORACLE_SPACE_LIMIT')
    # Also bound search of prefixes even if some later domain is empty.
    need(prod(max(1,x) for x in widths)<=MAX_SPACE,'PREFIX_SPACE_LIMIT')
    edges=p['dependencies'];need(type(edges) is list and len(edges)<=56,'DEPENDENCIES')
    for e in edges:need(type(e) is list and len(e)==2 and all(type(x) is str and x in ids for x in e),'DEPENDENCY_EDGE')
    need(edges==[list(e) for e in sorted(set(map(tuple,edges)))],'DEPENDENCY_ORDER')
    reasoning.validate(p['gate']);need(p['gate']['queries']==['proceed'],'GATE_QUERY')
    return p

def bind(p,expected):validate(p);need(root(p)==expected,'SYSTEM_PIN');return p

def domains(p):return [range(t['release'],t['deadline']-t['duration']+1) for t in p['tasks']]

def evaluate(p,starts):
    """Direct candidate checker; no search machinery or mutable resource ledger."""
    ts=p['tasks'];ids=[t['id'] for t in ts];need(type(starts) is list and len(starts)==len(ts) and all(type(s) is int for s in starts),'START_VECTOR')
    if any(s not in d for s,d in zip(starts,domains(p))):return None
    sm=dict(zip(ids,starts));ends={t['id']:s+t['duration'] for t,s in zip(ts,starts)}
    if any(ends[a]>sm[b] for a,b in p['dependencies']):return None
    cost=sum(t['fixed_cost'] for t in ts);loads={}
    for k,r in sorted(p['resources'].items()):
        row=[sum(t['demand'].get(k,0) for t,s in zip(ts,starts) if s<=slot<s+t['duration']) for slot in range(p['horizon'])]
        if any(a>b for a,b in zip(row,r['capacity'])):return None
        loads[k]=row;cost+=sum(a*b for a,b in zip(row,r['rate']))
    return {'starts':starts[:],'makespan':max(ends.values()),'cost_units':cost,'loads':loads}

def objective(candidate):return (candidate['makespan'],candidate['cost_units'],tuple(candidate['starts']))

def topo(p):
    todo={t['id'] for t in p['tasks']};done=[];parents={k:[] for k in todo}
    for a,b in p['dependencies']:parents[b].append(a)
    while todo:
        ready=sorted(k for k in todo if all(a in done for a in parents[k]))
        if not ready:return None,parents
        k=ready[0];done.append(k);todo.remove(k)
    return done,parents

def search(p):
    """Topological DFS with incremental calendar capacity and makespan pruning.
    A probe is one attempted start value; budget is checked before each probe.
    """
    order,parents=topo(p);ts={t['id']:t for t in p['tasks']};rs=p['resources'];chosen={};loads={k:[0]*p['horizon'] for k in rs};best=None;probes=0;cut=False;feasible_leaves=0
    if order is None or any(not d for d in domains(p)):return best,probes,True,feasible_leaves
    def visit(i,finish,cost):
        nonlocal best,probes,cut,feasible_leaves
        if i==len(order):
            feasible_leaves+=1;starts=[chosen[t['id']] for t in p['tasks']];c={'starts':starts,'makespan':finish,'cost_units':cost,'loads':{k:v[:] for k,v in loads.items()}}
            if best is None or objective(c)<objective(best):best=c
            return
        k=order[i];t=ts[k];d=t['duration'];earliest=max([t['release']]+[chosen[a]+ts[a]['duration'] for a in parents[k]])
        for s in range(earliest,t['deadline']-d+1):
            if probes==p['max_probes']:cut=True;return
            probes+=1;end=s+d
            if best is not None and end>best['makespan']:continue
            if any(loads[r][j]+v>rs[r]['capacity'][j] for r,v in t['demand'].items() for j in range(s,end)):continue
            inc=t['fixed_cost']+sum(v*rs[r]['rate'][j] for r,v in t['demand'].items() for j in range(s,end))
            chosen[k]=s
            for r,v in t['demand'].items():
                for j in range(s,end):loads[r][j]+=v
            visit(i+1,max(finish,end),cost+inc)
            for r,v in t['demand'].items():
                for j in range(s,end):loads[r][j]-=v
            del chosen[k]
            if cut:return
    visit(0,0,0)
    return best,probes,not cut,feasible_leaves

def solve(p,expected):
    bind(p,expected);best,probes,complete,leaves=search(p);g=p['gate'];gc=reasoning.solve(g,root(g));reasoning.verify(g,gc,root(g),root(gc));gate=gc['answers']['proceed']
    status=('OPTIMAL_IN_DECLARED_MODEL' if best is not None else 'INFEASIBLE_IN_DECLARED_MODEL') if complete else 'HELD_SEARCH_BUDGET'
    return {'schema':CERT,'problem_root':expected,'status':status,'complete':complete,'probes':probes,'feasible_leaves':leaves,'candidate':best,'gate_certificate':gc,'gate_verdict':gate,'proceed_standing':'MODEL_SUPPORT_ONLY' if gate=='SUPPORTED' and status=='OPTIMAL_IN_DECLARED_MODEL' else 'HELD','authority_effect':'NONE'}

def oracle(p):
    """Independent exhaustive Cartesian enumeration, no topological search/pruning."""
    validate(p);best=None;total=valid=0
    for ss in product(*domains(p)):
        total+=1;c=evaluate(p,list(ss))
        if c is not None:
            valid+=1
            if best is None or objective(c)<objective(best):best=c
    return {'candidate':best,'assignments':total,'feasible_assignments':valid}

def verify(p,c,expected,expected_certificate):
    bind(p,expected);need(root(c)==expected_certificate,'SCHEDULE_CERTIFICATE_PIN')
    need(type(c) is dict and set(c)=={'schema','problem_root','status','complete','probes','feasible_leaves','candidate','gate_certificate','gate_verdict','proceed_standing','authority_effect'} and c['schema']==CERT and c['problem_root']==expected and c['authority_effect']=='NONE','SCHEDULE_CERTIFICATE_SCHEMA')
    need(type(c['complete']) is bool and integer(c['probes'],0,p['max_probes']) and integer(c['feasible_leaves'],0,c['probes']),'SCHEDULE_WORK')
    gc=c['gate_certificate'];g=p['gate'];reasoning.verify(g,gc,root(g),root(gc));gate=gc['answers']['proceed'];need(c['gate_verdict']==gate,'GATE_MISMATCH')
    cand=c['candidate'];need(cand is None or (type(cand) is dict and set(cand)=={'starts','makespan','cost_units','loads'} and canonical(evaluate(p,cand['starts']))==canonical(cand)),'CANDIDATE_INVALID')
    status=c['status'];o=None
    if c['complete']:
        o=oracle(p);need(cand==o['candidate'],'OPTIMALITY_MISMATCH');need(status==('OPTIMAL_IN_DECLARED_MODEL' if cand is not None else 'INFEASIBLE_IN_DECLARED_MODEL'),'SCHEDULE_STATUS')
    else:need(status=='HELD_SEARCH_BUDGET' and c['probes']==p['max_probes'],'SCHEDULE_HOLD')
    # Producer's traversal ledger can be reproduced, but is not a proof of optimality.
    # Deliberately do not assert exact probe accounting from the independent oracle.
    need(c['proceed_standing']==('MODEL_SUPPORT_ONLY' if gate=='SUPPORTED' and status=='OPTIMAL_IN_DECLARED_MODEL' else 'HELD'),'PROCEED_MISMATCH')
    return {'schema':'mosaic.aclab.schedule-check.v1','standing':'CHECKED_EXACT_OPTIMUM_OR_INFEASIBILITY' if c['complete'] else 'CHECKED_INCUMBENT_ONLY_NO_OPTIMALITY_CLAIM','problem_root':expected,'certificate_root':expected_certificate,'oracle':o,'gate_verdict':gate,'work_accounting':'REPORTED_NOT_INDEPENDENTLY_CHECKED','authority_effect':'NONE'}

def graph_projection(ps):
    need(type(ps) is list and 1<=len(ps)<=17,'SCENARIO_ROSTER')
    for p in ps:validate(p)
    ids=[t['id'] for t in ps[0]['tasks']];need(all([t['id'] for t in p['tasks']]==ids for p in ps),'SCENARIO_TASK_ROSTER');need(len({p['id'] for p in ps})==len(ps),'SCENARIO_IDS')
    idx={k:i for i,k in enumerate(ids)}
    return graph_validate({'schema':'mosaic.aclab.graph-revisions.v1','id':'system_scenarios','domain':'system-dependencies','vertices':ids,'revisions':[sorted([idx[a],idx[b]] for a,b in p['dependencies']) for p in ps],'scope':'EXACT_DECLARED_FINITE_GRAPH'})

def investigate(ps,expected_roots):
    g=graph_projection(ps);need(expected_roots==[root(p) for p in ps],'SCENARIO_PINS');results=[];base=None
    for p,h in zip(ps,expected_roots):
        c=solve(p,h);v=verify(p,c,h,root(c));a=c['candidate'] if c['status']=='OPTIMAL_IN_DECLARED_MODEL' else None
        if not results:base=a
        delta=None if base is None or a is None else {'makespan':a['makespan']-base['makespan'],'cost_units':a['cost_units']-base['cost_units']}
        results.append({'id':p['id'],'certificate':c,'check':v,'delta_from_first_optimal':delta})
    # Dependency reachability alone cannot establish resource/calendar feasibility.
    from .core import independent
    obs=independent(g);return {'schema':'mosaic.aclab.system-investigation.v1','scenario_roots':expected_roots,'results':results,'dependency_graph':g,'dependency_observation':obs,'dependency_check':check(g,obs,root(g)),'authority_effect':'NONE'}
