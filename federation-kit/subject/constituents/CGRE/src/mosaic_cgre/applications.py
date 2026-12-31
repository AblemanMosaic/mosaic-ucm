"""Bounded domain lowering; existing CGRE kernel remains unchanged. Pure fixtures only."""
from collections import deque
from copy import deepcopy
from itertools import product
from math import prod
from fractions import Fraction
from .model import shape, need, digest, compile_model, validate
from . import runtime as rt, optimized, verification
SENTINEL='UnreachableProbe'; GOAL='GoalWitness'

def base(name,types,nodes,edges,rules,relations=None,edits=None,active=None,ceiling=None,expressions=None):
    return dict(schema='mosaic.cgre.semantic-ir.v0.1',model_id=name,model_version='0.1',profile='graph',authority_mode='STANDALONE_CANDIDATE',types=sorted(types),relations=relations or {},initial={'nodes':nodes,'edges':sorted(edges)},rules=rules,active=sorted(rules if active is None else active),ceiling=sorted(rules if ceiling is None else ceiling),edits=edits or {},expressions=expressions or {},initial_epoch=0,pc_labels=[],halt_labels=[],invariants=['ACTIVE_SUBSET_CEILING','ATOMIC_REWRITE','TYPED_GRAPH'],observation={'identity':'EXACT_LABELS','topology':'REACHABILITY_UPPER_SETS'},limits={'steps':128,'states':512,'match_candidates':100000,'precision_bits':128},evidence_policy={'approval_mode':'EXTERNAL_ONLY','external_effects':False,'numeric_standings':['EXACT','ENCLOSURE','DIAGNOSTIC_ONLY','HELD'],'transition_receipts':True})

def check_net(q):
    shape('net-request',q);c=q['capacity'];n=len(c)
    need(len(q['initial'])==n and len(q['places'])==n,'NET_LENGTH');need(all(x<=y for x,y in zip(q['initial'],c)),'NET_INITIAL_CAPACITY');need(prod(x+1 for x in c)<=512,'NET_MARKING_BOUND')
    ts=q['transitions'];need(len({t['id'] for t in ts})==len(ts),'NET_TRANSITION_ID')
    for t in ts:
        need(len(t['consume'])==len(t['produce'])==n,'NET_ARITY');need(any(t['consume']) or any(t['produce']),'NET_EMPTY_TRANSITION')
    return c,ts

def place(i):return f'p{i}'
def count(i,v):return f'p{i}v{v}'
def graph_for(c,m):
    nodes={place(i):f'place:{i}' for i in range(len(c))};nodes.update({count(i,v):f'count:{i}:{v}' for i,k in enumerate(c) for v in range(k+1)})
    return {'nodes':nodes,'edges':sorted([[place(i),'mark',count(i,v)] for i,v in enumerate(m)])}
def decode(c,g):
    marks=[]
    for i,k in enumerate(c):
        vals=[v for v in range(k+1) if [place(i),'mark',count(i,v)] in g['edges']];need(len(vals)==1,'NET_MARKING_INVARIANT');marks.append(vals[0])
    expected=graph_for(c,marks);need(g['edges']==expected['edges'],'NET_EXTRA_EDGES');need(g['nodes']==expected['nodes'] or (len(g['nodes'])==len(expected['nodes'])+1 and all(g['nodes'].get(k)==v for k,v in expected['nodes'].items()) and list(g['nodes'].values()).count(GOAL)==1),'NET_NODE_ROSTER');return marks

def net_compile(q,target=None):
    c,ts=check_net(q);g=graph_for(c,q['initial']);rules={};variants={};edits={}
    for t_idx,t in enumerate(ts):
        pre,post=t['consume'],t['produce'];touch=[i for i in range(len(c)) if pre[i] or post[i]]
        domains=[range(pre[i],min(c[i],c[i]+pre[i]-post[i])+1) for i in touch]
        for j,old in enumerate(product(*domains)):
            ns={};before=[];after=[]
            for i,v in zip(touch,old):
                w=v-pre[i]+post[i];p=place(i);a=count(i,v);b=count(i,w)
                for k in (p,a,b):ns[k]=g['nodes'][k]
                before.append([p,'mark',a]);after.append([p,'mark',b])
            r=f't{t_idx:02}_v{j:03}';rules[r]={'lhs':{'nodes':ns,'edges':sorted(before)},'rhs':{'nodes':dict(ns),'edges':sorted(after)}};variants[r]=t['id'];need(len(rules)<=256,'NET_RULE_BOUND')
    types=set(g['nodes'].values())|{SENTINEL,GOAL}
    if target is not None:
        need(len(target)==len(c) and all(0<=v<=k for v,k in zip(target,c)),'NET_TARGET');tg=graph_for(c,target);keys={e[0] for e in tg['edges']}|{e[2] for e in tg['edges']};ns={k:tg['nodes'][k] for k in keys}
        rules['witness_goal']={'lhs':{'nodes':ns,'edges':tg['edges']},'rhs':{'nodes':dict(ns,goal_marker=GOAL),'edges':tg['edges']}};edits['witness_goal']=[]
    rel={'mark':sorted([[f'place:{i}',f'count:{i}:{v}'] for i,k in enumerate(c) for v in range(k+1)])};m=base(q['id'],types,g['nodes'],g['edges'],rules,relations=rel,edits=edits);validate(m)
    return {'source_root':digest(q),'model':m,'variants':variants,'goal_type':GOAL if target is not None else SENTINEL,'authority_effect':'NONE'}

