#!/usr/bin/env python3
"""Bounded CCO/UCM federation planner and fixture orchestrator (Turn 2)."""
import argparse
import ast
import json
import platform
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
import ucm02 as u

ROOT = u.ROOT
BOUND = {'standing':'INFORMATION_ONLY','authority_effect':'NONE','live_effect_grants':0,'obligations_discharged':0}

def root(domain, obj):
    return u.digest(domain.encode('ascii')+b'\0'+u.canonical(obj))

def exact(a,b):
    # JSON equality must distinguish true, 1, null and absence.
    return u.canonical(a)==u.canonical(b)

def source_manifest():
    raw=(ROOT/'SOURCE-SHA256SUMS').read_bytes(); seen=set()
    for line in raw.decode('ascii').splitlines():
        h,name=line.split('  ',1);u.safe_name(name);u.require(name not in seen and u.digest((ROOT/name).read_bytes())==h,'INTEGRATION_SOURCE_IDENTITY '+name);seen.add(name)
    u.require({'orchestrate.py','ucm02.py','spec/orchestration-registry.json','spec/orchestration-abi.json','fixtures/turn2-recipe.json'}<=seen,'INTEGRATION_SOURCE_COVERAGE')
    return u.identity(raw)

def registry(): return u.spec('orchestration-registry.json')
def recipe(): return u.decode((ROOT/'fixtures/turn2-recipe.json').read_bytes())
def coord(archive, member, pointer): return {'archive':archive,'member':member,'coordinate':pointer}
def observation(files, c): return u.bind(files,c['archive'],c['member'],c['coordinate'])
def describe(raw): return {'status':'COMPUTED',**u.identity(raw)}
def expectation(v): return describe(bytes.fromhex(v['output_hex'])) if v['status']=='COMPUTED' else v

def capture(argv, cwd, raw=None, timeout=120, cap=8*1024*1024):
    try:
        p=subprocess.run(argv,cwd=cwd,input=raw,capture_output=True,timeout=timeout,check=False)
        u.require(len(p.stdout)+len(p.stderr)<=cap,'CAPTURE_OUTPUT_LIMIT')
        return {'exit_code':p.returncode,'stdout_hex':p.stdout.hex(),'stderr_hex':p.stderr.hex()}
    except subprocess.TimeoutExpired as e:
        return {'failure':'TIMEOUT','stdout_hex':(e.stdout or b'').hex(),'stderr_hex':(e.stderr or b'').hex()}
    except OSError as e:
        return {'failure':'PROCESS_UNAVAILABLE','errno':e.errno,'stdout_hex':'','stderr_hex':''}

def json_capture(c):
    u.require('failure' not in c and c['exit_code']==0 and not c['stderr_hex'],'PROVIDER_PROCESS_FAILURE')
    return u.decode(bytes.fromhex(c['stdout_hex']))

def emit_tree(tree, path):
    path.mkdir()
    for name,data in tree.items():
        p=path/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)

def topological(nodes):
    ids=[n['id'] for n in nodes];u.require(len(ids)==len(set(ids)),'DUPLICATE_NODE')
    by={n['id']:n for n in nodes};order=[];remaining=set(ids)
    for n in nodes:
        d=n['depends_on'];u.require(len(d)==len(set(d)) and set(d)<=set(ids) and n['id'] not in d,'BAD_DEPENDENCY')
    while remaining:
        ready=sorted(k for k in remaining if set(by[k]['depends_on'])<=set(order))
        u.require(bool(ready),'CYCLE');order.extend(ready);remaining.difference_update(ready)
    return [by[k] for k in order]

