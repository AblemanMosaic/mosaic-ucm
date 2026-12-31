"""CGRE receiver exchange: pure, deterministic, no native grants or receiver execution.
Local SHA-256 commitments are never asserted to be native THR or CMBA roots.
"""
from copy import deepcopy
from itertools import product
from .model import need, shape, digest
from .receiver import draft
from .runtime import lower, evaluate
from .verification import replay, evidence, verify_numeric

ROOT_SCHEME='CGRE_CANONICAL_JSON_SHA256'
HELD='HELD_RECEIVER_BINDING'
# Explicit dependency projection. These are conservative local invalidation
# dependencies, not a native UCM graph or proof of complete dependency closure.
DEPS={
 'rsc': ['model','limits','expressions','policy','software'],
 'semantic-model':['model','rules','state','program','ceiling','expressions','observation','revision','policy','limits'],
 'lowering':['semantic-model','guards','instructions','software'],
 'numeric-certificate':['expressions','limits','guards','policy','software'],
 'pathway':['lowering','numeric-certificate','program','state','ceiling','revision'],
 'occurrence':['pathway','observation'],
 'current-use':['occurrence','policy','receiver-trust'],
 'revision-proposal':['occurrence','ceiling','revision','policy','receiver-trust'],
 'custody':['occurrence','current-use','revision-proposal','software','receiver-trust'],
}
# One explicit owner and check boundary for each compiler obligation.
OBLIGATION_MAP={
 'ADMISSION_AT_POINT_OF_USE':('CCP','native current-use decision required'),
 'ATOMIC_POST_INVARIANTS':('CGRK','source-rule replay; native preservation held'),
 'BUDGET_ENFORCEMENT':('CGRK','bounded reference limits; UGK effects excluded'),
 'EXTERNAL_REVISION_APPROVAL':('UGK/UCM','proposal only; no revision apply surface'),
 'MATCH_AND_DANGLING_CHECK':('CGRK','source-rule replay; native preservation held'),
 'NUMERIC_CERTIFICATE_CHECK':('RSC/CGRK','strategy configuration distinct from certificate'),
 'OBSERVATION_CORRESPONDENCE':('UCL/Tessera','model projection only; semantic proof held'),
 'REPLAY_AND_PIN_BINDING':('CCP/CMBA/THR','local replay plus external custody required'),
}
RECEIVERS={
 'UCM':['VALIDATE_REALIZATION_CONTRACT','CHECK_REALIZATION','PROJECT_TO_UCL_TESSERA'],
 'AMCAS':['INITIALIZE_AMCAS_CONTRACT','LINT_AMCAS_CONTRACT'],
 'UCL_TESSERA':['PROJECT_TO_UCL_TESSERA','VERIFY_NATIVE_PROOF'],
 'CCP':['VALIDATE_EXTERNAL_EVIDENCE','EVALUATE_CURRENT_ADMISSIBILITY'],
 'UGK_GATEWAY':['VERIFY_EXTERNAL_APPROVAL'],
 'DEPENDENCY_GRAPH':['COMPILE_DEPENDENCY_GRAPH','EVALUATE_DEPENDENCY_GRAPH','DIFF_DEPENDENCY_EVALUATIONS'],
 'PIPPI':['PREPARE_PIPPI_TURN','BUILD_PIPPI_TURN_ENVELOPE','RECONCILE_PIPPI_DEPENDENCY_TURN'],
 'CMBA_THR_DKN':['BUILD_PROCESS_THR_MANIFEST','BUILD_DKN_LOCALITY_BINDING'],
 'SEMCRYS':['pack','verify','unpack'],
 'TRANSTEMPORAL':['exact import','reconstruction','rollback'],
 'SMT_CBI_CM1_CM2':['admissible reachability','membership before preference'],
}

def seal(body,key): return dict(body,**{key:digest(body)})
def tagged(v): return 'sha256:'+v

def verify_executable(e, expected):
    need(e['executable_root']==expected,'EXECUTABLE_PIN')
    need(e==lower({'projection':e['projection'],'guards':e['guards']}),'EXECUTABLE_CORRESPONDENCE')
    return e['projection']['model']

