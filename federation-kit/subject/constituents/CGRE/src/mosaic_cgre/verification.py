"""Separate transition replay, using original CRC raw rewrite and counter invariant.
Compiler correspondence uses shared lowering; not a proof of compiler correctness.
Verifier checks external pins, not their issuer or authority.
"""
from copy import deepcopy
from .model import need, digest, shape, check_plan
from .runtime import bind, GENESIS
from ._reference import core
from ._reference.check_precision import verify as check_numeric, EXPECTED_POLICY
from ._reference.realize import execute as reproduce_numeric


def replay(req):
    shape('verify-request',req);request=req['request'];shape('execute-request',request);e,m=bind(request);o=req['occurrence']
    need(req['expected_root']==e['executable_root'] and req['expected_request_root']==digest(request) and req['expected_head']==o['head'] and req['expected_occurrence_root']==o['occurrence_root'],'REPLAY_EXTERNAL_PINS')
    check_plan(request['plan'],m);need(request['plan']['candidate_rules']==[a['rule'] for a in request['actions']],'PLAN_ACTIONS_MISMATCH')
    cs=o['guard_records'];need(set(cs)==set(e['guards']),'GUARD_SET')
    for k,g in e['guards'].items():
        d=m['expressions'][g['expression']];standing=check_numeric(d,cs[k],digest(EXPECTED_POLICY),digest(d),digest(g['request']))
        if standing=='HELD':need(cs[k]==reproduce_numeric(d,g['request']),'HELD_NUMERIC_CORRESPONDENCE')
    c={k:m[k] for k in ('profile','types','relations','pc_labels','halt_labels','rules')}
    c.update(version='CRC-R0-B1',allowed=m['ceiling']);core.validate_constitution(c)
    s={'graph':deepcopy(m['initial']),'active':list(m['active']),'ceiling':list(m['ceiling']),'epoch':m['initial_epoch']}
    init=digest(s);head=GENESIS;used=0;events=[];termination=None
    for a in request['actions']:
        work=1+len(a['match'])
        if used+work>m['limits']['match_candidates']:termination='MATCH_BUDGET';break
        used+=work;r=a['rule'];before=digest(s);out=s;fresh={};status='HELD'
        if m['profile']=='counter' and core.counter_observe(s['graph'],c)[0] in m['halt_labels']:reason='TERMINAL_STATE'
        elif r not in s['active']:reason='INACTIVE_RULE'
        else:
            try:
                # Original CRC independently applies source graph rules, not executable instructions.
                g,f=core.rewrite(s['graph'],m['rules'][r],a['match'])
                active=m['edits'].get(r,s['active'])
                if not set(active)<=set(s['ceiling']):reason='EDIT_EXCEEDS_CEILING'
                else:
                    # Match reference reason vocabulary for counter invariant failures.
                    from .model import check_counter, Refusal
                    need(len(g['nodes'])<=4096 and len(g['edges'])<=16384,'GRAPH_LIMIT')
                    core.validate_graph(g,c,invariant=False)
                    if m['profile']=='counter':
                        try:core.counter_observe(g,c)
                        except core.Refusal:
                            check_counter(g,m);raise
                    v=cs[r]['result'] if r in cs else None
                    if v is not None and v['standing'] not in ('EXACT','ENCLOSURE'):reason='GUARD_UNRESOLVED'
                    elif v is not None and v['sign']!=e['guards'][r]['sign']:reason='GUARD_EXCLUDED'
                    else:out={'graph':g,'active':list(active),'ceiling':s['ceiling'],'epoch':s['epoch']};status='APPLIED';reason='OK';fresh=f
            except (ValueError,) as err:reason=str(err)
        b={'seq':len(events),'prev':head,'executable_root':e['executable_root'],'before':before,'after':digest(out),'action':a,'standing':status,'reason':reason,'fresh':fresh,'guard_root':cs[r]['receipt'] if r in cs else None}
        head=digest(b);events.append(dict(b,receipt=head));s=out
        if status!='APPLIED':termination=reason;break
    if termination is None:termination='GOAL_REACHED' if request['plan']['goal_type'] in s['graph']['nodes'].values() else 'GOAL_NOT_REACHED'
    b={'schema':'mosaic.cgre.occurrence.v0.1','executable_root':e['executable_root'],'request_root':digest(request),'initial_root':init,'events':events,'guard_records':cs,'final':s,'final_root':digest(s),'head':head,'match_work':used,'termination':termination,'authority_effect':'NONE'}
    need(o==dict(b,occurrence_root=digest(b)),'OCCURRENCE_MISMATCH')
    return {'standing':'LOCAL_REPLAY_CORRESPONDENCE','events':len(events),'final_root':digest(s),'head':head,'occurrence_root':o['occurrence_root'],'termination':termination,'authority_effect':'NONE'}


def verify_numeric(req):
    shape('verify-numeric-request',req);e,m=bind(req);name=req['expression'];need(name in m['expressions'],'EXPRESSION_UNKNOWN');d=m['expressions'][name];q=req['request'];shape('numeric-request',q);need(q['bits']<=q['budget']<=m['limits']['precision_bits'],'PRECISION_LIMIT')
    r=req['receipt'];need(r['receipt']==req['expected_receipt_root'],'NUMERIC_PIN')
    s=check_numeric(d,r,digest(EXPECTED_POLICY),digest(d),digest(q))
    if s in ('HELD','DIAGNOSTIC_ONLY'):need(r==reproduce_numeric(d,q),'NONCLAIM_CORRESPONDENCE')
    return {'standing':s,'receipt_root':r['receipt'],'authority_effect':'NONE','claim_boundary':'CERTIFICATE_ONLY_NO_AUTHORITY'}


def propose(req):
    shape('revision-request',req);verified=replay(req['verified']);v=req['verified'];e=v['request']['executable'];m=e['projection']['model'];o=v['occurrence'];s=o['final'];ceiling=req['proposed_ceiling']
    need(ceiling==sorted(set(ceiling)) and set(s['active'])<=set(ceiling)<=set(m['rules']),'REVISION_SCOPE')
    b={'schema':'mosaic.cgre.revision-proposal.v0.1','executable_root':e['executable_root'],'parent_state':verified['final_root'],'parent_head':verified['head'],'parent_occurrence':verified['occurrence_root'],'from_epoch':s['epoch'],'to_epoch':s['epoch']+1,'proposed_ceiling':ceiling,'standing':'HELD_EXTERNAL_APPROVAL','authority_effect':'NONE'}
    return dict(b,proposal_root=digest(b))


def evidence(req):
    verified=replay(req);e=req['request']['executable'];o=req['occurrence']
    b={'schema':'mosaic.cgre.evidence-ir.v0.1','subject_root':e['executable_root'],'policy_root':digest({'model_policy':e['projection']['domains']['policy'],'guards':e['guards']}),'operation':'execute','input_root':digest(req['request']),'output_root':verified['occurrence_root'],'standing':'OBSERVED' if o['termination']=='GOAL_REACHED' else 'HELD','authority_effect':'NONE','claim_boundary':'LOCAL_CONSTRUCTION_ONLY'}
    return dict(b,record_root=digest(b))
