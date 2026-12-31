"""JSON CLI. The SDK provides the same callable operations. No automatic fallback."""
import argparse,sys,json,subprocess
from pathlib import Path
from .core import strict_json,need,root,check,query,verify_query,features,validate,canonical
from .realizations import run,ARMS,Packed
from .fixtures import training,transfer
from .experiment import select
from .applicability import select_repeat,features_v2
from .llvm_subset import project,rewrite,verify_translation
from . import reasoning as reason
from . import systems, consolidation
from .system_fixtures import fixtures as system_fixtures
from .reason_fixtures import fixtures as reason_fixtures

def discover():
    return {'schema':'mosaic.aclab.discovery.v1','version':'0.5.0a1','operations':{'discover':{},'fixtures':{},'inspect':{'input':'graph-revisions'},'run':{'input':'graph-revisions','output':'observation + physical_rows','realizations':list(ARMS)},'verify':{'input':'{problem, observation, expected_problem_root}'},'query':{'input':'{problem, revision, source, target}'},'verify-query':{'input':'{problem,witness,expected_problem_root,expected_witness_root}'},'select':{'input':'{problem,policy,expected_policy_root}'},'inspect-v2':{'input':'graph-revisions'},'select-repeat':{'input':'{problem,expected_problem_root,policy,expected_policy_root,count}'},'cfg-project':{'input':'{id,function,modules}'},'llvm-rewrite':{'input':'{source}'},'llvm-verify':{'input':'{source,candidate}'},'reason-fixtures':{},'reason-solve':{'input':'{problem,expected_problem_root}'},'reason-verify':{'input':'{problem,expected_problem_root,certificate,expected_certificate_root}'},'reason-compile':{'input':'{problem,expected_problem_root}'},'reason-execute':{'input':'{problem,expected_problem_root,certificate,expected_certificate_root}','realizations':['CGRE_REFERENCE','CGRE_NATIVE']},'reason-plan':{'input':'{problem,expected_problem_root,literal}','realizations':['CGRE_REFERENCE','CGRE_NATIVE']},'reason-session':{'input':'{problem,expected_problem_root,commands,max_calls}'},'system-fixtures':{},'system-solve':{'input':'{problem,expected_problem_root}'},'system-verify':{'input':'{problem,expected_problem_root,certificate,expected_certificate_root}'},'system-investigate':{'input':'{scenarios,expected_roots}'},'system-impact':{'input':'{scenarios,expected_roots,revision,source,target}'},'invalidation-profile':{'input':'{problem,expected_problem_root}'},'system-milp':{'input':'{problem,expected_problem_root}','optional_dependency':'scipy'},'integrated-review':{'input':'{scenarios,expected_roots,source,source_sha256}'}},'authority_effect':'NONE','standing':'RESEARCH_ONLY'}