def rsc_cases(contract):
    """Frozen finite roster, independently expressed expected matrix, no native verdicts."""
    axes={a['id']:a['domain'] for a in contract['axes']}
    valid={('FIELD','EXACT'),('FIELD','SIGN'),('INTERVAL','ENCLOSURE'),('INTERVAL','SIGN'),('BINARY64','DIAGNOSTIC')}
    lo=axes['PRECISION_BITS']['minimum'];hi=axes['PRECISION_BITS']['maximum'];rows=[]
    for s,q,b in product(axes['STRATEGY']['values'],axes['CLAIM']['values'],sorted({lo,hi})):
        cfg={'STRATEGY':s,'CLAIM':q,'PRECISION_BITS':b}
        rows.append({'id':f'{s}-{q}-{b}','configuration':cfg,'expected_admissible':(s,q) in valid})
    for b in (lo-1,hi+1):
        rows.append({'id':f'PRECISION-OUT-{b}','configuration':{'STRATEGY':'FIELD','CLAIM':'EXACT','PRECISION_BITS':b},'expected_admissible':False})
    return rows

def local_config(contract, cfg):
    """Check only the generated RSC subset; NOT a UCM realization engine."""
    axes={a['id']:a for a in contract['axes']}
    if set(cfg)!=set(axes): return False
    for k,a in axes.items():
        v=cfg[k];d=a['domain']
        if a['value_type']=='ENUM':
            if v not in d['values']:return False
        elif a['value_type']=='INTEGER':
            if type(v) is not int or not d['minimum']<=v<=d['maximum']:return False
        else:raise ValueError('UNSUPPORTED_AXIS')
    for r in contract['constraints']:
        need(r['operator']=='REQUIRES','UNSUPPORTED_CONSTRAINT')
        x,y=r['terms']['if'],r['terms']['then']
        if cfg[x['axis']]==x['equals'] and cfg[y['axis']]!=y['equals']:return False
    return True

def prepare(req):
    shape('receiver-prepare-request',req);e=req['executable'];m=verify_executable(e,req['expected_root']);p=e['projection']
    d=draft(m);c=d['contract'];rows=rsc_cases(c)
    need(all(local_config(c,row['configuration'])==row['expected_admissible'] for row in rows),'RSC_LOCAL_CORRESPONDENCE')
    roots=dict(p['domains'],model=p['model_root'],projection=p['projection_root'],executable=e['executable_root'],guards=digest(e['guards']),instructions=digest(e['instructions']),software=req['software_root'])
    obligations=[{'id':k,'owner':OBLIGATION_MAP[k][0],'boundary':OBLIGATION_MAP[k][1],'native_standing':'NOT_RUN'} for k in p['obligations']]
    b={'schema':'mosaic.cgre.receiver-exchange.v0.1','request':deepcopy(req),'roots':roots,'root_scheme':ROOT_SCHEME,
       'rsc':c,'rsc_cases':rows,'obligations':obligations,'dependency_projection':deepcopy(DEPS),'dependency_closure':'UNESTABLISHED',
       'receivers':[{'receiver':k,'surfaces':v,'standing':'HELD','authority_effect':'NONE'} for k,v in sorted(RECEIVERS.items())],
       'amcas_initializer':{'integration_id':'CGRE.REFERENCE','application_id':'CGRE','application_name':'Mosaic CGRE','subject_root':tagged(p['model_root']),'manifest_root':None,'realization_contract':c},
       'standing':HELD,'authority_effect':'NONE','nonclaims':['NO_NATIVE_MODEL_ADMISSION','NO_NATIVE_COMPILER_PROOF','NO_EFFECT_OR_REVISION_GRANT','NO_NATIVE_CUSTODY','NO_CLOSURE_OR_CACHE_REUSE']}
    return seal(b,'exchange_root')

def checked_exchange(exchange,pin):
    need(exchange['exchange_root']==pin,'EXCHANGE_PIN');need(exchange==prepare(exchange['request']),'EXCHANGE_CORRESPONDENCE');return exchange

def verify_exchange(req):
    shape('receiver-check-request',req);e=checked_exchange(req['exchange'],req['expected_exchange_root'])
    return {'exchange_root':e['exchange_root'],'standing':'LOCAL_EXCHANGE_CORRESPONDENCE','native_standing':HELD,'authority_effect':'NONE'}

