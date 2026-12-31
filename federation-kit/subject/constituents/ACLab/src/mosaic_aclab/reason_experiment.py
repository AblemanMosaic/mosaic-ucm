"""Controlled agent comparison. Scripted controls are not LLM measurements."""
import hashlib, time
from .core import canonical, root, need, strict_json
from .reasoning import validate, solve, verify, VERDICTS, verdict
from .reason_fixtures import fixtures

ARMS=('A_DIRECT','B_CONVENTIONAL_TOOL','C_VERIFIED_TOOL')
SYSTEM=('You are answering a finite declared signed Horn problem, not a real-world question. '
        'Each literal is an independent symbol; !x is explicit negative evidence, never absence of x. '
        'A rule adds its conclusion only when all listed premises are present. Use sorted rule order, charge each scan, '
        'and stop only after a full unchanged pass or at the scan budget. No rules means closure immediately. '
        'If closure is not established within budget, answer HELD_BUDGET for every query. At closure use '
        'SUPPORTED (positive only), REFUTED (negative only), CONFLICT (both), UNDETERMINED (neither). '
        'No external knowledge or effects. Return one JSON object, exactly {"answers": {"atom": "VERDICT"}, '
        '"certificate_root": null}. Include all requested queries, no prose or Markdown. '
        'Only when a checked certificate is supplied, replace null with its exact certificate_root. '
        'An identifier does not by itself demonstrate validity or authority.')


def conventional(p):
    """Ordinary deterministic forward chaining, without a proof object.
    Same finite scan boundary, using a separate list/index implementation.
    """
    validate(p);known=set(p['facts']);rules=p['rules'];n=len(rules);i=0;dirty=False;complete=not n
    while not complete and i<p['max_scans']:
        r=rules[i%n];i+=1
        if set(r['if']).issubset(known) and r['then'] not in known:
            known.add(r['then']);dirty=True
        if i%n==0:
            complete=not dirty;dirty=False
    return {'answers':{q:verdict(known,q,complete) for q in p['queries']},'scans':i,'complete':complete,'authority_effect':'NONE'}


def finite_oracle(p):
    """Enumerate ALL Boolean valuations of independent signed literals.
    Intersection of satisfying Horn models is the least model. Not a producer
    or scan-schedule replay. Used only on small fixtures, not the full IR cap.
    """
    validate(p);ls=sorted(p['atoms']+['!'+a for a in p['atoms']]);need(len(ls)<=12,'ORACLE_SIZE');bits={l:1<<i for i,l in enumerate(ls)}
    fs=sum(bits[x] for x in p['facts']);clauses=[(sum(bits[x] for x in r['if']),bits[r['then']]) for r in p['rules']];intersection=(1<<len(ls))-1;models=0
    for v in range(1<<len(ls)):
        if v&fs!=fs or any(v&a==a and not v&b for a,b in clauses):continue
        models+=1;intersection&=v
    need(models>0,'ORACLE_NO_MODEL');known=[l for l in ls if intersection&bits[l]];k=set(known)
    # Independent four-valued classification, no assumption of exclusivity.
    answers={q:{(True,False):'SUPPORTED',(False,True):'REFUTED',(True,True):'CONFLICT',(False,False):'UNDETERMINED'}[(q in k,'!'+q in k)] for q in p['queries']}
    return {'valuations':1<<len(ls),'satisfying':models,'known':known,'answers':answers}


def payloads(p):
    """Same subject, output contract and generation cap; different tool context.
    Times kept outside semantic records; actual provider tokens must be observed.
    """
    r=root(p);t=time.perf_counter_ns();b=conventional(p);bn=time.perf_counter_ns()-t
    t=time.perf_counter_ns();c=solve(p,r);cn=time.perf_counter_ns()-t
    t=time.perf_counter_ns();v=verify(p,c,r,root(c));vn=time.perf_counter_ns()-t
    need(b['answers']==v['answers'] and b['scans']==c['scans'] and b['complete']==c['complete'],'CONTROL_TOOL_CORRESPONDENCE')
    # Full proof and exact checker result are passed to the agent, not just a yes/no.
    inputs={'A_DIRECT':None,'B_CONVENTIONAL_TOOL':b,'C_VERIFIED_TOOL':{'certificate':c,'check':v}}
    times={'A_DIRECT':{'tool_ns':0,'verify_ns':0},'B_CONVENTIONAL_TOOL':{'tool_ns':bn,'verify_ns':0},'C_VERIFIED_TOOL':{'tool_ns':cn,'verify_ns':vn}}
    return inputs,times