def invoke(op,payload=None,*,arm=None,packed=None,binary=None,binary_sha256=None):
    need((binary is None)==(binary_sha256 is None),'REASON_BINARY_PAIR')
    need(binary is None or op in ('reason-execute','reason-plan'),'REASON_BINARY_OPERATION')
    wrappers={'verify':{'problem','observation','expected_problem_root'},'query':{'problem','revision','source','target'},'verify-query':{'problem','witness','expected_problem_root','expected_witness_root'},'select':{'problem','policy','expected_policy_root'}}
    if op in wrappers:need(type(payload)is dict and set(payload)==wrappers[op],'REQUEST_SCHEMA')
    if op=='discover':return discover()
    if op=='fixtures':return training()+transfer()
    if op=='inspect':return {'problem_root':root(validate(payload)),'features':features(payload),'authority_effect':'NONE'}
    if op=='run':
        obs,work=run(payload,arm,packed);return {'observation':obs,'physical_rows':work,'observation_root':root(obs),'authority_effect':'NONE'}
    if op=='verify':return check(payload['problem'],payload['observation'],payload['expected_problem_root'])
    if op=='query':return query(payload['problem'],payload['revision'],payload['source'],payload['target'])
    if op=='verify-query':return verify_query(payload['problem'],payload['witness'],payload['expected_problem_root'],payload['expected_witness_root'])
    if op=='select':
        p=payload['policy'];need(root(p)==payload['expected_policy_root'] and p['schema']=='mosaic.aclab.policy-candidate.v1' and p['standing']=='RESEARCH_CANDIDATE_NOT_ADMITTED' and p['authority_effect']=='NONE','POLICY_PIN_OR_SCOPE');need(all(c['chosen'] in ARMS for c in p['feature_table'].values()),'UNKNOWN_POLICY_ARM');return select(payload['problem'],p)
    if op=='inspect-v2':return {'problem_root':root(validate(payload)),'features':features_v2(payload),'authority_effect':'NONE'}
    if op=='select-repeat':return select_repeat(payload)
    if op=='cfg-project':return project(payload)
    if op=='llvm-rewrite':
        need(type(payload)is dict and set(payload)=={'source'},'REQUEST_SCHEMA');return rewrite(payload['source'])
    if op=='llvm-verify':
        need(type(payload)is dict and set(payload)=={'source','candidate'},'REQUEST_SCHEMA');return verify_translation(payload['source'],payload['candidate'])
    if op=='reason-fixtures':return reason_fixtures()
    if op in ('reason-solve','reason-compile','reason-verify','reason-execute','reason-plan','reason-session'):
        fields={'problem','expected_problem_root'}
        if op in ('reason-verify','reason-execute'):fields|={'certificate','expected_certificate_root'}
        if op=='reason-plan':fields.add('literal')
        if op=='reason-session':fields|={'commands','max_calls'}
        need(type(payload) is dict and set(payload)==fields,'REASON_REQUEST_SCHEMA')
        p,e=payload['problem'],payload['expected_problem_root']
        if op=='reason-solve':return reason.solve(p,e)
        if op=='reason-compile':return reason.compile_problem(p,e)
        if op=='reason-plan':return reason.plan_literal(p,e,payload['literal'],binary=binary,binary_sha256=binary_sha256)
        if op=='reason-session':return reason.session(p,e,payload['commands'],payload['max_calls'])
        args=(p,payload['certificate'],e,payload['expected_certificate_root'])
        if op=='reason-verify':return reason.verify(*args)
        return reason.execute(*args,binary=binary,binary_sha256=binary_sha256)
    if op=='system-fixtures':return system_fixtures()
    if op in ('system-solve','system-verify'):
        fields={'problem','expected_problem_root'}
        if op=='system-verify':fields|={'certificate','expected_certificate_root'}
        need(type(payload) is dict and set(payload)==fields,'SYSTEM_REQUEST_SCHEMA')
        p,e=payload['problem'],payload['expected_problem_root']
        if op=='system-solve':return systems.solve(p,e)
        return systems.verify(p,payload['certificate'],e,payload['expected_certificate_root'])
    if op in ('system-investigate','system-impact'):
        fields={'scenarios','expected_roots'}
        if op=='system-impact':fields|={'revision','source','target'}
        need(type(payload) is dict and set(payload)==fields,'SYSTEM_REQUEST_SCHEMA')
        ps,hs=payload['scenarios'],payload['expected_roots']
        if op=='system-investigate':return systems.investigate(ps,hs)
        g=systems.graph_projection(ps);need(hs==[root(p) for p in ps],'SCENARIO_PINS')
        w=query(g,payload['revision'],payload['source'],payload['target'])
        return {'graph':g,'witness':w,'check':verify_query(g,w,root(g),root(w)),'authority_effect':'NONE'}
    if op in ('invalidation-profile','system-milp'):
        need(type(payload) is dict and set(payload)=={'problem','expected_problem_root'},'E_REQUEST_SCHEMA')
        f=consolidation.invalidation_profile if op=='invalidation-profile' else consolidation.milp
        return f(payload['problem'],payload['expected_problem_root'])
    if op=='integrated-review':
        need(type(payload) is dict and set(payload)=={'scenarios','expected_roots','source','source_sha256'},'E_REQUEST_SCHEMA')
        return consolidation.integrated_review(payload['scenarios'],payload['expected_roots'],payload['source'],payload['source_sha256'])
    raise ValueError('UNKNOWN_OPERATION')

def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('operation',choices=discover()['operations']);a.add_argument('--input',default='-');a.add_argument('--arm',choices=ARMS);a.add_argument('--library');a.add_argument('--library-sha256');a.add_argument('--engine');a.add_argument('--engine-sha256');o=a.parse_args()
    try:
        p=None
        if o.operation not in ('discover','fixtures','reason-fixtures','system-fixtures'):
            if o.input=='-':raw=sys.stdin.buffer.read(8*1024*1024+1)
            else:
                with open(o.input,'rb') as f:raw=f.read(8*1024*1024+1)
            need(len(raw)<=8*1024*1024,'INPUT_LIMIT');p=strict_json(raw.decode('utf-8'))
        b=None
        if o.operation=='run' and o.arm in ('CGRE_NATIVE_FULL','CGRE_NATIVE_SELECTIVE'):
            need(o.library and o.library_sha256,'PINNED_NATIVE_REQUIRED');b=Packed(o.library,o.library_sha256)
        print(canonical(invoke(o.operation,p,arm=o.arm,packed=b,binary=o.engine,binary_sha256=o.engine_sha256)).decode('ascii'));return 0
    except (ValueError,KeyError,TypeError,OSError,ImportError,TimeoutError,subprocess.TimeoutExpired) as e:
        print(json.dumps({'standing':'REFUSED','reason':str(e),'authority_effect':'NONE'},sort_keys=True));return 2
