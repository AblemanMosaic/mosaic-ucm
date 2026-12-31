#!/usr/bin/env python3
"""UCM02 Turn 6: an in-process, standard-library hosted realization.
Run with python -I -S -B for the standalone qualification. In a clean Python
kernel import this module and call main(argv); the process audit fence is permanent.
This is not an untrusted-code sandbox or a way to bypass host policy.
"""
from pathlib import Path
import argparse
import collections
import importlib
import json
import os
import platform
import sys
import tempfile
import time
from datetime import datetime, timezone
from zipfile import ZipFile

# -I omits the script directory. Add our trusted, local source root explicitly.
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True
import ucm02 as u
import orchestrate as o
import workloads as w
import lifecycle
import provider_link as link

EDITION = 'UCM02.T6.R001'
PARENT = 'a76fb1bcd5f9d9fcf008a7a1340c51d7210feb26'
BOUND = o.BOUND
HOLDS = [g['id'] for g in u.spec('release-gates.json')['gates']]
CAPS = ('python_stdlib','source_read','scratch_write','subprocess','git','native_execution','linux_x86_64')
HOST_CAPS = dict.fromkeys(CAPS, False) | {'python_stdlib': True, 'source_read': True, 'scratch_write': True}
INPUT_KEYS = ('T6R004','T6R006','supplementary')
BLOCKED_EVENTS = frozenset(('subprocess.Popen','os.system','os.exec','os.posix_spawn','os.fork','os.forkpty','os.spawn','os.startfile','os.startfile/2','pty.spawn','ctypes.dlopen','socket.connect','socket.connect_ex','socket.bind','socket.getaddrinfo','socket.gethostbyname','socket.gethostbyname_ex'))

class Fence:
    """Diagnostic fail-closed audit fence for known process/effect entrypoints.
    Python audit hooks do not constitute a security sandbox. Never run untrusted code.
    """
    def __init__(self):
        self.denied = []
        self.installed = False
        self.confirmed = False
    def audit(self, event, args):
        if event == 'ucm02.hosted.fence.probe':
            self.confirmed = True
        if event in BLOCKED_EVENTS:
            self.denied.append(event)
            raise PermissionError('HOSTED_EFFECT_UNAVAILABLE:'+event)
    def install(self):
        if not self.installed:
            sys.addaudithook(self.audit)
            sys.audit('ucm02.hosted.fence.probe')
            require(self.confirmed,'AUDIT_FENCE_INSTALL_FAILED')
            self.installed = True
        return self

FENCE = Fence()

def require(ok, reason):
    u.require(ok, reason)

def negotiate(requested, capabilities):
    require(set(capabilities)==set(CAPS) and all(type(v) is bool for v in capabilities.values()), 'CAPABILITY_DECLARATION')
    profiles = u.spec('bootstrap-abi.json')['profiles']
    require(requested in ('AUTO', *profiles), 'UNKNOWN_PROFILE')
    missing = {p:[c for c in spec['requirements'] if not capabilities[c]] for p,spec in profiles.items()}
    chosen = ('HYBRID' if not missing['HYBRID'] else 'HOSTED') if requested=='AUTO' else requested
    if chosen=='NATIVE': status='HELD_NATIVE_FEDERATION'
    elif missing[chosen]: status='HELD_ENVIRONMENT_CAPABILITY'
    elif chosen=='HYBRID': status='HYBRID_HANDOFF_ONLY'
    else: status='HOSTED_ELIGIBLE_FOR_FIXTURE_PLANNING'
    return {'requested':requested,'selected':chosen,'status':status,'capabilities':capabilities,'missing':missing,'basis':'DECLARED_CAPABILITIES_NOT_EXECUTABLE_PROBES','fallback_after_refusal':False,**BOUND}

def verify_sources(distribution):
    root=Path(distribution).resolve(); lock=u.spec('hosted-source-pins.json'); expected=lock['files']; found={}
    for group in lock['groups']:
        base=root/'constituents'/group
        require(base.is_dir() and not base.is_symlink(), 'SOURCE_GROUP_MISSING:'+group)
        for p in base.rglob('*'):
            require(not p.is_symlink(), 'SOURCE_SYMLINK')
            if p.is_file():
                name=p.relative_to(root).as_posix();require(name in expected,'UNPINNED_PROVIDER_FILE:'+name)
                found[name]=u.digest(p.read_bytes())
    require(found==expected,'PROVIDER_SOURCE_INVENTORY_OR_DIGEST')
    return {'groups':lock['groups'],'files_verified':len(found),'source_lock':u.identity((ROOT/'spec/hosted-source-pins.json').read_bytes()),'parent_distribution_sha256':lock['parent_distribution_sha256']}

def input_pins():
    l=u.spec('source-lock.json')['inputs'];return {k:l[k] if k!='supplementary' else u.spec('lifecycle-inputs.json')[k] for k in INPUT_KEYS}

