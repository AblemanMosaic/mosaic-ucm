"""Fresh shadow rehearsal and passive reconstruction of its evidence. No deployment access."""
import json,os,platform,subprocess,sys,tempfile,zipfile,shutil,tarfile,io
from pathlib import Path
from . import model as m
from mcct_boot4 import campaign as base
from mcct_boot4r4 import campaign as boot,model as bm
from mcct_portable8.campaign import frame_native
from mcct_general3 import direct,campaign as r3
from mcct_general4 import knowledge as k
from mcct_general5 import journal as j,knowledge as ku
from mcct_general2 import frontend as f
from mcct_substrate6r5 import model as lm,campaign as lc
from mosaic_mcct.dependencies import bind
ROOT=m.ROOT;need=m.need;save=base.save;load=base.load
TRUST_PIN='6895b821b2c64a872c8e9c1c87a24e75c38f3327643912e5f855bbdb15c97941'
ARG_NAMES=('learning-evidence','learning-bundle','parent-evidence','parent-bundle','supplementary','private','atlas','aclab','ultra','trust-evidence','portable-evidence')

def archive_check(path,pin):
    need(m.sha(path.read_bytes())==pin,'ARCHIVE_PIN');files=lm.unpack(path);expected={}
    for line in files['SHA256SUMS'].decode('ascii').splitlines():
        h,n=line.split('  ',1);lm.path_ok(n);need(n not in expected,'DUPLICATE');expected[n]=h
    need(expected=={n:m.sha(b) for n,b in files.items() if n!='SHA256SUMS'},'ARCHIVE_INVENTORY')
    return files

def previous(a,work):
    files=archive_check(a['learning-evidence'],m.PARENT_EVIDENCE);need(m.sha(a['learning-bundle'].read_bytes())==m.PARENT_BUNDLE,'LEARNING_BUNDLE_PIN');repo=work/'learning-repo';src=work/'learning-source';src.mkdir();lc.run(['git','clone','-q','--branch','maturity/turn6-r005',a['learning-bundle'],repo]);need(lc.run(['git','-C',repo,'rev-parse','HEAD']).decode().strip()==m.PARENT_COMMIT,'LEARNING_COMMIT');lc.run(['git','-C',repo,'fsck','--full'])
    with tarfile.open(fileobj=io.BytesIO(lc.run(['git','-C',repo,'archive','HEAD']))) as t:
        for x in t.getmembers():
            if x.isdir():continue
            need(x.isfile(),'SOURCE_EXPORT');p=src.joinpath(*lm.path_ok(x.name).parts);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(t.extractfile(x).read())
    lc.run([sys.executable,'-B',src/'VERIFY.py'],cwd=src);ev=work/'learning-evidence';lm.materialize(files,ev)
    args=[sys.executable,'-B',src/'tools/hlir-learning-lineage.py','verify','--evidence',ev]
    for n in ('parent-evidence','parent-bundle','supplementary','private','atlas','aclab','ultra'):args.extend(['--'+n,a[n]])
    v=json.loads(lc.run(args,cwd=src,timeout=300));need(v['passive_replay']=='PASS' and v['receipt_count']==126 and v['held_outputs']==1 and v['parent_files_restored']==83 and v['successor_files_restored']==93,'LEARNING_REPLAY');lineage=lm.open_lineage(ev);state=lm.CAS(ev/'cas').restore(lineage['revisions'][-1]['state_index']);held=[x for x in json.loads(state['r004/output-register.json']) if not x['fixture_consumable']];need(len(held)==1 and held[0]['disposition']=='IN_DOUBT_HELD' and held[0]['terminal_receipt'] is None,'RETAINED_HOLD')
    trust=archive_check(a['trust-evidence'],TRUST_PIN);portable=archive_check(a['portable-evidence'],m.PORTABLE_EVIDENCE);t=json.loads(trust['summary.json']);p=json.loads(portable['summary.json']);need(t['independent_local_acceptance']=='HELD' and t['native_generation_comparisons']==15 and p['target_selfhosting']=='MODELED_ONLY' and p['modeled_image_matches']==20 and p['native_target_executions']==p['qemu_executions']==0,'PREDECESSOR_CEILING')
    return {'learning_replay':v,'learning_archive':m.blob(a['learning-evidence'].read_bytes()),'learning_commit':m.PARENT_COMMIT,'learning_source_manifest':m.blob((src/'SHA256SUMS').read_bytes()),'lineage_head':lineage['head'],'held_output':held[0],'trust_archive':{'members':len(trust),'summary':t,'sha256':TRUST_PIN,'fresh_replay':False},'portable_archive':{'members':len(portable),'summary':p,'sha256':m.PORTABLE_EVIDENCE,'fresh_replay':False}}

