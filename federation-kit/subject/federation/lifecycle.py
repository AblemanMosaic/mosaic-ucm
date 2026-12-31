#!/usr/bin/env python3
"""Turn 3: fixed, source-bound journal lifecycle through the federation DAG."""
import argparse,copy,json,os,platform,subprocess,sys,tempfile,time
from datetime import datetime,timezone
from pathlib import Path
import orchestrate as o
import ucm02 as u
from journal_budget import LEARNING_OPERATIONS, NodeBudget

BOUND=o.BOUND
need=u.require
BASE='retained-split-observation'; CAND='reusable-fused-observation'
STAGES=['deny-ungranted-switch','shadow','fixture-select','selected-readback','fixture-rollback','rollback-readback','deny-production']
STATES=['REFUSED','COMPLETED','COMPLETED','COMPLETED','COMPLETED','COMPLETED','REFUSED']

def dr(v): # donor canonical JSON (ASCII fixture values, no newline)
    return u.digest(u.canonical(v)[:-1])
def model_contract(template,subject,projections):
    c=copy.deepcopy(template);r=c['realization_contract'];r.pop('root');r['contract_id']='UCM02.JOURNAL.OBSERVE';r['subject'].update(subject_id='UCM02.RECORDED.S4B',subject_schema='ucm02.journal.subject.v1',source_roots=['sha256:'+subject['input']['sha256'],'sha256:'+subject['model_root']]);r['possibility']={'intended_variation':['journal observer realization'],'excluded_claims':['production authority','full original validator replacement','universal equivalence']}
    def axis(id,typ,dom,default,mut):return {'id':id,'label':id,'value_type':typ,'domain':dom,'default':default,'ownership':'AUTHORIAL','mutability':mut,'continuity':'DISCRETE','authority_effect':'NONE'}
    r['axes']=[axis('JOURNAL','ROOT',{'algorithm':'sha256','length':64},subject['input']['sha256'],'FROZEN'),axis('PROVIDER','ENUM',{'values':[BASE,CAND]},BASE,'INSTANCE'),axis('VALIDATOR','BOOLEAN',{},True,'FROZEN'),axis('EVIDENCE','ENUM',{'values':['FULL','PARTIAL']},'FULL','INSTANCE'),axis('AUTHORITY','ENUM',{'values':['NONE']},'NONE','FROZEN')]
    def eq(id,ax,val,why):return {'id':id,'kind':'INVARIANT','severity':'HARD','operator':'EQUALS','terms':{'axis':ax,'value':val},'explanation':why,'refusal_code':id+'_REFUSED'}
    r['constraints']=[eq('EXACT_JOURNAL','JOURNAL',subject['input']['sha256'],'Preserve original journal identity'),eq('KEEP_VALIDATOR','VALIDATOR',True,'Retain mandatory original UCM validation'),eq('FULL_EVIDENCE','EVIDENCE','FULL','Require exact expanded observation'),eq('NO_AUTHORITY','AUTHORITY','NONE','Configuration cannot originate production authority')]
    r['objectives']=[{'metric_id':'NATIVE_CALLS','direction':'MINIMIZE','priority':1,'measurement':'Count native calls on exact recorded journal after matched observations','scope':'HOST','unit':'calls'}];r['selection']['default_policy']='OBJECTIVE_PRIORITY';r['lowering']['targets']=[{**r['lowering']['targets'][0],'target_id':k.upper().replace('-','_'),'known_losses':['OFFLINE_SHADOW_ONLY']} for k in (BASE,CAND)];r['root']=dr(r)
    c['integration_id']='UCM02.JOURNAL.REHEARSAL';c['application']={'id':'UCM02','name':'UCM v0.2 journal observer integration','version':'T3-R001'};c['subject']['source_root']=subject['model_root'];c['subject']['manifest_root']=subject['source_manifest']['sha256'];c['identities']['jurisdiction']['namespace_id']='UCM02.RESEARCH.UNBOUND';c['integration_boundary'].update(semantic_authority='UCM02.AUTHORITY.UNBOUND',effect_executor='UGK.FIXTURE.ONLY',control_plane_root=subject['model_root']);c['dependencies']=[{'id':'MCCT','kind':'SOURCE','root':subject['source_manifest']['sha256'],'required':True},{'id':'JOURNAL','kind':'ARTIFACT','root':subject['input']['sha256'],'required':True},{'id':'CCO','kind':'CONTRACT','root':subject['cco_closure'],'required':True}]
    reqs=[('IDENTITY','IDENTITY','Exact journal input and source binding'),('VALIDATOR','DEPENDENCY','Original UCM validator retained'),('OBSERVATION','SEMANTIC','Exact canonical intermediate and final output'),('AUTHORITY','EFFECT','Separate UGK fixture authority and no production grants'),('ROLLBACK','RECOVERY','Exact original fixture selector restored'),('LINEAGE','EVIDENCE','Bind fresh receipts and retain historical holds')]
    c['cm1']['requirements']=[{'id':k,'kind':kind,'statement':s,'subject_root':subject['model_root'],'verifier':'UCM02.PROPOSED.'+k,'evidence_required':True,'applicability':'REQUIRED'} for k,kind,s in reqs]
    c['cm2']['preferences']=[{'id':'CALLS','objective':'Prefer fewer native calls after exact observation match','priority':1,'metric':'NATIVE_CALLS','direction':'MINIMIZE'}]
    c['capabilities']=[{'id':k,'route':route,'effect_class':kind,'required':True,'request_schema':'ucm02.journal.request.v1','result_schema':'ucm02.journal.observation.v1'} for k,route,kind in [('OBSERVE','mcct.journal.observe','PURE_COMPUTATION'),('VALIDATE','ucm.journal.validate','READ_ONLY'),('REHEARSE','ugk.fixture.selector','WRITE_WORKSPACE'),('LEARN','ultra.screen','PURE_COMPUTATION'),('BIND','cmba.thr.bind','PURE_COMPUTATION')]]
    c['effects']=[{'id':'FIXTURE_SELECTOR','capability_id':'REHEARSE','effect_class':'WRITE_WORKSPACE','operation':'SELECT_AND_ROLLBACK','ceiling':'NONE'}];c['acceptance']=[{'id':k+'_EVIDENCE','obligation':'CM1:'+k,'evidence_schema':'ucm02.journal.evidence.v1','required':True} for k,_,_ in reqs];c.pop('contract_root');c['contract_root']=dr(c)
    before={a['id']:a['default'] for a in r['axes']};after={**before,'PROVIDER':CAND}
    return {'contract':c,'before':before,'variants':[{'id':'candidate','after':after,'expected':[True,True,True]},{'id':'partial','after':{**after,'EVIDENCE':'PARTIAL'},'expected':[True,False,False]},{'id':'changed-journal','after':{**after,'JOURNAL':'0'*64},'expected':[True,False,False]},{'id':'validator-removed','after':{**after,'VALIDATOR':False},'expected':[True,False,False]}]}