def subject(m,guards=None):
    e=rt.lower({'projection':compile_model(m),'guards':guards or {}});return {'executable':e,'expected_root':e['executable_root']}
def verified(q):
    o=rt.execute(q);v={'request':q,'occurrence':o,'expected_root':q['expected_root'],'expected_request_root':digest(q),'expected_head':o['head'],'expected_occurrence_root':o['occurrence_root']};return v,verification.replay(v)
def oracle(q):
    initial=tuple(q['initial']);cap=q['capacity'];todo=deque([initial]);seen={initial};edges=set();blocked=set();distance={initial:0}
    while todo:
        a=todo.popleft()
        for t in q['transitions']:
            if any(x<y for x,y in zip(a,t['consume'])):continue
            b=tuple(x-y+z for x,y,z in zip(a,t['consume'],t['produce']))
            if any(x>y for x,y in zip(b,cap)):blocked.add((a,t['id']));continue
            edges.add((a,t['id'],b))
            if b not in seen:seen.add(b);distance[b]=distance[a]+1;todo.append(b)
    return seen,edges,blocked,distance

def net_witness(q):
    shape('net-witness-request',q);net=q['net'];target=q['target'];p=net_compile(net,target);s=subject(p['model']);pl=optimized.plan(dict(s,goal_type=GOAL));out={'source_root':p['source_root'],'target':target,'search':pl,'verified':None,'replay':None,'standing':'HELD' if pl['standing']=='INCOMPLETE' else 'NO_PATH_IN_DECLARED_GRAPH','authority_effect':'NONE'}
    if pl['standing']=='GOAL_FOUND':
        v,r=verified(dict(s,plan=pl['plan'],actions=pl['actions']));need(v['occurrence']['termination']=='GOAL_REACHED','NET_WITNESS_TERMINATION');need(decode(net['capacity'],v['occurrence']['final']['graph'])==target,'NET_WITNESS_TARGET');out.update(verified=v,replay=r,standing='WITNESSED_MARKING')
    if pl['standing']=='NO_PATH_IN_DECLARED_GRAPH':
        need(tuple(target) not in oracle(net)[0],'NET_NEGATIVE_CORRESPONDENCE')
    return out

def net_analyze(q):
    p=net_compile(q);s=subject(p['model']);req=dict(s,goal_type=SENTINEL);ref=rt.topology(req);opt=optimized.topology(req);need(ref==opt,'NET_REFERENCE_CORRESPONDENCE')
    states,edges,blocked,dist=oracle(q);m=p['model'];roots={}
    for x in states:
        state={'graph':graph_for(q['capacity'],x),'active':m['active'],'ceiling':m['ceiling'],'epoch':0};roots[digest(state)]=x
    need(all(v['root'] in roots for v in opt['states']),'NET_UNEXPECTED_STATE');rows=[roots[v['root']] for v in opt['states']];observed={(rows[i],p['variants'][a['rule']],rows[j]) for i,j,a in opt['edges']};need(observed<=edges and len(observed)==len(opt['edges']),'NET_UNEXPECTED_EDGE_OR_MULTIPLICITY');complete=opt['complete'];need(not complete or (set(rows)==states and observed==edges),'NET_ORACLE_MISMATCH')
    dead=sorted(x for x in states if not any(a==x for a,_,_ in edges));target=list(max(dist,key=lambda x:(dist[x],x)));w=net_witness({'net':q,'target':target}) if complete else None
    # Goal-augmented exploration may exhaust a distinct budget; keep that hold visible.
    return {'source_root':p['source_root'],'model_root':s['executable']['projection']['model_root'],'executable_root':s['expected_root'],'standing':'BOUNDED_ORACLE_CORRESPONDENCE' if complete else 'HELD','complete':complete,'cutoffs':opt['cutoffs'],'places':q['places'],'states':[list(x) for x in rows],'edges':[[list(a),t,list(b)] for a,t,b in sorted(observed)],'oracle_state_count':len(states),'oracle_edge_count':len(edges),'capacity_blocked':[[list(a),t] for a,t in sorted(blocked)],'deadlocks':[list(x) for x in dead],'compiled_rules':len(p['variants']),'match_work':opt['match_work'],'topology':opt,'witness':w,'authority_effect':'NONE'}