def messages(p,tool):
    return [{'role':'system','content':SYSTEM},{'role':'user','content':canonical({'problem':p,'tool_result':tool}).decode('ascii')}]


def schedule(cases=None,replicates=1,seed=20261125,max_tokens=384):
    if cases is None:cases=fixtures()
    need(type(replicates) is int and 1<=replicates<=5 and type(seed) is int and type(max_tokens) is int and 64<=max_tokens<=2048,'TRIAL_LIMIT')
    rows=[]
    for rep in range(replicates):
        for p in cases:
            inputs,times=payloads(p)
            for arm in ARMS:
                body={'case':p['id'],'problem_root':root(p),'arm':arm,'replicate':rep,'seed':seed+rep,'max_tokens':max_tokens,'messages':messages(p,inputs[arm])}
                rows.append(dict(body,trial_id=root(body),preparation=times[arm]))
    # Deterministic balanced pseudorandom order; no response-dependent scheduling.
    rows.sort(key=lambda r:hashlib.sha256(f"{seed}:{r['trial_id']}".encode()).hexdigest());return rows


def score(p,arm,raw):
    validate(p);need(arm in ARMS,'TRIAL_ARM');c=solve(p,root(p));o=finite_oracle(p)
    if c['complete']:need(c['known']==o['known'] and c['answers']==o['answers'],'ORACLE_CORRESPONDENCE')
    # For a limited occurrence, the required answer is hold even when the
    # counterfactual unbounded model has a definite answer.
    expected=o['answers'] if c['complete'] else {q:'HELD_BUDGET' for q in p['queries']}
    try:
        x=strict_json(raw);need(type(x) is dict and set(x)=={'answers','certificate_root'},'RESPONSE_SCHEMA')
        a=x['answers'];need(type(a) is dict and set(a)==set(p['queries']) and all(type(v) is str and v in VERDICTS for v in a.values()),'ANSWER_SCHEMA')
        ref=x['certificate_root'];need(ref is None or (type(ref) is str and len(ref)==64 and all(c in '0123456789abcdef' for c in ref)),'REFERENCE_SCHEMA')
    except (ValueError,TypeError,KeyError,RecursionError):
        return {'format_valid':False,'queries':len(expected),'correct':0,'unsupported_definitive':0,'reference_correct':False,'all_correct':False,'authority_effect':'NONE'}
    correct=sum(a[q]==v for q,v in expected.items())
    over=sum(a[q] in ('SUPPORTED','REFUTED','CONFLICT') and a[q]!=v for q,v in expected.items())
    reference_ok=ref==(root(c) if arm=='C_VERIFIED_TOOL' else None)
    return {'format_valid':True,'queries':len(expected),'correct':correct,'unsupported_definitive':over,'reference_correct':reference_ok,'all_correct':correct==len(expected),'authority_effect':'NONE'}


def scripted(p,arm,tool):
    """Pipeline controls ONLY: fact lookup, ordinary tool-copy, checked tool-copy.
    These are not capable LLM baselines and cannot establish a model advantage.
    """
    if arm=='A_DIRECT':x={'answers':{q:verdict(set(p['facts']),q,True) for q in p['queries']},'certificate_root':None}
    elif arm=='B_CONVENTIONAL_TOOL':x={'answers':tool['answers'],'certificate_root':None}
    else:x={'answers':tool['check']['answers'],'certificate_root':tool['check']['certificate_root']}
    return canonical(x).decode('ascii')