def donors(a,work):
    deps,records=bind(a['private'],work/'donor',('UCM','UGK'));src,identity=lc.r049(a['supplementary'],deps['UCM'],work);recorded=work/'recorded';recorded.mkdir()
    with zipfile.ZipFile(a['supplementary']) as z:k.extract_prefix(z,'supplementary-r001/receipts/state/ucm/',recorded)
    before={n:m.blob(b) for n,b in lm.exact_tree(recorded).items()};need((recorded/'journal/EVENTS.jsonl').read_bytes()==m.old.recorded(a['supplementary']),'JOURNAL_BIND')
    results={}
    for n,p in [('r036',deps['UCM']/'src'),('r049',src)]:results[n]=json.loads(lc.run([sys.executable,'-B',ROOT/'tools/maturity2-upstream.py',p,recorded],cwd=work,timeout=180))
    need(results['r036']==results['r049'] and results['r049']['events']==138 and results['r049']['operation_count']==23,'DONOR_JOURNAL');need(before=={n:m.blob(b) for n,b in lm.exact_tree(recorded).items()},'DONOR_MUTATION')
    return deps,src,recorded,{'private_donors':records,'r049':identity,'recorded_inventory_root':m.root('MCCT.T6R6.RECORDED.INVENTORY.V1',before),'recorded_files':len(before),'historical_validation':results,'original_unchanged':True,'donor_validator_source':{n:m.blob((src/n).read_bytes()) for n in ('ucm/journal.py','ucm/operation_gateway.py','uclop/canonical.py')}}

def programs():
    ss,cfg=r3.programs()['receipt'];im=m.old.split_image();return {m.BASELINE:(ss,cfg,im),m.CANDIDATE:(j.sources(),j.config('observe'),j.make('observe')[0])}

def construction(d=None,work=None):
    # In verification, regenerate hosted reference bytes only. In qualification,
    # use the native reconstructed compiler's actual output at each stage.
    actual=d is not None;g=None;cache={};fix={}
    if actual:
        boot.build_seed(work/'seed',False);g=work/'generation';p=subprocess.run(['sh',str(ROOT/'tools/hlir-native-rebuild.sh'),'--authorize-fixture-execution',str(work/'seed'),str(g)],capture_output=True,timeout=120);need(p.returncode==0,'NATIVE_REBUILD')
    for stage in bm.STAGES:
        elf=boot.ref.build(bm.image(stage))[0];need(not actual or (g/(stage+'.elf')).read_bytes()==elf,'FIXED_POINT');fix[stage]=m.blob(elf)
    images={};rows={}
    for n,(ss,cfg,im) in programs().items():
        oo,fr,ln,req,elf,_=boot.expected_compile(ss,cfg,im);a=direct.build(im)[0];obs={'objects':[m.blob(x) for x in oo],'frame':m.blob(fr),'linked':m.blob(ln)}
        if actual:
            linked,observed=frame_native(g,ss,cfg,cache);need(linked==ln and observed==obs,'NATIVE_LINK');need(bm.request(linked,cfg)==req,'REQUEST');v=direct.run(g/'backend.elf',req,'rec_ru');need(v['status']=='COMPUTED' and bytes.fromhex(v['output_hex'])==elf,'BACKEND');ld=d/'build'/n;boot.binary(ld/'direct.elf',a);boot.binary(ld/'reconstructed.elf',bytes.fromhex(v['output_hex']))
        images[n]={'direct':m.blob(a),'reconstructed':m.blob(elf)};rows[n]={'source':[m.blob(s) for s in ss],'source_to_link':obs,'request':m.blob(req),'image_root':im['image_root'],'images':images[n]}
    return {'fixed_points':fix,'providers':rows},images

def worker(deps,state,op,d,supp=None):
    env={**os.environ,'UGK_GENESIS_DIR':str(state),'UGK_STATE_DIR':str(state),'ACIS_STATE_DIR':str(state),'PYTHONPATH':os.pathsep.join((str(deps['UGK']),str(ROOT))),'PYTHONDONTWRITEBYTECODE':'1','PYTHONHASHSEED':'0','LC_ALL':'C'}
    args=[sys.executable,'-B','-m','mcct_substrate6r6.fixture',op,str(d)]+([str(supp)] if supp else []);p=subprocess.run(args,cwd=state.parent,env=env,capture_output=True,text=True,timeout=180);need(p.returncode==0,'FIXTURE_WORKER:'+p.stderr[-3500:]);return p.stdout