def net(name,places,cap,initial,transitions):return {'id':name,'places':places,'capacity':cap,'initial':initial,'transitions':[{'id':t,'consume':a,'produce':b} for t,a,b in transitions]}
NETS={
 'chip-blocked':net('chip_blocked',['left','middle','right'],[3,3,2],[2,3,0],[('fire_left',[2,0,0],[0,2,0]),('fire_middle',[0,3,0],[2,0,1]),('fire_right',[0,0,1],[0,1,0])]),
 'chip-relaxed':net('chip_relaxed',['left','middle','right'],[4,4,2],[2,3,0],[('fire_left',[2,0,0],[0,2,0]),('fire_middle',[0,3,0],[2,0,1]),('fire_right',[0,0,1],[0,1,0])]),
 'petri-conflict':net('petri_conflict',['input','left','right'],[2,1,1],[2,1,0],[('left',[1,0,0],[0,1,0]),('right',[1,0,0],[0,0,1]),('drain_left',[0,1,0],[1,0,0]),('drain_right',[0,0,1],[1,0,0])]),
 'petri-source':net('petri_source',['input','output'],[2,2],[0,0],[('source',[0,0],[1,0]),('move',[1,0],[0,1]),('sink',[0,1],[0,0])]),
 'configuration-admitted':net('configuration_admitted',['role','binding','scope','candidate','receipt'],[1]*5,[1,1,1,0,0],[('derive_candidate',[1,1,1,0,0],[1,1,1,1,0]),('record_candidate',[0,0,0,1,0],[0,0,0,1,1])]),
 'configuration-revoked':net('configuration_revoked',['role','binding','scope','candidate','receipt'],[1]*5,[1,0,1,0,0],[('derive_candidate',[1,1,1,0,0],[1,1,1,1,0]),('record_candidate',[0,0,0,1,0],[0,0,0,1,1])]),
 'knowledge-alternatives':net('knowledge_alternatives',['definition','evidence_a','evidence_b','supported','next_question'],[1]*5,[1,1,1,0,0],[('support_a',[1,1,0,0,0],[1,1,0,1,0]),('support_b',[1,0,1,0,0],[1,0,1,1,0]),('derive_question',[0,0,0,1,0],[0,0,0,1,1])]),
 'knowledge-one-withdrawn':net('knowledge_one_withdrawn',['definition','evidence_a','evidence_b','supported','next_question'],[1]*5,[1,0,1,0,0],[('support_a',[1,1,0,0,0],[1,1,0,1,0]),('support_b',[1,0,1,0,0],[1,0,1,1,0]),('derive_question',[0,0,0,1,0],[0,0,0,1,1])]),
 'knowledge-both-withdrawn':net('knowledge_both_withdrawn',['definition','evidence_a','evidence_b','supported','next_question'],[1]*5,[1,0,0,0,0],[('support_a',[1,1,0,0,0],[1,1,0,1,0]),('support_b',[1,0,1,0,0],[1,0,1,1,0]),('derive_question',[0,0,0,1,0],[0,0,0,1,1])]),
 'migration-unknown':net('migration_unknown',['unknown','reconciliation_evidence','reconciled','target_ready','candidate'],[1]*5,[1,0,0,1,0],[('reconcile',[1,1,0,0,0],[0,1,1,0,0]),('propose',[0,0,1,1,0],[0,0,1,1,1])]),
 'migration-reconciled':net('migration_reconciled',['unknown','reconciliation_evidence','reconciled','target_ready','candidate'],[1]*5,[1,1,0,1,0],[('reconcile',[1,1,0,0,0],[0,1,1,0,0]),('propose',[0,0,1,1,0],[0,0,1,1,1])])}
