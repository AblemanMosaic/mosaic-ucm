"""Replay the exact predecessor, invoke pinned knowledge/identity receivers, and seal a CAS lineage."""
import json,os,sys,shutil,subprocess,tempfile,zipfile,tarfile,io
from pathlib import Path
from . import model as m
from mcct_boot4.campaign import check_manifest,seal,metadata
from mcct_general4 import knowledge as k
from mcct_general5 import knowledge as u
from mosaic_mcct.dependencies import bind

def run(args,cwd=None,paths=(),timeout=180):
    env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','PYTHONHASHSEED':'0','LC_ALL':'C'};env['PYTHONPATH']=os.pathsep.join(str(Path(p).resolve()) for p in paths)
    p=subprocess.run([str(x) for x in args],cwd=cwd,env=env,capture_output=True,timeout=timeout);m.need(p.returncode==0,'WORKER:'+p.stderr.decode(errors='replace')[-4000:]);return p.stdout

def external(d):
    d=Path(d).resolve();m.need(d!=m.ROOT and m.ROOT not in d.parents and not d.exists(),'NEW_OUTPUT_OUTSIDE_CORE');return d

def parent_check(parent,files,bundle,supp,private,work):
    m.need(m.sha(Path(bundle).read_bytes())==m.PARENT_BUNDLE,'R004_BUNDLE_PIN');src=work/'parent-source';src.mkdir();repo=work/'parent-repo';run(['git','clone','-q','--branch','maturity/turn6-r004',Path(bundle).resolve(),repo]);m.need(run(['git','-C',repo,'rev-parse','HEAD']).decode().strip()==m.PARENT_COMMIT,'PARENT_COMMIT');run(['git','-C',repo,'fsck','--full']);raw=run(['git','-C',repo,'archive','HEAD']);
    with tarfile.open(fileobj=io.BytesIO(raw)) as t:
        for a in t.getmembers():
            if a.isdir():continue
            m.need(a.isfile(),'GIT_EXPORT');p=src.joinpath(*m.path_ok(a.name).parts);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(t.extractfile(a).read())
    run([sys.executable,'-B',src/'VERIFY.py'],cwd=src);m.need(m.blob((src/'SHA256SUMS').read_bytes())==m.readj(files,'identity.json')['subject']['source_manifest'],'R004_SOURCE_BIND');d=work/'parent-evidence';m.materialize(files,d)
    result=json.loads(run([sys.executable,'-B',src/'tools/hlir-governed-substrate.py','verify','--evidence',d,'--supplementary',Path(supp).resolve(),'--private',Path(private).resolve()],cwd=src,timeout=240));m.need(result['status']=='PASS_WITH_RETAINED_FIXTURE_HOLD' and result['receipt_count']==126 and result['retained_in_doubt']==1 and result['archived_binaries_executed']==0,'PARENT_VERIFY');return result

def companion_check(atlas,aclab,work):
    arc=work/'companions';arc.mkdir();lock=json.loads((m.ROOT/'spec/research-companions-lock.json').read_bytes())
    for p,pin in zip((atlas,aclab),lock['companions']):
        m.need(m.sha(Path(p).read_bytes())==pin['sha256'],'COMPANION_PIN');shutil.copyfile(p,arc/Path(pin['path']).name)
    ext=work/'companions-extracted';out=json.loads(run([sys.executable,'-B',m.ROOT/'tools/research-companions.py','extract','--archives',arc,'--out',ext],cwd=work));out.pop('extracted_to');return ext,out

def ultra(archive,facts,work):
    m.need(m.sha(Path(archive).read_bytes())==u.ULTRA_PIN,'ULTRA_PIN');dest=work/'ultra';dest.mkdir()
    with zipfile.ZipFile(archive) as z:paths=k.extract_prefix(z,'ultra-core/',dest)
    manifest=dest/'SHA256SUMS';m.need(m.sha(manifest.read_bytes())==u.ULTRA_MANIFEST,'ULTRA_MANIFEST');expected={n:h for h,n in (line.split('  ',1) for line in manifest.read_text().splitlines())};m.need(set(expected)==paths-{'SHA256SUMS'} and all(m.sha((dest/n).read_bytes())==h for n,h in expected.items()),'ULTRA_INVENTORY');opts=['--manifest-sha256',u.ULTRA_MANIFEST]
    def call(op,args=None):
        p=work/'ultra-args.json';a=[]
        if args is not None:m.save(p,args);a=['--args',p]
        return json.loads(run([sys.executable,'-B',dest/'ultra_cli.py',op,*a,*opts],cwd=dest))
    v=call('verify');m.need(v['legend_root']==u.LEGEND and v['result']['verified_records']==803,'ULTRA_LEGEND');ctx=m.context(facts)
    inv=call('investigate',{'query':'receipt effect boundary refusal held negative evidence dependency reachability selective invalidation lineage','method':'BM25_BINARY','budget':6,'hints':list(m.MOTIFS),'context':ctx});motifs={x['record']['payload']['contract']['id']:x for x in inv['result']['rows'] if x['record']['payload'].get('contract',{}).get('id') in m.MOTIFS};m.need(set(motifs)==set(m.MOTIFS),'MOTIF_ROSTER')
    return {'verified':v,'context':ctx,'investigation':inv,'motifs':motifs,'screens':{k:v['screen'] for k,v in motifs.items()},'archive_sha256':u.ULTRA_PIN,'manifest_sha256':u.ULTRA_MANIFEST,'authority_effect':'NONE'}