def binding(a,pre,donor,con,images):
    return {'schema':'mcct.t6r6.shadow-binding.v1','source_manifest':m.blob((ROOT/'SHA256SUMS').read_bytes()),'parent_lineage_head':pre['lineage_head'],'original_donor':donor,'workload':m.expected(a['supplementary']),'images':images,'compiler_fixed_points':con['fixed_points'],'historical_hold':pre['held_output'],'live_activation':'PROHIBITED',**m.BOUND}

def integration_records(d,b,pre,verified,a,src,work):
    subject=m.root('MCCT.T6R6.BINDINGS.V1',b);stages=load(d/'stages.json');cor={'stage_statuses':[{k:r[k] for k in ('stage','status','result','selector_readback')} for r in stages],'receipt_verification':verified,'historical_hold':pre['held_output']};cr=m.root('MCCT.T6R6.CORRESPONDENCE.V1',cor);trace=m.root('MCCT.T6R6.JOURNAL.TRACE.V1',b['workload'][0]['trace']);ultra=ku.ultra_observation(a['ultra'],subject,cr,trace);need(ultra['motif_screen']['truth']=='TRUE','ULTRA_JOURNAL_SCREEN')
    # R005's governed-fusion UNKNOWN remains distinct from this pure computational observation screen.
    feedback={'schema':'mcct.t6r6.feedback.v1','subject_root':subject,'correspondence_root':cr,'journal_motif':'O024','journal_screen':ultra['motif_screen']['truth'],'governed_effect_fusion_screen':pre['learning_replay']['motif_screens']['O024'],'historical_hold':pre['held_output'],'admission':'NOT_ESTABLISHED','authority_effect':'NONE','trace_root':trace,'negative_findings_retained':pre['learning_replay']['negative_findings']}
    local={'schema':'mcct.t6r6.adoption-plan.v1','mode':'OFFLINE_SHADOW_FIXTURE_ONLY','baseline':m.selector(m.BASELINE,b),'candidate':m.selector(m.CANDIDATE,b),'final_selector':m.selector(m.BASELINE,b),'subject_root':subject,'correspondence_root':cr,'parent_lineage_head':pre['lineage_head'],'required_holds':list(m.HOLDS),'live_switch_allowed':False,'public_release_allowed':False,'independent_review':'NOT_RUN','current_live_checkout':'NOT_INSPECTED','rollback':'DISPOSABLE_SELECTOR_REHEARSAL_ONLY','original_ucm_validation_required':True,**m.BOUND}
    records={'correspondence.json':cor,'ultra-journal.json':ultra,'feedback.json':feedback,'adoption-plan.json':local};payload={n:(d/n).read_bytes() for n in ('bindings.json','predecessor.json','construction.json','stages.json','receipts.json','ugk.sqlite','selector.json','fixture-verification.json')};payload.update({n:m.canonical(x)+b'\n' for n,x in records.items()});p=work/'binding-payload';lm.materialize(payload,p);req=work/'bind-request.json';save(req,{'directory':str(p),'meaning':{'subject_root':subject,'correspondence_root':cr,'parent_lineage_head':pre['lineage_head']},'admissibility':{'standing':'INFORMATION_ONLY','historical_hold':pre['held_output'],'required_holds':list(m.HOLDS),'live_switch_allowed':False,'public_release_allowed':False},'receipts':{'historical_lineage_head':pre['lineage_head'],'fixture_receipt_stream':m.blob((d/'receipts.json').read_bytes()),'final_stage_receipt':stages[-1]['receipts'][-1]},'locality':{'jurisdiction':m.JURISDICTION,'production_authority':'NONE'}});thr,cmba=json.loads(lc.run([sys.executable,'-B','-m','mcct_substrate6r6.binding',req],cwd=work,paths=[ROOT,src],timeout=180));records.update({'thr.json':thr,'cmba.json':cmba})
    lineage={'schema':'mcct.t6r6.lineage-link.v1','parent_lineage_root':pre['lineage_head'],'payload_index':{n:m.blob(v) for n,v in sorted(payload.items())},'thr_body':thr['h_body'],'cmba_binding':cmba['binding']['binding_root'],'cmba_receipt':cmba['receipt']['receipt_hash'],'authority_effect':'NONE'};records['lineage-link.json']={**lineage,'revision_root':m.root('MCCT.T6R6.LINEAGE_LINK.V1',lineage)}
    return records