def impact(req):
    shape('receiver-impact-request',req);a=checked_exchange(req['before'],req['expected_before_root']);b=checked_exchange(req['after'],req['expected_after_root'])
    changed=sorted(k for k in a['roots'] if a['roots'][k]!=b['roots'][k]); affected=set(changed)
    if req['receiver_trust_changed']:affected.add('receiver-trust')
    while True:
        more={k for k,ds in DEPS.items() if affected.intersection(ds)}-affected
        if not more:break
        affected.update(more)
    return {'changed_roots':changed,'affected_projections':sorted(set(DEPS)&affected),'before_root':a['exchange_root'],'after_root':b['exchange_root'],'standing':'CONSERVATIVE_IMPACT_ONLY','closure':'UNESTABLISHED','reuse':'FULL_RECOMPUTE_REQUIRED','authority_effect':'NONE'}

def export_occurrence(req):
    """Replay and bind actual local result; build a complete receiver *candidate*.
    Caller-declared issuer, environment and verifier are not authenticated here.
    """
    shape('receiver-export-request',req);x=checked_exchange(req['exchange'],req['expected_exchange_root']);v=req['verified']
    need(v['request']['executable']==x['request']['executable'],'OCCURRENCE_SUBJECT_MISMATCH')
    r=replay(v);ev=evidence(v);o=v['occurrence'];meta=req['metadata']
    need(meta['issued_at']<=meta['now']<meta['not_after'],'EVIDENCE_WINDOW')
    # This is a request candidate for the receiver's supported external-tool adapter.
    # The receiver may reject custom tool labels or timestamp/root encoding.
    payload={'tool':'cgre-replay','subject_root':tagged(ev['subject_root']),'invocation_root':tagged(ev['input_root']),'output_root':tagged(ev['output_root']),'environment_root':tagged(meta['environment_root']),'verifier_root':tagged(meta['verifier_root']),'policy_root':tagged(ev['policy_root']),'issuer_root':tagged(meta['issuer_root']),'exit_code':0,'counts':{'events':r['events']},'issued_at':meta['issued_at'],'not_after':meta['not_after']}
    b={'schema':'mosaic.cgre.receiver-evidence.v0.1','request':deepcopy(req),'exchange_root':x['exchange_root'],'replay':r,'evidence':ev,'external_tool_payload':payload,'native_standing':HELD,'standing':'LOCAL_REPLAY_EXPORT','authority_effect':'NONE','nonclaims':['CALLER_METADATA_UNAUTHENTICATED','TIME_DECLARATION_NOT_CURRENT_USE_ADMISSION','NO_NATIVE_EVIDENCE_SUBJECT','NO_GOAL_PASS_FROM_REPLAY_PASS']}
    return seal(b,'export_root')

def verify_export(req):
    shape('receiver-verify-export-request',req);v=req['export'];need(v['export_root']==req['expected_export_root'],'EXPORT_PIN');need(v==export_occurrence(v['request']),'EXPORT_CORRESPONDENCE')
    return {'export_root':v['export_root'],'standing':'LOCAL_EXPORT_CORRESPONDENCE','native_standing':HELD,'authority_effect':'NONE'}


def realize_config(req):
    """Local configuration-to-operation correspondence, not receiver admission."""
    shape('receiver-realize-request',req)
    x=checked_exchange(req['exchange'],req['expected_exchange_root']);cfg=req['configuration']
    need(local_config(x['rsc'],cfg),'RSC_CONFIGURATION_EXCLUDED')
    need(1<=req['bits']<=cfg['PRECISION_BITS'],'PRECISION_LIMIT')
    e=x['request']['executable']
    q={'kind':{'EXACT':'exact','ENCLOSURE':'enclose','SIGN':'sign','DIAGNOSTIC':'diagnostic'}[cfg['CLAIM']], 'strategy':{'FIELD':'field','INTERVAL':'interval','BINARY64':'binary64'}[cfg['STRATEGY']], 'bits':req['bits'],'budget':cfg['PRECISION_BITS']}
    n={'executable':e,'expected_root':e['executable_root'],'expression':req['expression'],'request':q}
    r=evaluate(n) # Existing runtime refuses UCM_UNBOUND. No native bypass.
    receipt=r['numeric_receipt']
    check=verify_numeric(dict(n,receipt=receipt,expected_receipt_root=receipt['receipt']))
    b={'schema':'mosaic.cgre.receiver-realization.v0.1','exchange_root':x['exchange_root'],'configuration':deepcopy(cfg),'numeric_request':q,'expression':req['expression'],'numeric_result':r,'certificate_check':check,'standing':'LOCAL_CONFIGURATION_CORRESPONDENCE','native_standing':HELD,'authority_effect':'NONE'}
    return seal(b,'realization_root')