def read_inputs(directory):
    require(directory is not None,'PINNED_INPUT_DIRECTORY_REQUIRED')
    pins=input_pins();paths={};evidence={}
    for k,p in pins.items():
        path=Path(directory)/p['filename']; require(path.is_file() and not path.is_symlink(), 'INPUT_MISSING:'+k)
        raw=path.read_bytes();require(u.identity(raw)=={f:p[f] for f in ('bytes','sha256')},'INPUT_PIN:'+k);paths[k]=path.resolve()
        if k!='supplementary':
            files=u.unzip(raw);u.verify_manifest(files);evidence[k]=files
    return paths,evidence

def reduced(v):
    return {'status':'COMPUTED',**u.identity(bytes.fromhex(v['output_hex']))} if v['status']=='COMPUTED' else v

def budget(input_max=4*1024*1024, output_max=4*1024*1024, seconds=120):
    return {'input_bytes_max':input_max,'output_bytes_max':output_max,'timeout_seconds':seconds,'enforcement':'canonical federation request plus explicitly measured provider-bound frames/archive/context bytes; cooperative checks; no hard allocation, filesystem or preemptive time cap'}

def make_node(id,op,request,expected,depends=(),projections=(),effect='PURE_LOCAL_FIXTURE',limits=None,provider=None):
    addresses={r['key']:r['address'] for r in u.spec('jurisdictions.json')['projections']}
    n={'id':id,'issuer':'UCM02.BUILDER.FIXTURE','operation':op,'request':request,'subject':u.identity(u.canonical(request)),
       'depends_on':sorted(depends),'projections':{k:addresses[k] for k in projections},'effect':effect,
       'provider':provider or {'realization':'HOSTED','entry':op,'source_identity':'PINNED_EXPANDED_TREE','authority_effect':'NONE'},
       'budget':limits or budget(),'obligation':{'criterion':'EXACT_TYPED_MATCH','expected':expected},**BOUND}
    n['attempt_id']=o.root('UCM02.T6.PLAN_SLOT.V1',n)
    return n