def readj(p):return u.decode(p.read_bytes())
def exactfiles(p):
    need(not any(x.is_symlink() for x in p.rglob('*')),'SYMLINK_OUTPUT');return {x.relative_to(p).as_posix():x.read_bytes() for x in p.rglob('*') if x.is_file()}
def seal(p):
    files=exactfiles(p);need('SHA256SUMS' not in files,'ALREADY_SEALED');(p/'SHA256SUMS').write_text(''.join(f'{u.digest(b)}  {n}\n' for n,b in sorted(files.items())),encoding='ascii')

def receipt_graph(receipts,stages):
    # Vertices are fixed across two prefix snapshots; dependency arrows point to earlier evidence.
    by={r['h_r']:i for i,r in enumerate(receipts)};need(len(receipts)==len(by)==27,'RECEIPT_ROSTER');n=len(receipts);need([s['stage'] for s in stages]==STAGES,'STAGE_ROSTER')
    cut=by[stages[3]['receipts'][-1]]+1;term=by[stages[4]['receipts'][-1]];need(term>=cut,'ROLLBACK_PREFIX');need(receipts[term]['effect_phase']=='commit','ROLLBACK_COMMIT')
    vertices=['receipt-'+str(r['receipt_id']) for r in receipts]+['stage-'+s['stage'] for s in stages]
    def edges(prefix):
        es=set()
        for i,r in enumerate(receipts[:prefix]):
            for h in [r.get(k) for k in ('parent_h_r','effect_gate_admit_ref','effect_prepare_ref','effect_compensate_ref')]+[(r.get('parameters') or {}).get('antecedent')]:
                if h and h!='0'*64:
                    need(h in by and by[h]<i,'RECEIPT_BACK_REFERENCE');es.add((i,by[h]))
        for j,s in enumerate(stages):
            # Stage observations point to recorded terminal receipts only after they exist.
            h=s['receipts'][-1];i=by[h]
            if i<prefix:es.add((n+j,i))
        return [list(x) for x in sorted(es)]
    graph={'schema':'mosaic.aclab.graph-revisions.v1','id':'ucm02-t3-fixture-receipts','domain':'system-dependencies','scope':'EXACT_DECLARED_FINITE_GRAPH','vertices':vertices,'revisions':[edges(cut),edges(n)]}
    facts={'queries':[{'case':'rollback-terminal-'+str(i),'revision':i,'source':n+4,'target':term,'expected':'CLOSED_CUT' if i==0 else 'PATH'} for i in (0,1)]}
    return graph,facts