GEOMETRY={'geometry-positive-low':('1.414213562373095',8,True),'geometry-positive-high':('1.414213562373095',128,True),'geometry-negative-high':('1.4142135623730951',128,True),'geometry-no-alternative':('1.414213562373095',8,False)}
CASES=sorted(list(NETS)+list(GEOMETRY)+['adaptive-recovery'])
def replacement(a,b):return {'lhs':{'nodes':{'x':a},'edges':[]},'rhs':{'nodes':{'y':b},'edges':[]}}
def geometry(case):
    value,bits,detour=GEOMETRY[case];nodes={};a={'op':'sqrt','args':[],'value':'2'};b={'op':'rat','args':[],'value':str(Fraction(value))};nodes[digest(a)]=a;nodes[digest(b)]=b;c={'op':'sub','args':[digest(a),digest(b)]};nodes[digest(c)]=c
    rules={'direct':replacement('Start','Goal')}
    if detour:rules.update({'detour':replacement('Start','Detour'),'finish':replacement('Detour','Goal')})
    m=base(case.replace('-','_'),['Start','Detour','Goal'],{'start':'Start'},[],rules,expressions={'clearance':{'root':digest(c),'nodes':nodes}});return m,{'direct':{'expression':'clearance','request':{'kind':'sign','strategy':'interval','bits':8,'budget':bits},'sign':1}}
def route_case(case):
    m,g=geometry(case);s=subject(m,g);top=optimized.topology(dict(s,goal_type='Goal'));pl=optimized.plan(dict(s,goal_type='Goal'))
    if pl['standing']=='GOAL_FOUND':w,r=verified(dict(s,plan=pl['plan'],actions=pl['actions']));need(w['occurrence']['termination']=='GOAL_REACHED','ROUTE_WITNESS')
    else:
        p={'schema':'mosaic.cgre.planning-ir.v0.1','model_root':s['executable']['projection']['model_root'],'goal_type':'Goal','candidate_rules':['direct'],'status':'PROPOSED','authority_effect':'NONE'};w,r=verified(dict(s,plan=p,actions=[{'rule':'direct','match':{'x':'start'}}]))
    return {'standing':'ROUTE_FOUND' if pl['standing']=='GOAL_FOUND' else 'HELD','topology':top,'verified':w,'replay':r,'route':pl['plan']['candidate_rules'] if pl['plan'] else [],'clearance_sign_oracle':(1 if Fraction(GEOMETRY[case][0])**2<2 else -1),'authority_effect':'NONE'}
def adaptive():
    rules={'fail':replacement('Running','Failed'),'isolate':replacement('Failed','Isolated'),'unlock':{'lhs':{'nodes':{'x':'Isolated'},'edges':[]},'rhs':{'nodes':{'x':'Isolated'},'edges':[]}},'restore':replacement('Isolated','Restored')};m=base('adaptive_recovery',['Running','Failed','Isolated','Restored'],{'start':'Running'},[],rules,edits={'fail':['isolate'],'isolate':['unlock'],'unlock':['restore']},active=['fail'],ceiling=['fail','isolate','unlock']);s=subject(m);pl=optimized.plan(dict(s,goal_type='Isolated'));need(pl['standing']=='GOAL_FOUND','ADAPTIVE_ISOLATION');q=dict(s,plan=pl['plan'],actions=pl['actions']);v,r=verified(q);need(v['occurrence']['termination']=='GOAL_REACHED','ADAPTIVE_WITNESS');last=next(k for k,t in v['occurrence']['final']['graph']['nodes'].items() if t=='Isolated');p=deepcopy(pl['plan']);p['candidate_rules'].append('unlock');p['goal_type']='Restored';u,z=verified(dict(s,plan=p,actions=pl['actions']+[{'rule':'unlock','match':{'x':last}}]));need(u['occurrence']['termination']=='EDIT_EXCEEDS_CEILING','ADAPTIVE_CEILING');need(u['occurrence']['events'][-1]['before']==u['occurrence']['events'][-1]['after'],'ADAPTIVE_ATOMIC');proposal=verification.propose({'verified':v,'proposed_ceiling':sorted(rules)})
    return {'standing':'HELD_EXTERNAL_APPROVAL','isolation':v,'isolation_replay':r,'refused_activation':u,'replay':z,'proposal':proposal,'authority_effect':'NONE'}
def app_run(q):
    shape('application-request',q);case=q['case'];need(case in CASES,'APP_UNKNOWN')
    if case in NETS:result=net_analyze(deepcopy(NETS[case]));kind='bounded-net'
    elif case in GEOMETRY:result=route_case(case);kind='precision-route'
    else:result=adaptive();kind='adaptive-workflow'
    return {'case':case,'kind':kind,'result':result,'authority_effect':'NONE','claim_boundary':'LOCAL_APPLICATION_FIXTURE'}