class Hosted:
    def __init__(self, distribution, inputs=None, workload='link-frame'):
        self.distribution=Path(distribution).resolve();self.workload=workload
        self.sources=verify_sources(self.distribution)
        self.paths,self.ev=read_inputs(inputs) if workload=='recorded-lifecycle' else ({},{})
        self.programs={};self.prepared=False
    def prepare(self):
        require(FENCE.installed,'AUDIT_FENCE_REQUIRED')
        if self.prepared:return
        c=self.distribution/'constituents'
        paths=[c/'CCO',c/'MCCT',c/'UCM-r049/src',c/'UGK-r178',c/'ACLab/src',c/'CGRE/src',c/'Computational-Ultra/src',c/'Computational-Ultra/vendor/semcrys/src',c/'CMBA-wheel-contents']
        # Fresh process/kernel is required: do not silently reuse a different donor edition.
        roots=('cco_queries','cco_resources','mcct_boot4r3','mcct_general2','mcct_substrate6r4','ucm','uclop','ugk','mosaic_aclab','mosaic_cgre','ultra','atlas_b','cmba_core','semcrys')
        for name in roots:
            require(name not in sys.modules,'DONOR_ALREADY_LOADED:'+name)
        sys.path[:0]=[str(p) for p in paths]
        sys.setrecursionlimit(max(sys.getrecursionlimit(),10000))
        self.prepared=True
    def plan(self, parameters, capabilities):
        decision=negotiate('HOSTED',capabilities);require(decision['status']=='HOSTED_ELIGIBLE_FOR_FIXTURE_PLANNING','ENVIRONMENT_HELD')
        nodes=[];add=nodes.append
        if self.workload=='link-frame':
            require(set(parameters)=={'framed_input_bytes_max'},'LINK_PARAMETERS');ceiling=parameters['framed_input_bytes_max'];require(type(ceiling) is int and 0<=ceiling<=524288,'LINK_CEILING_RANGE')
            raw=link.pinned('qty-word.bin');within=len(raw)<=ceiling
            expected={'resource_decision':'SATISFIED' if within else 'REFUSED','outcome':'LINKED' if within else 'REFUSED_AT_ADAPTER','input_bytes':len(raw),'output_bytes':len(link.expected_frame(raw)) if within else 0,'hosted_dispatches':int(within),'native_dispatches':0}
            add(make_node('link/frame','mcct.link-with-byte-ceiling',{'frame':u.identity(raw),'framed_input_bytes_max':ceiling},expected,projections=('M-RES','M-CMP','M-EVI','M-AUT'),provider={'realization':'HOSTED','entry':'mcct_boot4r3.model.make/link_reference + source_oracle.execute + reference.evaluate','source_edition':u.spec('source-lock.json')['mcct_commit'],'native_comparison_source':link.COMPILER,'authority_effect':'NONE'}))
        elif self.workload=='recorded-lifecycle':
            require(parameters=={},'JOURNAL_PARAMETERS');r4=self.ev['T6R004'];r6=self.ev['T6R006'];bindings=u.decode(r6['bindings.json']);source=u.spec('source-lock.json');roster={c['id']:c for c in u.decode(r4['roster.json'])};cases={c['id']:c for c in u.decode(r4['cases.json'])}
            for x in u.spec('jurisdictions.json')['projections']:
                k=x['key'];add(make_node('projection/'+k,'cco.query',{'command':'project','target':k},x['address'],projections=(k,)))
            for k in o.recipe()['goorrt']:
                add(make_node('bridge/'+k,'cco.query',{'command':'inspect','target':k},o.registry()['goorrt'][k]['address'],projections=('M-SEM','M-STR','M-COM')))
            projection_ids=[n['id'] for n in nodes]
            ids=o.recipe()['cases'];sr=[roster[k] for k in ids if roster[k]['lane']=='source'];witness=u.decode(r4['source-witness.json'])['records']
            add(make_node('ucm/source-witness','ucm.i64.witness',{'cases':[c['id'] for c in sr],'subjects':[u.identity(bytes.fromhex(c['raw_hex'])) for c in sr]}, {c['id']:witness[c['id']] for c in sr},projection_ids,('M-CMP','M-EVI')))
            for k in ids:
                c=roster[k];expected=c['expected'];require(cases[k]['actual'] and all(o.exact(v,expected) for v in cases[k]['actual'].values()),'HISTORICAL_NATIVE_CORRESPONDENCE:'+k)
                add(make_node('compute/'+k,'mcct.hosted.'+c['lane'],{'case':k,'wire':u.identity(bytes.fromhex(c['raw_hex']))},reduced(expected),projection_ids+(['ucm/source-witness'] if c['lane']=='source' else []),('M-CMP','M-REA','M-EVI'),provider={'realization':'HOSTED','entry':'HLIR independent source + checked-IR interpreters','reference':'original lane reference','source_edition':source['mcct_commit'],'authority_effect':'NONE'}))
            add(make_node('journal/original-validation','journal.ucm.validate',{'input':bindings['workload'][0]['input']},bindings['original_donor']['historical_validation']['r049'],projection_ids,('M-EVI','M-GOV'),provider={'realization':'HOSTED','entry':'UCM CampaignJournal.verify_read_only + separately derived gateway reference signature provider','crypto_profile':'UGK_REFERENCE_ONLY','original_production_validator_replaced':False,'authority_effect':'NONE'}))
            for b in bindings['workload']:
                method='specialized-reference' if b['id']=='recorded-s4b' else 'hlir-interpreted'
                add(make_node('journal/'+b['id'],'journal.observe',{'case':b['id'],'input':b['input'],'method':method},b['expected'],['journal/original-validation'] if method=='specialized-reference' else projection_ids,('M-CMP','M-EVI','M-REA'),provider={'realization':'HOSTED','entry':method,'source_edition':source['mcct_commit'],'authority_effect':'NONE'}))
            require(u.decode(r4['summary.json'])['receipt_bodies_verified'],'R004_RECEIPT_STANDING');require(u.decode(r6['fixture-verification.json'])['receipt_bodies_and_linkage_verified'],'R006_RECEIPT_STANDING')
            add(make_node('governance/recorded-r004','ugk.replay-r004',{'archive':input_pins()['T6R004']['sha256']},{'receipt_count':126,'retained_in_doubt':1,'recovery_effect_reexecutions':0},['compute/'+k for k in ids],('M-AUT','M-GOV','M-EVI'),effect='READ_ONLY'))
            add(make_node('governance/recorded-r006','ugk.replay-r006',{'archive':input_pins()['T6R006']['sha256']},{'receipt_count':27,'rollback_exact':True,'new_orphans':0},['journal/'+b['id'] for b in bindings['workload']],('M-AUT','M-GOV','M-EVI'),effect='READ_ONLY'))
            add(make_node('learning/graph','aclab.receipt-graph',{'archive':input_pins()['T6R004']['sha256']},{'rows':276,'queries':12,'held_consumable':False},['governance/recorded-r004'],('M-EPI','M-EVI','M-FLO')))
            add(make_node('learning/motifs','ultra.screen',{'motifs':['O024','O039','O049']},{'O024':'UNKNOWN','O039':'TRUE','O049':'TRUE','records':803},['learning/graph'],('M-EPI','M-EVI')))
            add(make_node('lineage/bind','cmba.thr.bind',{'scope':'FRESH_HOSTED_OBSERVATIONS_ONLY'}, {'thr':'VERIFIED','cmba':'MATCH_EXACT_EVALUATION_REPLAY'},['learning/motifs','governance/recorded-r006'],('M-EVI','M-GOV')))
            add(make_node('authority/current-use','journal.current-use',{'scope':'CURRENT_USE'},{'external':'REQUIRED'},['lineage/bind'],('M-AUT','M-GOV'),effect='EXTERNAL_AUTHORITY'))
            add(make_node('activation/live','journal.live',{'scope':'LIVE_ACTIVATION'},{'external':'REQUIRED'},['authority/current-use'],('M-AUT','M-FLO'),effect='EXTERNAL_EFFECT'))
        else:raise ValueError('UNKNOWN_WORKLOAD')
        p={'schema':'ucm02.hosted.plan.v1','edition':EDITION,'source_parent':PARENT,'workload':self.workload,'parameters':parameters,'selection':decision,'source_manifest':o.source_manifest(),'provider_sources':self.sources,'inputs':input_pins() if self.paths else {},'nodes':o.topological(nodes),'external_holds':HOLDS,**BOUND}
        return {**p,'plan_root':o.root('UCM02.T6.HOSTED.PLAN.V1',p)}
    def interpreted(self,key,make,raw,expected):
        from mcct_general2 import source_oracle,reference
        if key not in self.programs:self.programs[key]=make()
        image,program=self.programs[key];a=source_oracle.execute(program,raw);b=reference.evaluate(image,raw)
        require(o.exact(a,b) and o.exact(a,expected),'INTERPRETER_CORRESPONDENCE:'+key)
        return a,{'source_oracle':reduced(a),'checked_ir':reduced(b),'reference':reduced(expected),'hlir_limits':image['config']['limits']}
    def admit(self, raw, label):
        require(type(raw) is bytes,'REQUEST_BYTES_TYPE');require(len(raw)<=self.input_left,'PROVIDER_INPUT_BYTES_LIMIT');self.input_left-=len(raw);self.measurements.append({'label':label,**u.identity(raw)})
    def execute(self,n,plan,out,recorded=None,prior=None):
        self.prepare();op=n['operation'];q=n['request'];details={};value=None
        if op=='cco.query':
            import cco_queries
            x=cco_queries.query(self.distribution/'constituents/CCO',{'abi':cco_queries.ABI,'op':q['command'],'edition':'r002','target':q['target']});require(x['closure_sha256']==u.spec('source-lock.json')['gsm_closure'],'CCO_CLOSURE');value=x['result']['projection' if q['command']=='project' else 'object']['address'];details={'method':'ACTUAL_CCO_PYTHON_QUERY','result':u.identity(u.canonical(x))}
        elif op=='mcct.link-with-byte-ceiling':
            import cco_resources
            from mcct_boot4r3 import model
            raw=link.pinned('qty-word.bin');self.admit(raw,'link-frame');require(u.identity(raw)==q['frame'],'LINK_FRAME_BINDING');limit=q['framed_input_bytes_max'];case=link.resource_case(raw,limit,n['invocation_id']);x=cco_resources.evaluate(self.distribution/'constituents/CCO',case);require(x['profile_sha256']==link.BYTE_PROFILE and x['closure_sha256']==link.CLOSURE and x['authority_effect']=='NONE','CCO_RESOURCE_EDITION');byte=x['outcomes'][0]['byte_decision'];admit=byte['disposition']=='SATISFIED';require(admit==(len(raw)<=limit) and byte['code']==('WITHIN_BYTE_LIMIT' if admit else 'BYTE_LIMIT_EXCEEDED'),'BYTE_DECISION')
            details={'cco_evaluation':x,'cco_case':case,'measurement':u.identity(raw),'native_dispatch':False,'method':'PRE_DISPATCH_CCO_BYTE_LIMIT','interpretation':None}
            value={'resource_decision':byte['disposition'],'outcome':'REFUSED_AT_ADAPTER','input_bytes':len(raw),'output_bytes':0,'hosted_dispatches':0,'native_dispatches':0}
            if admit:
                expect=model.link_reference(raw);r,obs=self.interpreted('link',lambda:model.make('link'),raw,expect);require(r['status']=='COMPUTED' and bytes.fromhex(r['output_hex'])==link.expected_frame(raw),'T5_LINK_CORRESPONDENCE');details['interpretation']=obs;value.update(outcome='LINKED',output_bytes=len(bytes.fromhex(r['output_hex'])),hosted_dispatches=1)
        elif op=='ucm.i64.witness':
            from mcct_substrate6r4.source_witness import run
            roster={c['id']:c for c in u.decode(self.ev['T6R004']['roster.json'])};cs=[roster[k] for k in q['cases']];require([u.identity(bytes.fromhex(c['raw_hex'])) for c in cs]==q['subjects'],'DONOR_SUBJECT');self.admit(u.canonical(cs),'ucm-source-witness-request');value=run(cs);details={'method':'ACTUAL_UCM_R049_SOURCE_CALL'}
        elif op.startswith('mcct.hosted.'):
            from mcct_substrate6r4 import model
            c=next(c for c in u.decode(self.ev['T6R004']['roster.json']) if c['id']==q['case']);raw=bytes.fromhex(c['raw_hex']);lane=c['lane'];self.admit(raw,'hlir-application-input');require(u.identity(raw)==q['wire'],'WIRE_BINDING');expected=model.reference(lane,raw);require(o.exact(expected,c['expected']),'HISTORICAL_EXPECTATION');r,details=self.interpreted(lane,lambda:model.make(lane),raw,expected);value=reduced(r);details['method']='ACTUAL_HLIR_INTERPRETED'
        elif op=='journal.ucm.validate':
            from ucm.journal import CampaignJournal
            import hosted_derivation
            derivation=hosted_derivation.verify(self.distribution)
            from hosted_gateway_reference import validate_operation_history
            from uclop.canonical import root
            prefix='supplementary-r001/receipts/state/ucm/'
            with ZipFile(self.paths['supplementary']) as z:
                data={u.safe_name(x[len(prefix):]):z.read(x) for x in z.namelist() if x.startswith(prefix) and not x.endswith('/')}
            require(u.identity(data['journal/EVENTS.jsonl'])==q['input'],'JOURNAL_INPUT');self.admit(data['journal/EVENTS.jsonl'],'journal-events');self.admit(data['journal/HEAD.json'],'journal-head');
            with tempfile.TemporaryDirectory(prefix='ucm02-hosted-journal-') as t:
                p=Path(t);o.emit_tree(data,p/'recorded');d=p/'recorded';ev=CampaignJournal(d/'journal').verify_read_only();states={};counts=collections.Counter()
                for event in ev:
                    if event['event_type']!='OPERATION_AUTHORIZED':continue
                    c=event['payload']['contract'];r=validate_operation_history(operation_id=c['operation_id'],events=ev,expected_issuer_public_key_hex=c['permit']['issuer_public_key_hex'],expected_jurisdiction_root=c['jurisdiction_root'],expected_revocation_registry_root=c['revocation_registry']['revocation_registry_root']);counts[r['state']['state']]+=1;states[c['operation_id']]=r['state']
                require(lifecycle.exactfiles(d)==data,'ORIGINAL_MUTATED');value={'events':len(ev),'operation_count':len(states),'states':dict(counts),'state_set_root':root(states),'trust_anchor_scope':'SUPPLIED_HISTORICAL_RECORDS_NOT_INDEPENDENT_TRUST_ROOT','authority_effect':'NONE'};details={'method':'UCM_R049_JOURNAL_AND_SOURCE_DERIVED_REFERENCE_CRYPTO_VALIDATOR','original_unchanged':True,'signature_realization':derivation,'trust_root':'NOT_ESTABLISHED'}
        elif op=='journal.observe':
            from mcct_substrate6r6 import model as adoption
            from mcct_general5 import journal
            raw=dict(adoption.workload(self.paths['supplementary']))[q['case']];self.admit(raw,'journal-observer-input');require(u.identity(raw)==q['input'],'JOURNAL_SUBJECT');expect=journal.expected(raw,'observe')
            if q['method']=='hlir-interpreted':r,details=self.interpreted('journal',lambda:journal.make('observe'),raw,expect);details['method']='ACTUAL_HLIR_INTERPRETED'
            else:r=expect;details={'method':'SPECIALIZED_PYTHON_JOURNAL_REFERENCE','full_hlir_interpretation':False}
            value=reduced(r)
            if r['status']=='COMPUTED':details['trace']=journal.trace_info(raw,r)
            details['historical_native_comparison']=True
            b=next(b for b in u.decode(self.ev['T6R006']['bindings.json'])['workload'] if b['id']==q['case']);require(b['expected']==value,'R006_HISTORICAL_EXPECTED');shadow=u.decode(self.ev['T6R006']['stages.json'])[1]['result'];require(all(next(x for x in rows if x['id']==q['case'])['outcomes'][lane]==value for rows in shadow.values() for lane in ('direct','reconstructed')),'R006_HISTORICAL_NATIVE_CAPTURE')
        elif op.startswith('ugk.replay-'):
            from mcct_substrate6r5.model import materialize
            key='T6R004' if op.endswith('r004') else 'T6R006';files=self.ev[key];self.admit((self.paths[key]).read_bytes(),'sealed-evidence-archive');require(q['archive']==input_pins()[key]['sha256'],'GOVERNANCE_ARCHIVE');
            with tempfile.TemporaryDirectory(prefix='ucm02-hosted-ugk-') as t:
                p=Path(t)/'evidence';materialize(files,p)
                if key=='T6R004':
                    from mcct_substrate6r4.replay import verify
                    v=verify(p);value={k:v[k] for k in ('receipt_count','retained_in_doubt','recovery_effect_reexecutions')}
                else:
                    from mcct_substrate6r6.fixture import verify
                    v=verify(p);value={k:v[k] for k in ('receipt_count','rollback_exact','new_orphans')}
                require(lifecycle.exactfiles(p)==files,'HISTORICAL_EVIDENCE_CHANGED')
            details={'method':'ACTUAL_UGK_READ_ONLY_REPLAY','replayed':v,'fresh_grants':0,'fresh_effects':0}
        elif op=='aclab.receipt-graph':
            from mcct_substrate6r5.model import project
            from mosaic_aclab import core
            import hosted_derivation
            derivation=hosted_derivation.verify_reachability(self.distribution)
            from hosted_reachability_reference import Reachability
            graph,facts=project(self.ev['T6R004']);self.admit(u.canonical({'graph':graph,'facts':facts}),'graph-and-query-request');core.validate(graph);count=len(graph['vertices']);c=Reachability(count,graph['revisions'][0]);frames=[{'rows':c.opens(),'affected':[]}];physical=[count]
            for edges in graph['revisions'][1:]:
                affected=c.patch(edges);frames.append({'rows':c.opens(),'affected':affected});physical.append(len(affected))
            selective=core.observation(graph,frames);full=core.independent(graph);require(selective==full,'ACLAB_CORRESPONDENCE');check=core.check(graph,selective,core.root(graph));queries=[]
            for query in facts['queries']:
                r=core.query(graph,query['revision'],query['source'],query['target']);require(r['kind']==query['expected'],'QUERY_DISPOSITION');v=core.verify_query(graph,r,core.root(graph),core.root(r));queries.append({'case':query['case'],'witness':r,'verification':v})
            held=next(x for x in facts['output_register'] if x['case']=='publish-in-doubt');value={'rows':count*len(frames),'queries':len(queries),'held_consumable':held['fixture_consumable']};details={'method':'ACTUAL_ACLAB_CORE_AND_SOURCE_EXTRACTED_CGRE_PYTHON_REACHABILITY','realization_derivation':derivation,'correspondence':check,'physical_rows':physical,'queries':queries,'authority_from_reachability':False}
        elif op=='ultra.screen':
            import ultra,atlas_b,hosted_derivation
            derivation=hosted_derivation.verify_legend(self.distribution)
            from hosted_legend_reference import verify_meta
            from mcct_substrate6r5.model import project,context
            _,facts=project(self.ev['T6R004']);ctx=context(facts);self.admit(u.canonical(ctx),'motif-context');d=self.distribution/'constituents/Computational-Ultra';screens={}
            # Exact published JSON payload reconstructed at packaging time from the pinned seekable legend.
            class HostedLegend(ultra.Store):
                def __init__(self, directory, data):
                    self.meta=verify_meta(ultra.read(directory/'snapshot.json'),ultra.read(directory/'registry.json'));self.directory=self.meta['directory'];self.by_key={(x['kind'],x['key']):x for x in self.directory};self.tmp=None;self.mode='json'
                    files=ultra.checked(ultra.read(directory/'payloads.json'));require(files['snapshot_root']==self.meta['root'],'PAYLOAD_SNAPSHOT');require(u.identity(data)==files['files']['records.json'],'PAYLOAD_BYTES');self.rows=json.loads(data);require(len(self.rows)==len(self.directory),'ROW_COUNT');self.reader=None
            data=(ROOT/'fixtures/hosted/legend-records.json').read_bytes();self.admit(data,'exact-published-legend-json')
            with HostedLegend(d/'legend/v4',data) as st:
                pins=u.decode((d/'contracts/source-pins.json').read_bytes());require(st.meta['root']==pins['snapshot_root'] and st.meta['registry_root']==pins['registry_root'],'LEGEND_ROOT');records=len(st.all());
                for k in q['motifs']:
                    motif=st.by_id('MOTIF',k);require(motif['payload']['contract']==atlas_b.CONTRACTS[k],'MOTIF_CONTRACT');screens[k]=atlas_b.screen(k,ctx);require(screens[k]['CM1_admission']=='NOT_ESTABLISHED' and not screens[k]['execution_authorized'],'MOTIF_AUTHORITY')
            value={**{k:v['truth'] for k,v in screens.items()},'records':records};details={'method':'ACTUAL_ULTRA_SCREEN_EXACT_PUBLISHED_JSON','payload':u.identity(data),'registry_derivation':derivation,'screens':screens,'context':ctx}
        elif op=='cmba.thr.bind':
            from ucm.thr_cas import build_thr_manifest,verify_thr_manifest
            from cmba_core import bindings as b,evaluation as e,registry as r
            payload={'plan.json':u.canonical(plan),'prior.json':u.canonical([prior[k] for k in sorted(prior)])};self.admit(payload['plan.json'],'lineage-plan');self.admit(payload['prior.json'],'lineage-preceding-rows');admissibility={'external_holds':HOLDS,'historical_hold':'IN_DOUBT_HELD','authority_effect':'NONE'};receipts={'mode':'HISTORICAL_READ_ONLY','archives':{k:input_pins()[k]['sha256'] for k in ('T6R004','T6R006')}};thr=build_thr_manifest(application_id='UCM02-T6-HOSTED',payloads=payload,meaning={'plan_root':plan['plan_root'],'realization':'HOSTED'},admissibility=admissibility,locality={'scope':'IN_PROCESS_PYTHON'},receipts=receipts);require(verify_thr_manifest(thr,payloads=payload)==thr,'THR_REPLAY');values={'ucm02.thr':thr,'ucm02.dispositions':admissibility,'ucm02.receipts':receipts};profile=b.profile_reference(r.contract('cmba.generic'));dims=[b.dimension(k,'observable-record','ucm02.t6.'+k.split('.')[-1]+'.v1',v,critical=False) for k,v in sorted(values.items())];binding=b.bind(profile,dims,relations=[b.relation('thr-body','references-native-root',b.reference('mosaic.ucm.thr-body',thr['h_body']))]);inspection=b.inspect(binding,values,expected_root=binding['binding_root']);ctx=e.context_for(binding,epoch=0,jurisdiction='ucm02-t6-hosted');ctx['authority_snapshot']={'recognition':'NOT_ESTABLISHED','authority_effect':'NONE'};receipt=e.evaluate(binding,values,ctx);replay=e.replay(receipt,binding,values,ctx);require(receipt['body']['result']['status']=='MATCH_FOR_SUPPLIED_EVIDENCE' and replay['status']=='MATCH_EXACT_EVALUATION_REPLAY','CMBA_REPLAY');value={'thr':'VERIFIED','cmba':replay['status']};details={'method':'ACTUAL_THR_CMBA_EXPANDED_PINNED_PYTHON','thr':thr,'binding':binding,'inspection':inspection,'receipt':receipt,'replay':replay}
        else:raise ValueError('UNBOUND_HOSTED_ROUTE:'+op)
        return {'id':n['id'],'attempt_id':n['attempt_id'],'status':'MATCHED' if o.exact(value,n['obligation']['expected']) else 'DISAGREED','value':value,'details':details,'authorization':'NOT_ESTABLISHED',**BOUND}

