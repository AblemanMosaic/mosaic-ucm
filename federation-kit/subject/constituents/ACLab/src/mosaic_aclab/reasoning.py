"""Finite signed Horn reasoning: proof + closed-model certificate, no closed world.
Trusted JSON authoring boundary, not a security sandbox or natural-language parser.
"""
from .core import canonical, root, need
import re

PROFILE = 'mosaic.aclab.signed-horn.v1'
CERT = 'mosaic.aclab.reasoning-certificate.v1'
NAME = re.compile(r'[A-Za-z][A-Za-z0-9_.-]{0,47}\Z')
VERDICTS = ('SUPPORTED','REFUTED','CONFLICT','UNDETERMINED','HELD_BUDGET')


def validate(p):
    need(type(p) is dict and set(p)=={'schema','id','atoms','facts','rules','queries','max_scans','scope'},'REASON_PROBLEM_SCHEMA')
    need(p['schema']==PROFILE and p['scope']=='DECLARED_SIGNED_HORN_ONLY','REASON_PROFILE')
    need(type(p['id']) is str and NAME.fullmatch(p['id']) is not None,'REASON_ID')
    atoms=p['atoms']
    need(type(atoms) is list and 1<=len(atoms)<=16 and all(type(a) is str and NAME.fullmatch(a) for a in atoms),'REASON_ATOMS')
    need(atoms==sorted(set(atoms)),'REASON_ATOM_ORDER')
    lits=set(atoms)|{'!'+a for a in atoms}
    def ordered_subset(xs,domain,limit):
        return type(xs) is list and len(xs)<=limit and all(type(x) is str and x in domain for x in xs) and xs==sorted(set(xs))
    need(ordered_subset(p['facts'],lits,32),'REASON_FACTS')
    need(ordered_subset(p['queries'],set(atoms),8) and p['queries'],'REASON_QUERIES')
    need(type(p['max_scans']) is int and 1<=p['max_scans']<=4096,'REASON_BUDGET')
    rules=p['rules'];need(type(rules) is list and len(rules)<=64,'REASON_RULES')
    ids=[]
    for r in rules:
        need(type(r) is dict and set(r)=={'id','if','then'},'REASON_RULE_SCHEMA')
        need(type(r['id']) is str and NAME.fullmatch(r['id']) is not None,'REASON_RULE_ID')
        need(ordered_subset(r['if'],lits,8) and type(r['then']) is str and r['then'] in lits,'REASON_RULE_LITERALS')
        ids.append(r['id'])
    need(ids==sorted(set(ids)),'REASON_RULE_ORDER')
    return p


def bind(p,expected):
    validate(p);need(root(p)==expected,'REASON_PROBLEM_PIN');return p


def verdict(known,q,complete):
    if not complete:return 'HELD_BUDGET'
    pos,neg=q in known,'!'+q in known
    return 'CONFLICT' if pos and neg else 'SUPPORTED' if pos else 'REFUTED' if neg else 'UNDETERMINED'


def solve(p,expected):
    bind(p,expected)
    known=set(p['facts']);proof=[];scans=0;complete=False
    # No rules implies immediate closure. Otherwise only a full unchanged pass
    # proves termination under this schedule. Charge every inspected rule.
    if not p['rules']:complete=True
    while not complete and scans<p['max_scans']:
        changed=False
        for r in p['rules']:
            if scans==p['max_scans']:break
            scans+=1
            if r['then'] not in known and all(x in known for x in r['if']):
                known.add(r['then']);changed=True
                proof.append({'scan':scans,'rule':r['id'],'literal':r['then']})
        else:
            if not changed:complete=True
    answers={q:verdict(known,q,complete) for q in p['queries']}
    return {'schema':CERT,'problem_root':expected,'known':sorted(known),'proof':proof,
            'scans':scans,'complete':complete,'answers':answers,'authority_effect':'NONE'}