class Context:
    def __init__(self, inputs, work):
        self.inputs=inputs.resolve();self.work=work;self.reg=registry();self.lock=u.spec('source-lock.json')
        self.t1=u.qualify(self.inputs) # fresh exact Turn 1 qualification, no archived binary executed
        self.raw=u.read_inputs(self.inputs,self.lock);self.files={k:u.unzip(v) for k,v in self.raw.items() if k.startswith('T6R')}
        self.cco=work/'cco';wb=u.unzip(self.raw['CCO_WORKBENCH'],'cco-workbench/');emit_tree(wb,self.cco)
        bundle=work/'mcct.bundle';bundle.write_bytes(self.raw['MCCT_BUNDLE']);repo=work/'git'
        u.run(['git','clone','-q','--no-checkout','--branch','maturity/turn6-r006',str(bundle),str(repo)])
        self.tree=u.git_files(repo,self.lock['mcct_commit']);u.verify_manifest(self.tree);self.mcct=work/'mcct';emit_tree(self.tree,self.mcct)
        self.stops=next(ast.literal_eval(n.value) for n in ast.parse(self.tree['mcct_general3/direct.py'].decode()).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='STOPS' for t in n.targets))
        self.supp=self.inputs/self.reg['additional_inputs']['UCM_R049_KIT']['filename'];pin=self.reg['additional_inputs']['UCM_R049_KIT'];u.require(u.identity(self.supp.read_bytes())=={k:pin[k] for k in ('bytes','sha256')},'R049_KIT_PIN')
        for op,r in self.reg['providers'].items():
            if r['contract_member']:
                b=(wb if r['source_archive']=='CCO_WORKBENCH' else self.tree)[r['contract_member']]
                u.require(u.identity(b)=={'bytes':r['contract_bytes'],'sha256':r['contract_sha256']},'PROVIDER_CONTRACT_PIN '+op)
                if r['source_archive']=='MCCT_BUNDLE':
                    old=u.git_files(repo,r['source_edition']) if r['source_edition'] in self.lock['revisions'].values() and r['source_edition']!=self.lock['mcct_commit'] else self.tree
                    u.require(old[r['contract_member']]==b,'PROVIDER_CONTRACT_EDITION '+op)
        self.roster=u.decode(self.files['T6R004']['roster.json']);self.bycase={c['id']:(i,c) for i,c in enumerate(self.roster)}
        self.images=u.decode(self.files['T6R004']['images.json']);self.built={}
        self.go=self.reg['goorrt'];self.projections={x['key']:x['address'] for x in u.spec('jurisdictions.json')['projections']}
    def plan(self):
        r=recipe();nodes=[]
        def add(id,op,subject,expected,depends,projections,budget,request,missing=None):
            provider=self.reg['providers'][op]; n={'id':id,'issuer':r['issuer'],'operation':op,'provider':provider,'subject':subject,'depends_on':sorted(depends),'obligation':{'expected':expected,'criterion':'EXACT_TYPED_MATCH' if not missing else 'CURRENT_COMPETENT_DECISION_REQUIRED'},'budget':budget,'effect':provider['effect'],'goorrt':{'object_model':{'source_bridge':self.go['B-GOML']['address'],'local_subject':subject},'semantic_operation':{'source_bridge':self.go['B-GSOL']['address'],'local_operation':op},'realization':{'source_bridge':self.go['B-MCIR']['address'],'native_profile':provider['native_profile'],'canonical_admission':'NOT_ESTABLISHED'},'correspondence':{'source_bridge':self.go['B-CAR']['address'],'criterion':'EXACT_TYPED_MATCH' if not missing else 'CURRENT_COMPETENT_DECISION_REQUIRED','admission':'NOT_ESTABLISHED'}},'projections':{k:self.projections[k] for k in projections},'request':request,**BOUND}
            if missing:n['obligation']['missing_premise']=missing
            n['attempt_id']=root('UCM02.T2.ATTEMPT.V1',n);nodes.append(n)
        readbudget={'input_bytes_max':65536,'output_bytes_max':4*1024*1024,'timeout_seconds':30,'scope':'local readback'}
        for key in sorted(self.projections):
            add('projection/'+key,'cco.query',{'closure':self.lock['gsm_closure'],'address':self.projections[key]},self.projections[key],[],[key],readbudget,{'command':'project','target':key})
        for key in r['goorrt']:
            add('bridge/'+key,'cco.query',{'closure':self.lock['gsm_closure'],'address':self.go[key]['address']},self.go[key]['address'],[],['M-SEM','M-STR','M-COM'],readbudget,{'command':'inspect','target':key})
        cases=[self.bycase[k][1] for k in r['cases']]; sources=[c for c in cases if c['lane']=='source'];
        coords=[coord('T6R004','source-witness.json','/records/'+c['id']) for c in sources];expected={c['id']:observation(self.files,x)['value'] for c,x in zip(sources,coords)}
        add('ucm/source-witness','ucm.i64.witness',{'requests':[u.identity(bytes.fromhex(c['raw_hex'])) for c in sources],'donor':self.reg['additional_inputs']['UCM_R049_KIT']},expected,['bridge/B-GSOL','projection/M-CMP'],['M-CMP','M-EVI'],{'input_bytes_max':2*1024*1024,'output_bytes_max':2*1024*1024,'timeout_seconds':120,'scope':'pinned donor source worker'}, {'case_ids':[c['id'] for c in sources],'expected_coordinates':coords})
        for c in cases:
            i,_=self.bycase[c['id']]; lane=c['lane']; raw=bytes.fromhex(c['raw_hex']); contract=u.decode(self.tree['spec/maturity6r2-abi.json' if lane=='source' else 'spec/maturity6r3-abi.json']);limits=contract['resource_envelope'] if lane=='source' else contract['resource_envelopes'][lane];pr={'source':['M-CMP','M-REA','M-RES','M-EVI'],'constraint':['M-BEH','M-COM','M-REA','M-EVI'],'obligation':['M-COM','M-GOV','M-EVI']}[lane]
            d=['bridge/B-GOML','bridge/B-GSOL','bridge/B-MCIR','bridge/B-CAR']+['projection/'+k for k in pr]+(['ucm/source-witness'] if lane=='source' else [])
            add('compute/'+c['id'],'mcct.'+lane,{'input':u.identity(raw),'origin':observation(self.files,coord('T6R004','roster.json',f'/{i}/id')),'expected_image':self.images[lane]['direct']},expectation(c['expected']),d,pr,{'input_bytes_max':limits['input_max'],'output_bytes_max':2*1024*1024,'timeout_seconds':30,'reference_timeout_seconds':120,'build_timeout_seconds':120,'provider_limits':limits,'scope':'fixed fixture; output bound checked on return'},{'case_id':c['id'],'input_coordinate':coord('T6R004','roster.json',f'/{i}/raw_hex'),'expected_coordinate':coord('T6R004','roster.json',f'/{i}/expected')})
        regrows=u.decode(self.files['T6R004']['output-register.json'])
        # Readback of historical authority position is explicitly not a new authorization.
        for case in ('candidate','publish-in-doubt'):
            i=next(i for i,c in enumerate(regrows) if c['case']==case);c=coord('T6R004','output-register.json',f'/{i}');ob=observation(self.files,c)
            add('receipt/'+case,'ugk.receipt.read',{'source':ob,'scope':'HISTORICAL_FIXTURE'},ob['value'],['projection/M-AUT','projection/M-FLO']+(['compute/candidate'] if case=='candidate' else []),['M-AUT','M-FLO','M-EVI'],readbudget,{'coordinate':c})
        for id,op,c,d,pr in [('learning/summary','learning.read',coord('T6R005','summary.json',''),['receipt/candidate','receipt/publish-in-doubt'],['M-EPI','M-EVI']),('adoption/plan','mosaicos.adoption.read',coord('T6R006','adoption-plan.json',''),['learning/summary'],['M-EXE','M-GOV','M-REA'])]:
            ob=observation(self.files,c);add(id,op,{'source':ob,'scope':'HISTORICAL_FIXTURE'},ob['value'],d+['projection/'+k for k in pr],pr,readbudget,{'coordinate':c})
        add('authority/current-use','ugk.current-use',{'adoption_subject':observation(self.files,coord('T6R006','adoption-plan.json',''))},'EXTERNAL_DECISION',['adoption/plan'],['M-AUT','M-GOV','M-FLO'],readbudget,{'requested_scope':'CURRENT_USE'},'Current competent UGK/Pippi/CCP decision, independently accepted subject and live source binding')
        add('activation/live','mosaicos.activate',{'scope':'UNBOUND_LIVE_MOSAICOS'},'EXTERNAL_DECISION',['authority/current-use'],['M-EXE','M-AUT'],readbudget,{'requested_scope':'LIVE_ACTIVATION'},'Current live receiver and separately authorized deployment')
        p={'schema':'ucm02.orchestration.plan.v1','recipe':r,'integration_source_manifest':source_manifest(),'registry_sha256':u.digest((ROOT/'spec/orchestration-registry.json').read_bytes()),'turn1_report_sha256':u.digest(u.canonical(self.t1)),'source_lock_sha256':self.t1['source_lock_sha256'],'nodes':topological(nodes),'external_holds':self.t1['external_holds'],**BOUND}
        return {**p,'plan_root':root('UCM02.T2.PLAN.V1',p)}
    def cli(self,lane):
        return ['tools/hlir-substrate-source.py'] if lane=='source' else ['tools/hlir-substrate-obligations.py']
    def build(self,lane):
        if lane not in self.built:
            d=self.work/('build-'+lane);args=[sys.executable,'-B',*self.cli(lane),'build','--out',str(d)]+([] if lane=='source' else ['--lane',lane]);c=capture(args,self.mcct,timeout=120)
            v=json_capture(c);b=d/'entry.elf';u.require(v['status']=='EMITTED_ONLY' and u.identity(b.read_bytes())==self.images[lane]['direct'],'FRESH_IMAGE_MISMATCH '+lane)
            self.built[lane]=(b,u.identity(b.read_bytes()))
        return self.built[lane]
    def native_decode(self,c):
        if 'failure' in c:return {'status':'ENVIRONMENT_FAILURE','reason':c['failure']}
        if c['stderr_hex']:return {'status':'ENVIRONMENT_FAILURE','reason':'NATIVE_STDERR'}
        if c['exit_code']==0:return describe(bytes.fromhex(c['stdout_hex']))
        if not c['stdout_hex'] and c['exit_code'] in self.stops:
            s,r=self.stops[c['exit_code']];return {'status':s,'reason':r}
        return {'status':'ENVIRONMENT_FAILURE','reason':'NATIVE_EXIT_OR_PARTIAL_OUTPUT'}
    def source_witness(self,cases):
        # Fixed pinned donor helper, not dynamic code from request. R049 source kit is validated internally.
        script='import json,sys; from pathlib import Path; from mcct_substrate6r4.campaign import source_witness; print(json.dumps(source_witness(Path(sys.argv[1]),json.load(sys.stdin)),sort_keys=True))'
        return capture([sys.executable,'-B','-c',script,str(self.supp)],self.mcct,u.canonical(cases),120,2*1024*1024)
    def execute(self,n,recorded=None):
        op=n['operation'];a=n['provider']['adapter'];req=n['request'];budget=n['budget'];exp=n['obligation']['expected'];v={};obs=[]
        if a=='cco_query':
            c=capture([sys.executable,'-B','cco.py',req['command'],req['target']],self.cco,timeout=budget['timeout_seconds'],cap=budget['output_bytes_max']);x=json_capture(c);u.require(x['abi']==n['provider']['native_profile'] and x['closure_sha256']==self.lock['gsm_closure'],'CCO_EDITION');value=x['result']['projection' if req['command']=='project' else 'object']['address'];obs=[{'kind':'FRESH_CCO_QUERY','coordinate':'/result/'+('projection' if req['command']=='project' else 'object')+'/address','native_status':'QUERY_OK','value':value,'unit':'ontology_address','capture':c}]
        elif a=='source_donor':
            cases=[self.bycase[k][1] for k in req['case_ids']];raw=u.canonical(cases);u.require(len(raw)<=budget['input_bytes_max'],'DONOR_REQUEST_LIMIT');c=self.source_witness(cases);x=json_capture(c);value=x['records'];obs=[{'kind':'FRESH_R049_SOURCE_WITNESS','coordinate':'/records','native_status':'REFERENCE_RETURNED','value':value,'unit':'native_source_observations','capture':c,'source_files_verified':x['verified_source_files'],'native_core_sha256':x['native_core_sha256']}]
        elif a=='native':
            lane=n['provider']['lane'];_,case=self.bycase[req['case_id']];raw=bytes.fromhex(case['raw_hex']);u.require(len(raw)<=budget['input_bytes_max'] and u.identity(raw)==n['subject']['input'],'NATIVE_INPUT_BINDING')
            path=self.work/(n['id'].replace('/','-')+'.bin');path.write_bytes(raw);b,img=self.build(lane);args=[sys.executable,'-B',*self.cli(lane),'reference','--wire',str(path)]+([] if lane=='source' else ['--lane',lane]);refcap=capture(args,self.mcct,timeout=budget['reference_timeout_seconds'],cap=budget['output_bytes_max']);ref=expectation(json_capture(refcap))
            # Passive verifier regenerates native ELF but never executes it; it decodes recorded raw streams.
            c=recorded['observations'][1]['capture'] if recorded is not None else capture([str(b)],self.work,raw,budget['timeout_seconds'],budget['output_bytes_max']);u.require(len(bytes.fromhex(c['stdout_hex']))+len(bytes.fromhex(c['stderr_hex']))<=budget['output_bytes_max'],'CAPTURE_OUTPUT_LIMIT');value=self.native_decode(c)
            obs=[{'kind':'FRESH_HOSTED_REFERENCE','coordinate':'/','native_status':ref['status'],'value':ref,'unit':'typed_outcome','capture':refcap},{'kind':'NATIVE_PROCESS_CAPTURE','coordinate':'stdout/stderr/exit','native_status':value['status'],'value':value,'unit':'typed_outcome','capture':c,'executable':img}]
            v['reference_match']=exact(ref,exp)
            # Computational eligibility/preference are not authority, and are scoped to one case only.
            if value['status']=='COMPUTED' and exact(value,exp):
                out=bytes.fromhex(c['stdout_hex']);import struct
                if lane=='source':
                    choice,br,bv,bs,bc,cr,cv,cs,cc,*_=struct.unpack_from('<11Q',out);v['computational_disposition']={'baseline_eligible':bc==0,'candidate_eligible':cc==0,'preference':{0:'NO_SELECTION',1:'BASELINE',2:'CANDIDATE'}[choice],'scope':'DECLARED_FIXTURE_INPUT'}
                elif lane=='constraint':
                    _,_,before,after,preserved=struct.unpack_from('<5Q',out);v['computational_disposition']={'before_admissible':bool(before),'after_admissible':bool(after),'frozen_axis_preservation':bool(preserved),'scope':'CONFIGURATION_ONLY'}
                else:v['computational_disposition']={'obligation_rows':len(u.decode(out)),'discharged':0,'scope':'COMPILED_ROWS_ONLY'}
        elif a=='archive':
            ob=observation(self.files,req['coordinate']);value=ob['value'];u.require(len(u.canonical(value))<=budget['output_bytes_max'],'READBACK_OUTPUT_LIMIT');obs=[{'kind':'PINNED_ARCHIVE_READBACK','coordinate':ob['coordinate'],'native_status':'RECORDED_NOT_REEXECUTED','value':value,'unit':'native_json_record','source':ob}]
        else:raise ValueError('UNBOUND_ROUTE')
        for i,o in enumerate(obs):o.update({'attempt_id':n['attempt_id'],'provider':n['provider'],'observation_id':root('UCM02.T2.OBS.V1',{'attempt':n['attempt_id'],'ordinal':i,'observation':o})})
        status='MATCHED' if exact(value,exp) and v.get('reference_match',True) else 'DISAGREED'
        return {'id':n['id'],'attempt_id':n['attempt_id'],'status':status,'value':value,'observations':obs,'authorization':'NOT_ESTABLISHED',**v,**BOUND}