class HostedDispatcher:
    def __init__(self,ctx,run_id):self.ctx=ctx;self.run_id=run_id
    def execute(self,node,plan,out,recorded,prior):
        start=time.monotonic();limits=node['budget'];self.ctx.input_left=limits['input_bytes_max'];self.ctx.measurements=[];self.ctx.admit(u.canonical(node['request']),'federation-request');inv=w.invocation(self.run_id,node['attempt_id']);n=dict(node,invocation_id=inv)
        try:result=self.ctx.execute(n,plan,out,None,prior)
        except ImportError as exc:raise ValueError('HOSTED_DEPENDENCY_UNAVAILABLE:'+str(exc)) from exc
        output=u.canonical(result);require(len(output)<=limits['output_bytes_max'],'RESPONSE_BYTES_LIMIT');require(time.monotonic()-start<limits['timeout_seconds'],'COOPERATIVE_DEADLINE_EXCEEDED');result['invocation_id']=inv;result['resource_observation']={'measured_input_bytes':limits['input_bytes_max']-self.ctx.input_left,'input_roster':self.ctx.measurements,'provider_row_bytes_before_envelope':len(output),'cooperative_deadline':'WITHIN_LIMIT','native_dispatches':0};return result

def occurrence(ctx,plan,start,out):
    w.validate_start(start,plan);require(start.get('realization')=='HOSTED','START_PROFILE');before=len(FENCE.denied);rows=lifecycle.schedule(HostedDispatcher(ctx,start['run_id']),plan,out);nodes={n['id']:n for n in plan['nodes']};good=True
    for row in rows:
        n=nodes[row['id']];slot=n['attempt_id'];expected={'EXTERNAL_AUTHORITY':'HELD','EXTERNAL_EFFECT':'DEPENDENCY_HELD'}.get(n['effect'],'MATCHED');good &= row['status']==expected;row['slot_id']=slot;row['decision_id']=o.root('UCM02.T6.DECISION.V1',[start['run_id'],slot]);row.setdefault('invocation_id',None if row['status'] in ('HELD','DEPENDENCY_HELD') else w.invocation(start['run_id'],slot))
    denied=FENCE.denied[before:];body={'schema':'ucm02.hosted.occurrence.v1','edition':EDITION,'workload':plan['workload'],'plan_root':plan['plan_root'],'start':start,'rows':rows,'external_holds':HOLDS,'process_audit':{'fence_installed':FENCE.installed,'blocked_attempts':denied,'native_dispatches':0,'new_grants':0,'new_effects':0},'status':'MATCHED_WITH_EXTERNAL_HOLDS' if good and not denied else 'HELD_WORKLOAD',**BOUND};return {**body,'occurrence_root':o.root('UCM02.T6.HOSTED.OCCURRENCE.V1',body)}