def verify(p,c,expected,expected_certificate):
    """Proof validity + closed set imply exact least fixed point independently.
    Also check the bounded deterministic scan ledger; never trust a claimed hold.
    """
    bind(p,expected);need(root(c)==expected_certificate,'REASON_CERTIFICATE_PIN')
    need(type(c) is dict and set(c)=={'schema','problem_root','known','proof','scans','complete','answers','authority_effect'} and c['schema']==CERT and c['problem_root']==expected and c['authority_effect']=='NONE','REASON_CERTIFICATE_SCHEMA')
    n=c['scans'];complete=c['complete'];proof=c['proof'];rules=p['rules'];by={r['id']:r for r in rules}
    need(type(n) is int and 0<=n<=p['max_scans'] and type(complete) is bool and type(proof) is list and len(proof)<=2*len(p['atoms']),'REASON_LEDGER')
    reached=set(p['facts']);last=0
    # Proof checker does not call the producer or search for a proof.
    for step in proof:
        need(type(step) is dict and set(step)=={'scan','rule','literal'} and type(step['scan']) is int and last<step['scan']<=n and type(step['rule']) is str and step['rule'] in by,'REASON_PROOF_STEP')
        rule=by[step['rule']];h=rule['then'];need(step['literal']==h and h not in reached and set(rule['if'])<=reached,'REASON_PROOF_INVALID')
        reached.add(h);last=step['scan']
    need(c['known']==sorted(reached),'REASON_KNOWN_MISMATCH')
    if complete:need(all(not set(r['if'])<=reached or r['then'] in reached for r in rules),'REASON_NOT_CLOSED')
    else:need(n==p['max_scans'],'REASON_HOLD_NOT_BUDGET')
    # Audit the work schedule separately from the mathematical certificate.
    ledger=set(p['facts']);at={s['scan']:s for s in proof};changed=False;ended=not rules
    need(bool(rules) or n==0,'REASON_EMPTY_LEDGER')
    for i in range(1,n+1):
        need(not ended,'REASON_SCANS_AFTER_CLOSURE');r=rules[(i-1)%len(rules)]
        enabled=r['then'] not in ledger and set(r['if'])<=ledger
        need((i in at)==enabled,'REASON_SCAN_MISMATCH')
        if enabled:
            need(at[i]['rule']==r['id'],'REASON_SCAN_RULE');ledger.add(r['then']);changed=True
        if i%len(rules)==0:
            ended=not changed;changed=False
    need(ended==complete and ledger==reached,'REASON_COMPLETION_MISMATCH')
    need(c['answers']=={q:verdict(reached,q,complete) for q in p['queries']},'REASON_ANSWER_MISMATCH')
    return {'schema':'mosaic.aclab.reasoning-check.v1','standing':'CHECKED_EXACT_CLOSURE' if complete else 'CHECKED_PARTIAL_NO_VERDICT','problem_root':expected,'certificate_root':expected_certificate,'answers':c['answers'],'authority_effect':'NONE'}


def model_for(p,expected):
    """Translate each signed literal to a unique absent/present marker type.
    No implicit negation: 'absent x' is not the literal '!x'.
    A rule replaces precisely one absent marker, retaining premise markers.
    """
    bind(p,expected);ls=sorted(p['atoms']+['!'+a for a in p['atoms']]);mapping={l:f'L{i:02d}' for i,l in enumerate(ls)}
    types=['anchor']+sorted(t+s for t in mapping.values() for s in ('_no','_yes'))
    ns={'anchor0':'anchor'};ns.update({f'v{i:02d}':mapping[l]+('_yes' if l in p['facts'] else '_no') for i,l in enumerate(ls)})
    rules={};labels={}
    for i,r in enumerate(p['rules']):
        # Self-premise cannot add a new literal, so omit from transition rules.
        if r['then'] in r['if']:continue
        label=f'r{i:03d}';labels[r['id']]=label
        pre={f'p{j:02d}':mapping[l]+'_yes' for j,l in enumerate(r['if'])}
        rules[label]={'lhs':{'nodes':dict(pre,old=mapping[r['then']]+'_no'),'edges':[]},'rhs':{'nodes':dict(pre,new=mapping[r['then']]+'_yes'),'edges':[]}}
    m={'schema':'mosaic.cgre.semantic-ir.v0.1','model_id':'reason_'+p['id'],'model_version':'0.1','profile':'graph','authority_mode':'STANDALONE_CANDIDATE','types':sorted(types),'relations':{},'rules':rules,'initial':{'nodes':ns,'edges':[]},'active':sorted(rules),'ceiling':sorted(rules),'edits':{},'initial_epoch':0,'expressions':{},'pc_labels':[],'halt_labels':[],'invariants':['ACTIVE_SUBSET_CEILING','ATOMIC_REWRITE','TYPED_GRAPH'],'limits':{'steps':max(1,len(ls)+1),'states':512,'match_candidates':100000,'precision_bits':128},'observation':{'identity':'EXACT_LABELS','topology':'REACHABILITY_UPPER_SETS'},'evidence_policy':{'approval_mode':'EXTERNAL_ONLY','external_effects':False,'numeric_standings':['EXACT','ENCLOSURE','DIAGNOSTIC_ONLY','HELD'],'transition_receipts':True}}
    return m,mapping,labels