def run_json(cmd,cwd,raw=None,timeout=180,env=None):
    p=subprocess.run([str(x) for x in cmd],cwd=cwd,input=raw,capture_output=True,timeout=timeout,env=env);need(p.returncode==0,'PROVIDER_FAILURE '+p.stderr.decode(errors='replace')[-2500:]);need(len(p.stdout)+len(p.stderr)<=16*1024*1024,'OUTPUT_LIMIT');return u.decode(p.stdout)

class Lifecycle:
    def __init__(self,inputs,work):
        self.ctx=o.Context(inputs,work);self.work=work;self.inputs=inputs.resolve();self.pins=u.spec('lifecycle-inputs.json');self.paths={k:(self.inputs/v['filename']).resolve() for k,v in self.pins.items()};self.out=None
        for k,p in self.paths.items():need(u.identity(p.read_bytes())=={x:self.pins[k][x] for x in ('bytes','sha256')},'LIFECYCLE_PIN '+k)
        self.arch=self.ctx.files['T6R006'];self.prior=u.decode(self.arch['bindings.json']);self.parent=u.decode(self.arch['summary.json']);self.mcct=self.ctx.mcct
    def plan(self):
        p=self.ctx.plan();nodes=[n for n in p['nodes'] if n['operation']=='cco.query'];ids=[n['id'] for n in nodes];w=self.prior['workload'][0];model={'schema':'ucm02.journal.subject.v1','input':w['input'],'expected':w['expected'],'trace':{'sha256':w['trace']['trace_sha256'],'bytes':w['trace']['trace_bytes']},'images':self.prior['images'],'source_manifest':self.prior['source_manifest'],'cco_closure':self.ctx.lock['gsm_closure'],'original_validation_required':True,'mode':'DISPOSABLE_FIXTURE_ONLY','authority_effect':'NONE'};subject={**model,'model_root':o.root('UCM02.T3.MODEL.V1',model)};contracts=model_contract(u.decode(self.ctx.tree['contracts/amcas-contract.json']),subject,self.ctx.projections)
        def add(id,operation,depends,projs,expected,effect='READ_ONLY',provider='LOCAL_INTEGRATION',timeout=120):
            n={'id':id,'issuer':'UCM02.BUILDER.FIXTURE','operation':operation,'provider':{'adapter':provider,'source_edition':self.ctx.lock['mcct_commit'],'contract':u.identity(self.ctx.tree['spec/maturity6r6-abi.json' if provider=='MCCT_R006' else 'spec/maturity6r3-abi.json'])},'subject':subject,'depends_on':sorted(depends),'obligation':{'expected':expected,'criterion':'EXACT_PREDECLARED_FIXTURE'},'budget':{'timeout_seconds':timeout,'input_bytes_max':64*1024*1024,'output_bytes_max':16*1024*1024},'effect':effect,'goorrt':{k:x['address'] for k,x in self.ctx.go.items()},'projections':{k:self.ctx.projections[k] for k in projs},**BOUND};n['attempt_id']=o.root('UCM02.T3.ATTEMPT.V1',n);nodes.append(n)
        add('model/constraints','journal.constraints',ids,['M-COM','M-BEH','M-REA','M-CMP'],[x['expected'] for x in contracts['variants']],'PURE_LOCAL_FIXTURE','MCCT_R003',180)
        add('model/obligations','journal.obligations',['model/constraints'],['M-COM','M-GOV','M-EVI'],{'rows':18,'discharged':0},'PURE_LOCAL_FIXTURE','MCCT_R003',180)
        add('lifecycle/rehearsal','journal.governed-rehearsal',['model/obligations'],list(self.ctx.projections),{'stages':STATES,'events':138,'operations':23,'shadow':12,'readbacks':4,'receipts':27,'rollback':True,'original_unchanged':True},'DELEGATED_DISPOSABLE_UGK_FIXTURE','MCCT_R006',480)
        add('learning/preference','journal.preference',['lifecycle/rehearsal'],['M-REA','M-CMP','M-EPI'],{'preferred':CAND,'calls':{BASE:276,CAND:1}})
        add('learning/graph','journal.graph',['learning/preference'],['M-EPI','M-EVI','M-FLO'],{'rows':68,'queries':2})
        add('learning/lineage','journal.learning-lineage',['learning/graph'],['M-EPI','M-EVI','M-GOV'],{'journal':'TRUE','governed_effect':'UNKNOWN','negative_findings':11,'held_consumable':False,'federation_binding':'MATCH_EXACT_EVALUATION_REPLAY'})
        add('authority/current-use','journal.current-use',['learning/lineage'],['M-AUT','M-GOV'],{'external':'REQUIRED'},'EXTERNAL_AUTHORITY','HELD')
        add('activation/live','journal.live',['authority/current-use'],['M-AUT','M-FLO'],{'external':'REQUIRED'},'EXTERNAL_EFFECT','HELD')
        body={'schema':'ucm02.lifecycle.plan.v1','subject':subject,'contracts':contracts,'inputs':self.pins,'source_manifest':o.source_manifest(),'nodes':nodes,'external_holds':self.parent['holds'],'fixture_scope':'NEW_OUTPUT_DIRECTORY_ONLY','predecessor_plan_root':p['plan_root'],**BOUND};return {**body,'plan_root':o.root('UCM02.T3.PLAN.V1',body)}
    def donor_src(self):
        if hasattr(self,'src'):return self.src
        import zipfile
        from io import BytesIO
        # Exact supplementary is pinned above. Verify every member of donor kit against its native manifest.
        z=zipfile.ZipFile(self.paths['supplementary']);prefix='supplementary-r001/ucm-r049-kit/';m=u.decode(z.read(prefix+'KIT-MANIFEST.json'));rows={x['path'][4:]:{'sha256':x['sha256'],'bytes':x['bytes']} for x in m['members'] if x['path'].startswith('src/')};tree={n[len(prefix+'src/'):]:z.read(n) for n in z.namelist() if n.startswith(prefix+'src/') and not n.endswith('/')};need({n:u.identity(b) for n,b in tree.items()}==rows,'DONOR_INVENTORY');self.src=self.work/'r049';o.emit_tree(tree,self.src);return self.src
    def worker(self, op, q, extra=(), budget=None):
        request = u.canonical(q)
        if budget is not None:
            budget.admit_request(request)
        path = self.work / ('request-' + op + '.json')
        path.write_bytes(request)
        env = {**os.environ, 'PYTHONPATH': os.pathsep.join(map(str, (*extra, self.donor_src(), self.mcct))),
               'PYTHONDONTWRITEBYTECODE': '1', 'LC_ALL': 'C', 'PYTHONHASHSEED': '0'}
        argv = [sys.executable, '-B', u.ROOT / 'lifecycle_worker.py', op, path]
        if budget is None:
            return run_json(argv, self.work, timeout=180, env=env)
        result = budget.capture(argv, self.work, env)
        need(result.returncode == 0, 'PROVIDER_FAILURE ' + result.stderr[-2500:].decode(errors='replace'))
        return u.decode(result.stdout)

    def learning_paths(self, budget):
        if not hasattr(self, 'learning_setup'):
            request = {'work': str(self.work / 'learning-donors'),
                       **{k: str(self.paths[k]) for k in ('atlas', 'aclab', 'private', 'supplementary')}}
            self.learning_setup = self.worker('setup', request, budget=budget)
        return self.learning_setup['paths']
    def contract_rows(self,plan):
        if not hasattr(self,'contracts'):self.contracts=self.worker('contracts',plan['contracts'])
        return self.contracts
    def native(self,lane,row,record):
        raw=bytes.fromhex(row['raw_hex']);need(len(raw)<=524288,'NATIVE_WIRE_LIMIT');b,im=self.ctx.build(lane);c=record if record is not None else o.capture([str(b)],self.work,raw,30,2*1024*1024);v=self.ctx.native_decode(c);need(o.exact(v,o.expectation(row['expected'])),'NATIVE_DONOR_DISAGREEMENT');return {'input':u.identity(raw),'executable':im,'outcome':v,'capture':c}
    def rehearsal(self,plan,out,passive):
        d=out/'rehearsal';args=[sys.executable,'-B',self.mcct/'tools/hlir-mosaicos-adoption.py','verify' if passive else 'qualify','--evidence' if passive else '--out',d];args += [x for k,p in self.paths.items() for x in ('--'+k,p)]
        if not passive:args+=['--authorize-fixture-execution']
        proc=subprocess.run([str(x) for x in args],cwd=self.mcct,capture_output=True,timeout=480);need(proc.returncode==0,'ADOPTION_PROVIDER '+(proc.stderr+proc.stdout).decode(errors='replace')[-3000:]);files=exactfiles(d);u.verify_manifest(files);s=u.decode(files['summary.json']);b=u.decode(files['bindings.json']);a=u.decode(files['adoption-plan.json']);st=u.decode(files['stages.json']);need(b['workload'][0]['input']==plan['subject']['input'] and b['workload'][0]['expected']==plan['subject']['expected'] and b['workload'][0]['trace']['trace_sha256']==plan['subject']['trace']['sha256'] and b['images']==plan['subject']['images'] and b['source_manifest']==plan['subject']['source_manifest'],'SAME_JOURNAL_SUBJECT');need(s['holds']==plan['external_holds'] and s['live_effect_grants']==0 and not a['live_switch_allowed'] and not a['public_release_allowed'] and a['original_ucm_validation_required'],'AUTHORITY_CEILING');need([x['stage'] for x in st]==STAGES,'STAGE_ROSTER');need(a['final_selector']==a['baseline']==u.decode(files['selector.json']),'ROLLBACK_SELECTOR');need(s['new_fixture']['new_orphans']==0,'NEW_ORPHANS');return {'stages':[x['status'] for x in st],'events':s['recorded_events'],'operations':s['historical_operations'],'shadow':s['shadow_provider_case_observations'],'readbacks':s['readback_observations'],'receipts':s['new_fixture']['receipt_count'],'rollback':s['new_fixture']['rollback_exact'],'original_unchanged':b['original_donor']['original_unchanged']},{'manifest':u.identity(files['SHA256SUMS']),'binding_root':a['subject_root'],'correspondence_root':a['correspondence_root'],'lineage_root':s['lineage_root'],'receipt_stream':u.identity(files['receipts.json']),'receipt_database':u.identity(files['ugk.sqlite']),'summary':s}
    def execute(self, n, plan, out, recorded=None, prior=None):
        # One monotonic deadline covers setup, all worker calls and acceptance of the result.
        budget = NodeBudget(n['budget']) if n['operation'] in LEARNING_OPERATIONS else None
        result = self._execute(n, plan, out, recorded, prior, budget)
        if budget is not None:
            budget.remaining_time()
        return result

    def _execute(self,n,plan,out,recorded,prior,budget):
        if n['operation']=='cco.query':return self.ctx.execute(n,recorded)
        op=n['operation'];details={};passive=recorded is not None
        if op=='journal.constraints':
            rows=self.contract_rows(plan)['constraints'];caps=[self.native('constraint',r,recorded['details']['native'][i]['capture'] if passive else None) for i,r in enumerate(rows)];decoded=[r['decoded'] for r in rows];value=[[r[k] for k in ('before_admissible','after_admissible','preserved')] for r in decoded];details={'native':caps,'donor':rows}
        elif op=='journal.obligations':
            r=self.contract_rows(plan)['obligation'];cap=self.native('obligation',r,recorded['details']['native']['capture'] if passive else None);actual=u.decode(bytes.fromhex(cap['capture']['stdout_hex']));need(actual==r['donor']['obligations'],'AMCAS_ROWS');value={'rows':len(actual),'discharged':0};details={'native':cap,'donor':r}
        elif op=='journal.governed-rehearsal':value,details=self.rehearsal(plan,out,passive)
        elif op=='journal.preference':
            shadow=readj(out/'rehearsal/stages.json')[1]['result'];calls={k:shadow[k][0]['native_calls']['reconstructed'] for k in (BASE,CAND)};need(all(shadow[k][0]['outcomes']['reconstructed']==plan['subject']['expected'] for k in calls),'PREFERENCE_BEFORE_CORRESPONDENCE');configs=[plan['contracts']['before'],plan['contracts']['variants'][0]['after']];q={'contract':plan['contracts']['contract']['realization_contract'],'candidates':[{'configuration':c,'metrics':{'NATIVE_CALLS':calls[c['PROVIDER']]}} for c in configs]};r=self.worker('preference',q,budget=budget);details={'request':q,'donor':r};value={'preferred':r['selected_configuration']['PROVIDER'],'calls':calls}
        elif op=='journal.graph':
            d=out/'rehearsal';graph,facts=receipt_graph(readj(d/'receipts.json'),readj(d/'stages.json'));r=self.worker('graph',{'graph':graph,'facts':facts},self.learning_paths(budget),budget=budget);value={'rows':r['rows_compared'],'queries':len(r['query_results'])};details={'graph':graph,'facts':facts,'actual_aclab':r,'donor_identities':{k:v for k,v in self.learning_setup.items() if k!='paths'},'scope':'RECEIPT_DEPENDENCY_ONLY_NOT_AUTHORITY'}
        elif op=='journal.learning-lineage':
            d=out/'rehearsal';f=readj(d/'feedback.json');v=readj(d/'lineage-link.json');need(f['admission']=='NOT_ESTABLISHED' and f['authority_effect']=='NONE' and v['parent_lineage_root']==self.prior['parent_lineage_head'],'LEARNING_BOUNDARY');value={'journal':f['journal_screen'],'governed_effect':f['governed_effect_fusion_screen'],'negative_findings':f['negative_findings_retained'],'held_consumable':f['historical_hold']['fixture_consumable']};details={k:u.identity((d/k).read_bytes()) for k in ('feedback.json','ultra-journal.json','thr.json','cmba.json','lineage-link.json')};payload={'plan.json':u.canonical(plan),'preceding-rows.json':u.canonical([prior[k] for k in sorted(prior)]),'provider-manifest.txt':(d/'SHA256SUMS').read_bytes(),'provider-receipts.json':(d/'receipts.json').read_bytes(),'provider-lineage.json':(d/'lineage-link.json').read_bytes(),'provider-feedback.json':(d/'feedback.json').read_bytes()};directory=self.work/'federation-binding';o.emit_tree(payload,directory);q={'payload_directory':str(directory),'meaning':{'plan_root':plan['plan_root'],'model_root':plan['subject']['model_root'],'provider_lineage':v['revision_root']},'admissibility':{'external_holds':plan['external_holds'],'historical_hold':f['historical_hold'],'authority_effect':'NONE','live_activation':'NOT_AUTHORIZED','obligations_discharged':0},'locality':{'jurisdiction':'UCM02.RESEARCH.UNBOUND','scope':'OFFLINE_FIXTURE'},'receipts':{'fixture_stream':u.identity((d/'receipts.json').read_bytes()),'provider_lineage':v['revision_root']}};r=self.worker('bind',q,self.learning_paths(budget),budget=budget);value['federation_binding']=r['cmba']['replay']['status'];details['federation_binding']=r;details['federation_payload_index']={k:u.identity(b) for k,b in sorted(payload.items())}
        else:raise ValueError('UNBOUND_OPERATION')
        return {'id':n['id'],'attempt_id':n['attempt_id'],'status':'MATCHED' if o.exact(value,n['obligation']['expected']) else 'DISAGREED','value':value,'details':details,'authorization':'NOT_ESTABLISHED',**BOUND}