def summarize(result):
    return {'edition':EDITION,'workload':result['workload'],'status':result['status'],'plan_root':result['plan_root'],'occurrence_root':result['occurrence_root'],'run_id':result['start']['run_id'],'nodes':len(result['rows']),'matched':sum(r['status']=='MATCHED' for r in result['rows']),'held':sum(r['status'] in ('HELD','DEPENDENCY_HELD') for r in result['rows']),'external_holds':len(result['external_holds']),'process_audit':result['process_audit'],**BOUND}

def run_occurrence(ctx,plan,out):
    out.mkdir(parents=True,exist_ok=False);start={**w.start_record(plan),'realization':'HOSTED','python':list(sys.version_info[:3]),'isolated':bool(sys.flags.isolated),'no_site':bool(sys.flags.no_site)};w.write(out/'plan.json',plan);w.write(out/'start.json',start);result=occurrence(ctx,plan,start,out);w.write(out/'occurrence.json',result);lifecycle.seal(out);return result

def verify_occurrence(ctx,plan,out,expected_root=None):
    files=lifecycle.exactfiles(out);require(set(files)=={'SHA256SUMS','plan.json','start.json','occurrence.json'},'EVIDENCE_INVENTORY');u.verify_manifest(files);require(files['plan.json']==u.canonical(plan),'STORED_PLAN');stored=u.decode(files['occurrence.json']);require(expected_root is None or stored['occurrence_root']==expected_root,'OCCURRENCE_PIN');result=occurrence(ctx,plan,u.decode(files['start.json']),out);require(files['occurrence.json']==u.canonical(result),'PASSIVE_REPLAY_DISAGREEMENT');return result