def compile_problem(p,expected):
    from mosaic_cgre import model,runtime
    m,mapping,labels=model_for(p,expected)
    e=runtime.lower({'projection':model.compile_model(m),'guards':{}})
    return {'schema':'mosaic.aclab.reasoning-lowering.v1','problem_root':expected,'literal_types':mapping,'rule_labels':labels,'executable':e,'authority_effect':'NONE'}


def execution_request(p,c,expected,expected_certificate):
    # Only a checked complete or partial proof may be replayed; partial proof
    # never authorizes a query verdict. Anchor goal is merely an execution
    # protocol sentinel; independently inspect every literal in final state.
    checked=verify(p,c,expected,expected_certificate);lower=compile_problem(p,expected);e=lower['executable'];m=e['projection']['model'];mapping=lower['literal_types'];labels=lower['rule_labels'];by={r['id']:r for r in p['rules']};nodes=dict(m['initial']['nodes']);actions=[]
    for s in c['proof']:
        r=by[s['rule']];label=labels[r['id']];ins=e['instructions'][label];inv={t:n for n,t in nodes.items()}
        match={v:inv[t] for v,t in ins['variables']};actions.append({'rule':label,'match':match})
        i=0
        while f'n{i}' in nodes:i+=1
        del nodes[match['old']];nodes[f'n{i}']=mapping[r['then']]+'_yes'
    req={'executable':e,'expected_root':e['executable_root'],'plan':{'schema':'mosaic.cgre.planning-ir.v0.1','model_root':e['projection']['model_root'],'goal_type':'anchor','candidate_rules':[a['rule'] for a in actions],'status':'PROPOSED','authority_effect':'NONE'},'actions':actions}
    return req, lower, checked


def execute(p,c,expected,expected_certificate,*,binary=None,binary_sha256=None):
    from mosaic_cgre import runtime,verification,model,native_runtime
    req,lower,checked=execution_request(p,c,expected,expected_certificate)
    er=req['expected_root'];rr=model.digest(req)
    if binary is None:
        need(binary_sha256 is None,'REASON_BINARY_PAIR');o=runtime.execute(req)
    else:
        need(binary_sha256 is not None,'REASON_BINARY_PAIR');o=native_runtime.invoke('execute',req,binary=binary,binary_sha256=binary_sha256,pins=[er,rr])
    v={'request':req,'occurrence':o,'expected_root':er,'expected_request_root':rr,'expected_head':o['head'],'expected_occurrence_root':o['occurrence_root']}
    pins=[er,rr,o['head'],o['occurrence_root']]
    replay=verification.replay(v)
    if binary is not None:need(native_runtime.invoke('replay',v,binary=binary,binary_sha256=binary_sha256,pins=pins)==replay,'REASON_NATIVE_REPLAY')
    # Separate correspondence check, including exactly one marker per literal.
    expected_types=['anchor']+sorted(t+('_yes' if l in c['known'] else '_no') for l,t in lower['literal_types'].items())
    need(o['termination']=='GOAL_REACHED' and len(o['events'])==len(c['proof']) and all(ev['standing']=='APPLIED' for ev in o['events']) and sorted(o['final']['graph']['nodes'].values())==sorted(expected_types) and not o['final']['graph']['edges'],'REASON_OCCURRENCE_CORRESPONDENCE')
    return {'schema':'mosaic.aclab.reasoning-execution.v1','standing':'CHECKED_DECLARED_PROOF_EXECUTION','problem_root':expected,'certificate_root':expected_certificate,'request':req,'occurrence':o,'replay':replay,'check':checked,'authority_effect':'NONE'}