def schedule(ctx,plan,recorded=None):
    prior={};rows=[]
    for n in topological(plan['nodes']):
        base={'id':n['id'],'attempt_id':n['attempt_id'],'authorization':'NOT_ESTABLISHED','observations':[],**BOUND}
        blocked=[k for k in n['depends_on'] if prior[k]['status']!='MATCHED']
        if blocked:r={**base,'status':'DEPENDENCY_HELD','missing_premise':{'dependencies':blocked}}
        elif n['provider']['adapter']=='held' or n['effect'] not in ('READ_ONLY','PURE_LOCAL_FIXTURE'):r={**base,'status':'HELD','missing_premise':n['obligation'].get('missing_premise','Competent current authority and effect adapter required')}
        else:
            try:r=ctx.execute(n, None if recorded is None else recorded[n['id']])
            except (ValueError,OSError,KeyError,IndexError,TypeError,subprocess.TimeoutExpired) as e:
                r={**base,'status':'PROVIDER_FAILURE','missing_premise':str(e)}
        rows.append(r);prior[n['id']]=r
    return rows

def evidence(plan,rows,occurrence):
    by={r['id']:r for r in rows};statuses={s:sum(r['status']==s for r in rows) for s in ('MATCHED','DISAGREED','HELD','DEPENDENCY_HELD','PROVIDER_FAILURE')}
    success=statuses['DISAGREED']==statuses['PROVIDER_FAILURE']==0 and all(by[k]['status']==s for k,s in [('authority/current-use','HELD'),('activation/live','DEPENDENCY_HELD')]) and statuses['MATCHED']==len(rows)-2
    counts={'nodes':len(rows),'dispositions':statuses,'native_process_observations':sum(o['kind']=='NATIVE_PROCESS_CAPTURE' for r in rows for o in r['observations']),'cco_queries':sum(o['kind']=='FRESH_CCO_QUERY' for r in rows for o in r['observations']),'donor_witness_operations':sum(o['kind']=='FRESH_R049_SOURCE_WITNESS' for r in rows for o in r['observations']),'archival_readbacks':sum(o['kind']=='PINNED_ARCHIVE_READBACK' for r in rows for o in r['observations']),'external_holds':len(plan['external_holds'])}
    cor={'plan_root':plan['plan_root'],'rows':rows,'counts':counts,'status':'PASS_BOUNDED_ORCHESTRATION_WITH_HOLDS' if success else 'HELD_ORCHESTRATION','retained_hold':'UNRESOLVED_R004_PUBLICATION','external_holds':plan['external_holds'],**BOUND}
    cr=root('UCM02.T2.CORRESPONDENCE.V1',cor);occ={**occurrence,'correspondence_root':cr}
    return {'schema':'ucm02.orchestration.evidence.v1','correspondence':cor,'correspondence_root':cr,'occurrence':occ,'occurrence_root':root('UCM02.T2.OCCURRENCE.V1',occ),**BOUND}