def summary(pre,b,verification,records):
    return {'status':'PASS_BOUNDED_ADOPTION_REHEARSAL_WITH_EXTERNAL_HOLDS','source_manifest':b['source_manifest'],'recorded_journal_bytes':b['workload'][0]['input']['bytes'],'recorded_events':len(b['workload'][0]['trace']['rows']),'historical_operations':b['original_donor']['historical_validation']['r049']['operation_count'],'shadow_cases':len(b['workload']),'shadow_native_lanes':sum(len(x) for x in b['images'].values()),'shadow_provider_case_observations':len(b['workload'])*sum(len(x) for x in b['images'].values()),'readback_observations':sum(len(x) for x in b['images'].values()),'parent_receipts_verified':pre['learning_replay']['receipt_count'],'historical_held_outputs':1,'new_fixture':verification,'native_compiler_fixed_points':len(b['compiler_fixed_points']),'actual_target_executions':0,'cmba_replays':1,'thr_manifests_verified':1,'lineage_root':records['lineage-link.json']['revision_root'],'independent_acceptance':'HELD','live_activation':'NOT_AUTHORIZED','public_release':'NOT_AUTHORIZED','archived_executables_run':0,'live_effect_grants':0,'obligations_discharged':0,'holds':list(m.HOLDS),'authority_effect':'NONE'}

def qualify(d,a,authorized):
    need(authorized and sys.platform=='linux' and platform.machine()=='x86_64','AUTHORIZED_LINUX_FIXTURE_REQUIRED');d=lc.external(d);d.mkdir(parents=True);sys.setrecursionlimit(10000)
    with tempfile.TemporaryDirectory(prefix='mcct-t6r6-') as tmp:
        w=Path(tmp);pre=previous(a,w);save(d/'predecessor.json',pre);print('R005 and R004 replay PASS',flush=True);deps,src,rec,donor=donors(a,w);print('Historical donor validation PASS',flush=True);con,images=construction(d,w);save(d/'construction.json',con);b=binding(a,pre,donor,con,images);save(d/'bindings.json',b);state=w/'genesis';worker(deps,state,'setup',state);print(worker(deps,state,'run',d,a['supplementary']),flush=True);v=json.loads(worker(deps,state,'verify',d));save(d/'fixture-verification.json',v);need(donor['recorded_inventory_root']==m.root('MCCT.T6R6.RECORDED.INVENTORY.V1',{n:m.blob(x) for n,x in lm.exact_tree(rec).items()}),'RECORDED_MUTATION');records=integration_records(d,b,pre,v,a,src,w)
        for n,x in records.items():save(d/n,x)
    s=summary(pre,b,v,records);save(d/'summary.json',s);base.seal(d);return s

def verify(d,a):
    d=Path(d).resolve();count=base.check_manifest(d);sys.setrecursionlimit(10000)
    with tempfile.TemporaryDirectory(prefix='mcct-t6r6-verify-') as tmp:
        w=Path(tmp);pre=previous(a,w);need(pre==load(d/'predecessor.json'),'PARENT_REPLAY');deps,src,_,donor=donors(a,w);con,images=construction();need(con==load(d/'construction.json'),'CONSTRUCTION');b=binding(a,pre,donor,con,images);need(b==load(d/'bindings.json'),'BINDING_REPLAY')
        for n,lanes in images.items():
            for lane,h in lanes.items():need(m.blob((d/'build'/n/(lane+'.elf')).read_bytes())==h,'IMAGE_REGEN')
        v=json.loads(worker(deps,w/'unused-genesis','verify',d));need(v==load(d/'fixture-verification.json'),'FIXTURE_REPLAY');records=integration_records(d,b,pre,v,a,src,w);need(all(load(d/n)==x for n,x in records.items()),'INTEGRATION_REPLAY');s=summary(pre,b,v,records);need(s==load(d/'summary.json'),'SUMMARY');expected={'SHA256SUMS','predecessor.json','construction.json','bindings.json','selector.json','ugk.sqlite','receipts.json','stages.json','fixture-verification.json','summary.json'}|set(records)|{f'build/{n}/{lane}.elf' for n,lanes in images.items() for lane in lanes};need(set(lm.exact_tree(d))==expected,'EVIDENCE_INVENTORY')
    return {**s,'evidence_files':count,'passive_replay':'PASS'}