def session(p,expected,commands,max_calls):
    """Bounded deterministic agent tool dialogue; no free-form instructions.
    A derive and verify pair makes the fixed, declared query roster available.
    Records are locally chained and have no external authority.
    """
    bind(p,expected);need(type(commands) is list and len(commands)<=32 and type(max_calls) is int and 1<=max_calls<=16,'REASON_SESSION_LIMIT')
    for cmd in commands:
        need(type(cmd) is dict and cmd.get('op') in ('derive','verify','ask') and set(cmd)==({'op','query'} if cmd.get('op')=='ask' else {'op'}),'REASON_SESSION_COMMAND')
        if cmd['op']=='ask':need(type(cmd['query']) is str and cmd['query'] in p['queries'],'REASON_SESSION_QUERY')
    c=None;verified=None;head='0'*64;events=[]
    for i,cmd in enumerate(commands[:max_calls]):
        op=cmd['op'];result=None
        if op=='derive':
            if c is None:c=solve(p,expected);result={'certificate_root':root(c),'complete':c['complete']};standing='DERIVED_CANDIDATE'
            else:standing='HELD_ALREADY_DERIVED'
        elif op=='verify':
            if c is None:standing='HELD_NO_CANDIDATE'
            elif verified is not None:standing='HELD_ALREADY_CHECKED'
            else:verified=verify(p,c,expected,root(c));result=verified;standing=verified['standing']
        elif verified is None:standing='HELD_NOT_CHECKED'
        else:standing='CHECKED_QUERY';result={'query':cmd['query'],'answer':verified['answers'][cmd['query']],'certificate_root':verified['certificate_root']}
        body={'seq':i,'previous':head,'problem_root':expected,'command':cmd,'standing':standing,'result':result,'authority_effect':'NONE'}
        head=root(body);events.append(dict(body,event_root=head))
    return {'schema':'mosaic.aclab.reasoning-session.v1','problem_root':expected,'max_calls':max_calls,'processed':len(events),'unprocessed':len(commands)-len(events),'standing':'HELD_CALL_BUDGET' if len(events)<len(commands) else 'SESSION_COMPLETE','certificate':c,'checked':verified,'events':events,'head':head,'authority_effect':'NONE'}


def plan_literal(p,expected,literal,*,binary=None,binary_sha256=None):
    """Separate bounded CGRE planner. Not the signed-Horn scan-budget answer.
    The native engine conducts its own search over marker rewrites. The caller
    may compare it with a closure certificate, but must not use this separate
    budget to silently override a held reasoning occurrence.
    """
    from mosaic_cgre import runtime,model,native_runtime,verification
    lower=compile_problem(p,expected);need(type(literal) is str and literal in lower['literal_types'],'REASON_LITERAL')
    e=lower['executable'];req={'executable':e,'expected_root':e['executable_root'],'goal_type':lower['literal_types'][literal]+'_yes'}
    if binary is None:
        need(binary_sha256 is None,'REASON_BINARY_PAIR');r=runtime.search(req,True)
    else:
        need(binary_sha256 is not None,'REASON_BINARY_PAIR');r=native_runtime.invoke('plan',req,binary=binary,binary_sha256=binary_sha256,pins=[req['expected_root'],model.digest(req)])
    occurrence=None
    if r['standing']=='GOAL_FOUND':
        x={'executable':e,'expected_root':e['executable_root'],'plan':r['plan'],'actions':r['actions']}
        occurrence=runtime.execute(x) if binary is None else native_runtime.invoke('execute',x,binary=binary,binary_sha256=binary_sha256,pins=[x['expected_root'],model.digest(x)])
        v={'request':x,'occurrence':occurrence,'expected_root':x['expected_root'],'expected_request_root':model.digest(x),'expected_head':occurrence['head'],'expected_occurrence_root':occurrence['occurrence_root']}
        verification.replay(v);need(occurrence['termination']=='GOAL_REACHED' and req['goal_type'] in occurrence['final']['graph']['nodes'].values(),'REASON_PLAN_GOAL')
    return {'schema':'mosaic.aclab.reasoning-plan.v1','problem_root':expected,'literal':literal,'search_limits':e['projection']['model']['limits'],'plan':r,'occurrence':occurrence,'scope':'SEPARATE_CGRE_SEARCH_NOT_QUERY_VERDICT','authority_effect':'NONE'}