def write_new(p,obj):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write(u.canonical(obj))

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='op',required=True);s.add_parser('discover')
    for op in ('plan','run','verify'):
        q=s.add_parser(op);q.add_argument('--inputs',type=Path,required=True);q.add_argument('--plan',type=Path,required=True)
        if op!='plan':q.add_argument('--evidence',type=Path,required=True)
        if op=='run':q.add_argument('--authorize-fixture-execution',action='store_true')
    q=s.add_parser('explain');q.add_argument('--plan',type=Path,required=True);q.add_argument('--evidence',type=Path,required=True);q.add_argument('node')
    a=p.parse_args(argv)
    if a.op=='discover':out={'abi':u.spec('orchestration-abi.json'),'registry':registry(),'recipe':recipe(),**BOUND}
    elif a.op=='explain':
        plan=u.decode(a.plan.read_bytes());ev=u.decode(a.evidence.read_bytes());out={'readback_only':True,'node':next(n for n in plan['nodes'] if n['id']==a.node),'observation':next(n for n in ev['correspondence']['rows'] if n['id']==a.node),**BOUND}
    else:
        if a.op=='run':u.require(a.authorize_fixture_execution,'EXPLICIT_FIXTURE_AUTHORIZATION_REQUIRED');u.require(sys.platform=='linux' and platform.machine()=='x86_64','NATIVE_HOST_REQUIRED')
        with tempfile.TemporaryDirectory(prefix='ucm02-turn2-') as tmp:
            ctx=Context(a.inputs,Path(tmp));plan=ctx.plan()
            if a.op=='plan':write_new(a.plan,plan);out={'status':'PLANNED','plan_root':plan['plan_root'],'nodes':len(plan['nodes']),**BOUND}
            else:
                u.require(a.plan.read_bytes()==u.canonical(plan),'PLAN_NOT_EXACT_FIXED_RECIPE')
                if a.op=='run':
                    t=time.monotonic_ns();start=datetime.now(timezone.utc).isoformat();rows=schedule(ctx,plan);occ={'started_utc':start,'duration_ns':time.monotonic_ns()-t,'platform':platform.platform(),'python':sys.version,'method':'FRESH_LOCAL_FIXTURE_EXECUTION','archived_binaries_executed':0,'effect_reexecutions':0};ev=evidence(plan,rows,occ);write_new(a.evidence,ev)
                else:
                    ev=u.decode(a.evidence.read_bytes());recorded={r['id']:r for r in ev['correspondence']['rows']};u.require(len(recorded)==len(plan['nodes']),'RECORD_ROSTER');occ=dict(ev['occurrence']);occ.pop('correspondence_root');rows=schedule(ctx,plan,recorded);u.require(exact(ev,evidence(plan,rows,occ)),'EVIDENCE_REPLAY_MISMATCH')
                out={'status':ev['correspondence']['status'],'plan_root':plan['plan_root'],'correspondence_root':ev['correspondence_root'],'counts':ev['correspondence']['counts'],'verification':'PASSIVE_CAPTURE_AND_PROVIDER_REPLAY' if a.op=='verify' else 'FRESH_FIXTURE',**BOUND}
    print(u.canonical(out).decode(),end='');return 1 if out.get('status')=='HELD_ORCHESTRATION' else 0

if __name__=='__main__':
    try:sys.exit(main())
    except (ValueError,OSError,KeyError,IndexError,StopIteration,subprocess.TimeoutExpired) as e:
        print(u.canonical({'status':'HELD_OR_REJECTED','reason':str(e),**BOUND}).decode(),file=sys.stderr,end='');sys.exit(2)