def compare(left,right):
    def load(p):
        files=lifecycle.exactfiles(p);u.verify_manifest(files);ev=u.decode(files['occurrence.json']);q=dict(ev);root=q.pop('occurrence_root');require(root==o.root('UCM02.T6.HOSTED.OCCURRENCE.V1',q),'OCCURRENCE_ROOT');return ev,u.decode(files['plan.json'])
    a,pa=load(left);b,pb=load(right);require(pa==pb and a['start']['run_id']!=b['start']['run_id'],'COMPARE_SAME_PLAN_DISTINCT_RUNS');
    def semantics(x):return [(r['id'],r['status'],r.get('value')) for r in x['rows']]
    require(o.exact(semantics(a),semantics(b)),'COMPUTATIONAL_DISAGREEMENT');return {'status':'MATCHED_DISTINCT_OCCURRENCES','plan_root':pa['plan_root'],'occurrence_roots':[a['occurrence_root'],b['occurrence_root']],'matched_decisions':len(a['rows']),**BOUND}

def main(argv=None):
    FENCE.install();p=argparse.ArgumentParser(description=__doc__);p.add_argument('--distribution',type=Path,default=ROOT.parent);s=p.add_subparsers(dest='command',required=True);s.add_parser('discover');sel=s.add_parser('select');sel.add_argument('--profile',choices=('AUTO','HOSTED','HYBRID','NATIVE'),default='AUTO');sel.add_argument('--capabilities',type=Path)
    for name in ('plan','run','verify'):
        q=s.add_parser(name);q.add_argument('--inputs',type=Path);q.add_argument('--plan',type=Path,required=True)
        if name=='plan':q.add_argument('--workload',choices=('link-frame','recorded-lifecycle'),required=True);q.add_argument('--ceiling',type=int);q.add_argument('--capabilities',type=Path)
        else:q.add_argument('--out',type=Path,required=True)
        if name=='run':q.add_argument('--authorize-fixture-execution',action='store_true')
        if name=='verify':q.add_argument('--occurrence-root')
    q=s.add_parser('compare');q.add_argument('--left',type=Path,required=True);q.add_argument('--right',type=Path,required=True)
    a=p.parse_args(argv)
    if a.command=='discover':result={'abi':u.spec('bootstrap-abi.json'),'default_selection':negotiate('AUTO',HOST_CAPS),'host':{'python':list(sys.version_info[:3]),'platform':sys.platform},'external_holds':HOLDS,**BOUND}
    elif a.command=='select':result=negotiate(a.profile,u.decode(a.capabilities.read_bytes()) if a.capabilities else HOST_CAPS)
    elif a.command=='compare':result=compare(a.left,a.right)
    elif a.command=='plan':
        caps=u.decode(a.capabilities.read_bytes()) if a.capabilities else HOST_CAPS;require((a.workload=='link-frame')==(a.ceiling is not None),'SUPPLY_CEILING_FOR_LINK_ONLY');ctx=Hosted(a.distribution,a.inputs,a.workload);plan=ctx.plan({'framed_input_bytes_max':a.ceiling} if a.ceiling is not None else {},caps);w.write(a.plan,plan);result={'status':'PLANNED','plan_root':plan['plan_root'],'nodes':len(plan['nodes']),**BOUND}
    else:
        if a.command=='run':require(a.authorize_fixture_execution,'EXPLICIT_FIXTURE_AUTHORIZATION_REQUIRED')
        raw=a.plan.read_bytes();stored=u.decode(raw);ctx=Hosted(a.distribution,a.inputs,stored['workload']);plan=ctx.plan(stored['parameters'],stored['selection']['capabilities']);require(raw==u.canonical(plan),'PLAN_RECONSTRUCTION');result=summarize(run_occurrence(ctx,plan,a.out) if a.command=='run' else verify_occurrence(ctx,plan,a.out,a.occurrence_root))
    print(json.dumps(result,sort_keys=True,indent=2));return int(result['status'] in ('HELD_WORKLOAD','HELD_ENVIRONMENT_CAPABILITY','HELD_NATIVE_FEDERATION')) if 'status' in result else 0

if __name__=='__main__':
    try:sys.exit(main())
    except (ValueError,TypeError,KeyError,OSError,IndexError,ImportError) as exc:print('HELD:',str(exc),file=sys.stderr);sys.exit(2)