def r049(supp,donor,work):
    m.need(m.sha(Path(supp).read_bytes())==k.j.PIN,'SUPPLEMENTARY_PIN');base='supplementary-r001/ucm-r049-kit/';dest=work/'r049';src=dest/'src';src.mkdir(parents=True)
    with zipfile.ZipFile(supp) as z:
        manifest=z.read(base+'KIT-MANIFEST.json');m.need(m.sha(manifest)==k.KIT_PIN,'KIT_PIN');paths=k.extract_prefix(z,base+'src/',src);expected={x['path'][4:]:(x['sha256'],x['bytes']) for x in json.loads(manifest)['members'] if x['path'].startswith('src/')};m.need(paths==set(expected) and all((m.sha((src/n).read_bytes()),(src/n).stat().st_size)==v for n,v in expected.items()),'R049_SOURCE')
    wheel='vendor/optional-packs/cmba/cmba_core-0.1.0a7-py3-none-any.whl';w=dest/wheel;w.parent.mkdir(parents=True);shutil.copyfile(donor/wheel,w);m.need(m.sha(w.read_bytes())=='fad457fd7a8fe4598da1280fbca90881cfc5e48a5dd410ab9c784ffcb19c70ca','CMBA_WHEEL_PIN');return src,{'source_files':len(paths),'kit_sha256':k.KIT_PIN,'wheel_sha256':m.sha(w.read_bytes()),'wheel_origin':'PINNED_R036_OPTIONAL_PACK_IN_PRIVATE_INPUT'}

def calculate(files,parent,bundle,supp,private,atlas,aclab,ultra_archive,work):
    v=parent_check(parent,files,bundle,supp,private,work);print('R004 exact predecessor replay:',v['receipt_count'],'receipts',file=sys.stderr,flush=True)
    ext,comp=companion_check(atlas,aclab,work);deps,donors=bind(private,work/'donor',('UCM','CGRE_CORE'));src,ucm=r049(supp,deps['UCM'],work);graph,facts=m.project(files);p=work/'worker-request.json'
    def worker(op,q,paths):
        m.save(p,q);return json.loads(run([sys.executable,'-B','-m','mcct_substrate6r5.worker',op,p],cwd=work,paths=[m.ROOT,*paths]))
    a=worker('aclab',{'graph':graph,'facts':facts},[ext/'mosaic-aclab/src',deps['CGRE_CORE']/'src']);print('ACLab:',a['rows_compared'],'rows',file=sys.stderr,flush=True);uobs=ultra(ultra_archive,facts,work);print('Ultra:',{x:y['truth'] for x,y in uobs['screens'].items()},file=sys.stderr,flush=True)
    payloads={'r004/'+n:b for n,b in files.items()};original=work/'r004-state';m.materialize(payloads,original)
    dispositions={'scope':'FIXTURE_ONLY','output_register':facts['output_register'],'case_dispositions':facts['case_dispositions'],'held_prepares':facts['orphan_prepares_after'],'authority_effect':'NONE','independent_acceptance':'HELD','obligations_discharged':0}
    locality={'jurisdiction':'mcct-r4-fixture','source':'RECORDED_R004_DISPOSABLE_DEPLOYMENT','production_authority':'NONE'};receipt=facts['parent_receipt_stream'];meaning={'source_commit':m.PARENT_COMMIT,'parent_roots':facts['parent_roots'],'claim':'EXACT_RECORDED_FIXTURE_CORRESPONDENCE'}
    t0,c0=worker('binding',{'payload_directory':str(original),'meaning':meaning,'admissibility':dispositions,'locality':locality,'receipts':receipt},[src]);print('THR and CMBA parent replay',file=sys.stderr,flush=True)
    fb=m.feedback(facts,a,uobs,c0,t0);records={'parent-verification.json':v,'donors.json':{'companion_verification':comp,'private_donors':donors,'r049':ucm},'graph.json':graph,'receipt-projection.json':facts,'aclab.json':a,'ultra.json':uobs,'thr-parent.json':t0,'cmba-parent.json':c0,'feedback.json':fb}
    records['source-binding.json']={'parent_commit':m.PARENT_COMMIT,'parent_evidence_archive':m.PARENT_EVIDENCE,'source_manifest':m.blob((m.ROOT/'SHA256SUMS').read_bytes()),'authority_effect':'NONE'}
    new={'r005/'+n:m.canonical(x)+b'\n' for n,x in records.items()};combined={**payloads,**new};child=work/'r005-state';m.materialize(combined,child);t1,c1=worker('binding',{'payload_directory':str(child),'meaning':{'parent_thr_body':t0['h_body'],'feedback_root':m.root('MCCT.T6R5.FEEDBACK.V1',fb),'aclab_problem_root':a['problem_root'],'source_manifest':records['source-binding.json']['source_manifest']},'admissibility':dispositions,'locality':{**locality,'source':'OFFLINE_RESEARCH_LINEAGE'},'receipts':receipt},[src]);print('THR and CMBA child replay',file=sys.stderr,flush=True)
    return payloads,combined,records,(t0,c0,t1,c1)

