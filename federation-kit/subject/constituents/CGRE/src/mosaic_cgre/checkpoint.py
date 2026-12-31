"""Pure bounded checkpoint/continuation protocol; storage and authority remain external.
A checkpoint is exact verified data, not a warrant. The suffix starts at the
replayed final state with the original receipt head and remaining work budget.
"""
from copy import deepcopy
from .model import canonical, digest, need, shape, check_plan
from .runtime import bind, step, Budget, Held, goal, rewrite
from .verification import replay

MAX_CHECKPOINT_BYTES=65536 # MEC G1 document bound

def prepare(req):
    shape('verify-request',req); r=replay(req); o=req['occurrence']
    body={'schema':'mosaic.cgre.checkpoint.v0.1','verified':deepcopy(req),
          'executable_root':req['expected_root'],'state_root':r['final_root'],
          'receipt_head':r['head'],'occurrence_root':r['occurrence_root'],
          'steps_used':len(o['events']),'match_work_used':o['match_work'],
          'standing':'LOCAL_REPLAY_CHECKED','authority_effect':'NONE',
          'current_use':'NOT_ESTABLISHED'}
    result=dict(body,checkpoint_root=digest(body))
    need(len(canonical(result))<=MAX_CHECKPOINT_BYTES,'CHECKPOINT_SIZE_LIMIT')
    return result

def check(req):
    shape('checkpoint-check-request',req); c=req['checkpoint']
    need(c['checkpoint_root']==req['expected_checkpoint_root'],'CHECKPOINT_PIN')
    need(c==prepare(c['verified']),'CHECKPOINT_CORRESPONDENCE')
    return {'checkpoint_root':c['checkpoint_root'],'state_root':c['state_root'],
            'receipt_head':c['receipt_head'],'standing':'LOCAL_CHECKPOINT_CORRESPONDENCE',
            'authority_effect':'NONE','current_use':'NOT_ESTABLISHED'}

def resume(req, *, rewriter=rewrite):
    shape('checkpoint-resume-request',req); c=req['checkpoint']
    check({'checkpoint':c,'expected_checkpoint_root':req['expected_checkpoint_root']})
    v=c['verified']; old=v['occurrence']; original=v['request']; e,m=bind(original)
    # A held/partial occurrence is evidence, not a continuation token. No retry of an unknown effect.
    need(old['termination'] in ('GOAL_REACHED','GOAL_NOT_REACHED') and
         len(old['events'])==len(original['actions']) and all(x['standing']=='APPLIED' for x in old['events']),
         'CHECKPOINT_NOT_CONTINUABLE')
    q=deepcopy(original); q['actions']+=deepcopy(req['actions']); q['plan']['candidate_rules']=[a['rule'] for a in q['actions']];q['plan']['goal_type']=req['goal_type']
    shape('execute-request',q);check_plan(q['plan'],m)
    certs=deepcopy(old['guard_records']); s=deepcopy(old['final']); head=old['head']; events=deepcopy(old['events']); budget=Budget(m['limits']['match_candidates']);budget.spend(old['match_work']); stop='PLAN_EXHAUSTED'
    for a in req['actions']:
        try:budget.spend(1+len(a['match']))
        except Held:stop='MATCH_BUDGET';break
        before=digest(s);out,standing,reason,fresh=step(e,m,s,a,certs,rewriter=rewriter)
        body={'seq':len(events),'prev':head,'executable_root':e['executable_root'],'before':before,'after':digest(out),'action':deepcopy(a),'standing':standing,'reason':reason,'fresh':fresh,'guard_root':certs[a['rule']]['receipt'] if a['rule'] in certs else None}
        head=digest(body);events.append(dict(body,receipt=head));s=out
        if standing!='APPLIED':stop=reason;break
    if stop=='PLAN_EXHAUSTED':stop='GOAL_REACHED' if goal(s,q['plan']['goal_type']) else 'GOAL_NOT_REACHED'
    body={'schema':'mosaic.cgre.occurrence.v0.1','executable_root':e['executable_root'],'request_root':digest(q),'initial_root':old['initial_root'],'events':events,'guard_records':certs,'final':s,'final_root':digest(s),'head':head,'match_work':budget.used,'termination':stop,'authority_effect':'NONE'}
    o=dict(body,occurrence_root=digest(body));new={'request':q,'occurrence':o,'expected_root':e['executable_root'],'expected_request_root':digest(q),'expected_head':head,'expected_occurrence_root':o['occurrence_root']}
    proof=replay(new) # separately replay complete history; no reuse of unverified state
    need(events[:len(old['events'])]==old['events'],'PREFIX_CHANGED')
    return {'checkpoint_root':c['checkpoint_root'],'prefix_events':len(old['events']),'suffix_events':len(events)-len(old['events']), 'verified':new,'replay':proof,'standing':'LOCAL_RESUME_CORRESPONDENCE','authority_effect':'NONE','current_use':'NOT_ESTABLISHED'}