def schedule(ctx,plan,out,records=None):
    prior={};rows=[]
    for n in o.topological(plan['nodes']):
        base={'id':n['id'],'attempt_id':n['attempt_id'],'authorization':'NOT_ESTABLISHED',**BOUND};blocked=[x for x in n['depends_on'] if prior[x]['status']!='MATCHED']
        if blocked:r={**base,'status':'DEPENDENCY_HELD','missing':blocked}
        elif n['effect'] in ('EXTERNAL_AUTHORITY','EXTERNAL_EFFECT'):r={**base,'status':'HELD','missing':'EXTERNAL_COMPETENT_DECISION'}
        elif n['effect'] in ('READ_ONLY','PURE_LOCAL_FIXTURE') or (n['id']=='lifecycle/rehearsal' and n['effect']=='DELEGATED_DISPOSABLE_UGK_FIXTURE'):
            try:r=ctx.execute(n,plan,out,None if records is None else records[n['id']],prior)
            except (ValueError,OSError,KeyError,IndexError,TypeError,subprocess.TimeoutExpired) as e:r={**base,'status':'PROVIDER_FAILURE','reason':str(e)}
        else:r={**base,'status':'HELD','missing':'UNSUPPORTED_EFFECT'}
        rows.append(r);prior[n['id']]=r
        if records is None:print(n['id'],r['status'],flush=True,file=sys.stderr)
    return rows