def build_records(store,calculated):
    parent,child,records,(t0,c0,t1,c1)=calculated;cas=m.CAS(store);i0=cas.snapshot(parent);i1=cas.snapshot(child);r0=m.revision('R004',None,i0,t0,c0);r1=m.revision('R005',r0['revision_root'],i1,t1,c1);m.need(cas.restore(i0)==parent and cas.restore(i1)==child,'RESTORE');distinct={v['sha256']:v['bytes'] for v in i1.values()};logical=sum(v['bytes'] for i in (i0,i1) for v in i.values());stored=sum(distinct.values());actual=m.exact_tree(store);m.need(set(actual)=={h[:2]+'/'+h for h in distinct} and all(m.sha(b)==n.split('/')[-1] for n,b in actual.items()),'CAS_INVENTORY')
    lineage={'schema':'mcct.t6r5.lineage.v1','revisions':[r0,r1],'head':r1['revision_root'],'parent_archive_sha256':m.PARENT_EVIDENCE,'authority_effect':'NONE','standing':'INFORMATION_ONLY'}
    summary={'status':'PASS_WITH_RETAINED_FIXTURE_HOLD','receipt_count':126,'physical_outputs':6,'consumable_fixture_outputs':5,'held_outputs':1,'negative_findings':len(records['feedback.json']['negative_findings']),'atlas_records_verified':803,'motif_screens':{x:y['truth'] for x,y in records['ultra.json']['screens'].items()},'aclab_rows_compared':records['aclab.json']['rows_compared'],'aclab_physical_rows':records['aclab.json']['physical_rows'],'aclab_queries':len(records['aclab.json']['query_results']),'thr_manifests_verified':2,'cmba_evaluations_replayed':2,'revisions':2,'parent_files_restored':len(i0),'successor_files_restored':len(i1),'unique_cas_blobs':len(distinct),'logical_two_snapshot_bytes':logical,'stored_unique_payload_bytes':stored,'avoided_payload_bytes':logical-stored,'independent_acceptance':'HELD','archived_binaries_executed':0,'live_effect_grants':0,'obligations_discharged':0,'authority_effect':'NONE'}
    return {'lineage.json':lineage,'thr-child.json':t1,'cmba-child.json':c1,'summary.json':summary}

def qualify(out,parent,bundle,supp,private,atlas,aclab,ultra_archive):
    out=external(out);files=m.parent_payload(parent);out.mkdir(parents=True);(out/'cas').mkdir()
    with tempfile.TemporaryDirectory(prefix='mcct-t6r5-') as d:
        values=calculate(files,parent,bundle,supp,private,atlas,aclab,ultra_archive,Path(d));records=build_records(out/'cas',values)
        for n,v in records.items():m.save(out/n,v)
    seal(out);return records['summary.json']

def verify(out,parent,bundle,supp,private,atlas,aclab,ultra_archive):
    out=Path(out).resolve();count=check_manifest(out);files=m.parent_payload(parent)
    with tempfile.TemporaryDirectory(prefix='mcct-t6r5-replay-') as d:
        work=Path(d);vals=calculate(files,parent,bundle,supp,private,atlas,aclab,ultra_archive,work);expected=build_records(work/'cas',vals);m.need(m.exact_tree(work/'cas')==m.exact_tree(out/'cas'),'CAS_REPLAY');m.need(all(m.load(out/n)==v for n,v in expected.items()),'LINEAGE_REPLAY');m.need(set(m.exact_tree(out))=={'cas/'+n for n in m.exact_tree(out/'cas')}|set(expected)|{'SHA256SUMS'},'EVIDENCE_INVENTORY');return {**expected['summary.json'],'evidence_files':count,'passive_replay':'PASS'}