def evidence(plan,rows,occ):
    by={r['id']:r['status'] for r in rows};success=all(s==('HELD' if k=='authority/current-use' else 'DEPENDENCY_HELD' if k=='activation/live' else 'MATCHED') for k,s in by.items()) and len(by)==len(plan['nodes']);cor={'plan_root':plan['plan_root'],'rows':rows,'status':'PASS_INTEGRATED_FIXTURE_WITH_HOLDS' if success else 'HELD_LIFECYCLE','external_holds':plan['external_holds'],**BOUND};cr=o.root('UCM02.T3.CORRESPONDENCE.V1',cor);occ={**occ,'correspondence_root':cr};return {'schema':'ucm02.lifecycle.evidence.v1','correspondence':cor,'correspondence_root':cr,'occurrence':occ,'occurrence_root':o.root('UCM02.T3.OCCURRENCE.V1',occ),**BOUND}

def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='op',required=True);s.add_parser('discover')
    for op in ('plan','run','verify'):
        q=s.add_parser(op);q.add_argument('--inputs',type=Path,required=True);q.add_argument('--plan',type=Path,required=True)
        if op!='plan':q.add_argument('--out',type=Path,required=True)
        if op=='run':q.add_argument('--authorize-fixture-execution',action='store_true')
    a=p.parse_args()
    if a.op=='discover':print(u.canonical(u.spec('lifecycle-abi.json')).decode(),end='');return 0
    if a.op=='run':need(a.authorize_fixture_execution and sys.platform=='linux' and platform.machine()=='x86_64','FIXTURE_AUTHORIZATION_REQUIRED')
    with tempfile.TemporaryDirectory(prefix='ucm02-t3-') as tmp:
        c=Lifecycle(a.inputs,Path(tmp));plan=c.plan()
        if a.op=='plan':o.write_new(a.plan,plan);print(plan['plan_root']);return 0
        need(a.plan.read_bytes()==u.canonical(plan),'PLAN_MISMATCH');out=a.out.resolve();passive=a.op=='verify'
        if passive:
            files=exactfiles(out);u.verify_manifest(files);need(files['plan.json']==u.canonical(plan),'STORED_PLAN');need(set(files)=={'SHA256SUMS','plan.json','lifecycle.json'}|{'rehearsal/'+k for k in exactfiles(out/'rehearsal')},'EVIDENCE_INVENTORY');ev=readj(out/'lifecycle.json');rec={r['id']:r for r in ev['correspondence']['rows']};need(len(rec)==len(ev['correspondence']['rows'])==len(plan['nodes']),'RECORD_ROSTER');occ=dict(ev['occurrence']);occ.pop('correspondence_root');rows=schedule(c,plan,out,rec);need(o.exact(ev,evidence(plan,rows,occ)),'LIFECYCLE_REPLAY')
        else:
            out.mkdir(parents=True);o.write_new(out/'plan.json',plan);start=datetime.now(timezone.utc).isoformat();t=time.monotonic_ns();rows=schedule(c,plan,out);ev=evidence(plan,rows,{'started_utc':start,'duration_ns':time.monotonic_ns()-t,'platform':platform.platform(),'method':'FRESH_GOVERNED_FIXTURE'});o.write_new(out/'lifecycle.json',ev);seal(out)
        print(u.canonical({'status':ev['correspondence']['status'],'plan_root':plan['plan_root'],'correspondence_root':ev['correspondence_root'],'matched':sum(r['status']=='MATCHED' for r in rows),'nodes':len(rows),'passive_replay':passive,**BOUND}).decode(),end='');return int(ev['correspondence']['status']!='PASS_INTEGRATED_FIXTURE_WITH_HOLDS')
if __name__=='__main__':
    try:sys.exit(main())
    except (ValueError,OSError,KeyError,IndexError,subprocess.TimeoutExpired) as e:print('HELD:',str(e),file=sys.stderr);sys.exit(2)
