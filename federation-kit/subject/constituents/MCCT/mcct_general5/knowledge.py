"""Read-only pinned donor workers. No private receipt files copied to evidence."""
import hashlib,json,os,subprocess,sys,tempfile,zipfile
from pathlib import Path,PurePosixPath
from mcct_general4 import journal as j
from mcct_general2 import frontend as f
ROOT=j.ROOT
ULTRA_PIN='8fd62e246c6ed5b9b8e2cfac8ac21a48a602462d56f2eb7ab3e3f581c6f6c353'
ULTRA_MANIFEST='16034866ccc7f42ea4404536f9cd08ddf1b42cbcb894bf3d0771f89e565510a3'
LEGEND='918ebfc09aecb99944fb46635fb872edcfc51e768ea7d95ce24f18c5dbd5778d'
REGISTRY='e1773de710b68924fd472b384d64be4644639234b90aab05be75f1fbb221ab49'
KIT_PIN='c3619cbae31c1379bb58156e384451c1eb7717c45c4533f6766e66bfbf0e6bb9'
BOUND={'standing':'INFORMATION_ONLY','authority_effect':'NONE','g0':'CLOSED'}

def sha(b):return hashlib.sha256(b).hexdigest()
def save(p,v):Path(p).write_bytes(f.canonical(v)+b'\n')
def need(x,m):j.need(x,m)
def extract_prefix(archive,base,dest):
    paths=set()
    for i in archive.infolist():
        if not i.filename.startswith(base) or i.is_dir():continue
        name=i.filename[len(base):];p=PurePosixPath(name);need(name and not p.is_absolute() and '..' not in p.parts and '\\' not in name and name not in paths and (i.external_attr>>16)&0o170000!=0o120000,'ARCHIVE_PATH');paths.add(name)
        target=dest.joinpath(*p.parts);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(archive.read(i))
    return paths

def worker(args,cwd=None):
    env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','PYTHONHASHSEED':'0','LC_ALL':'C'};env.pop('PYTHONPATH',None)
    p=subprocess.run([sys.executable,'-B',*map(str,args)],cwd=cwd,capture_output=True,timeout=120,env=env)
    if p.returncode:raise ValueError('DONOR_WORKER_FAILED:'+str(p.returncode))
    return json.loads(p.stdout)

def ultra_observation(archive,subject_root,correspondence_root,trace_root):
    if not archive:return {'status':'HELD_ULTRA_CORE_NOT_SUPPLIED',**BOUND}
    need(sha(Path(archive).read_bytes())==ULTRA_PIN,'ULTRA_PIN')
    with tempfile.TemporaryDirectory(prefix='mcct-r5-ultra-') as tmp:
        root=Path(tmp)/'ultra-core';root.mkdir()
        with zipfile.ZipFile(archive) as z:paths=extract_prefix(z,'ultra-core/',root)
        manifest=root/'SHA256SUMS';need(sha(manifest.read_bytes())==ULTRA_MANIFEST,'ULTRA_MANIFEST')
        expected={n:h for h,n in (line.split('  ',1) for line in manifest.read_text().splitlines())};need(set(expected)==paths-{'SHA256SUMS'} and len(expected)==len(paths)-1 and all(sha((root/n).read_bytes())==h for n,h in expected.items()),'ULTRA_INVENTORY')
        base=[root/'ultra_cli.py'];opts=['--manifest-sha256',ULTRA_MANIFEST]
        verify=worker(base+['verify']+opts,cwd=root);need(verify['legend_root']==LEGEND and verify['result']['verified_records']==803 and verify['result']['registry_root']==REGISTRY,'ULTRA_LEGEND')
        # Scoped preimage observation fact only after complete comparison.
        ctx={'id':'MCCT.T3R5.OBSERVED_JOURNAL','subject_root':subject_root,'facts':[]}
        for field,basis,refs in [('dependency.complete','DECLARED',['R005:PURE_JOURNAL_COMPUTATION_ONLY']),('numeric.error_contract_defined','DECLARED',['R005:ASCII_I64_SHA256_BOUNDED_DOMAIN']),('governance.cm1_before_cm2','DECLARED',['R005:RSC_PREF_ONLY_AFTER_CORRESPONDENCE']),('identity.situation_bound','OBSERVED',[subject_root]),('verification.candidate_evidence_roster_complete','OBSERVED',[correspondence_root])]:
            ctx['facts'].append({'id':'R5:'+field,'scope':'whole','field':field,'basis':basis,'value':True,'unit':None,'evidence_refs':refs})
        if trace_root is not None:ctx['facts'].append({'id':'R5:observation.intermediate_separately_witnessed','scope':'whole','field':'observation.intermediate_separately_witnessed','basis':'OBSERVED','value':True,'unit':None,'evidence_refs':[trace_root,correspondence_root]})
        args={'query':'pipeline fusion journal canonical serialization hashing linkage process orchestration memory resources','method':'BM25_BINARY','budget':5,'hints':['O024'],'context':ctx}
        path=Path(tmp)/'args.json';save(path,args);obs=worker(base+['investigate','--args',path]+opts,cwd=root);need(obs['legend_root']==LEGEND and obs['result']['CM1_admission']=='NOT_ESTABLISHED','ULTRA_BOUNDARY')
        motif=next(r for r in obs['result']['rows'] if r['record']['key']=='O024') if any(r['record'].get('key')=='O024' for r in obs['result']['rows']) else next(r for r in obs['result']['rows'] if r['record']['payload'].get('contract',{}).get('id')=='O024')
        return {'status':'READ_ONLY_INVESTIGATION','archive_sha256':ULTRA_PIN,'manifest_sha256':ULTRA_MANIFEST,'verified':verify,'args':args,'investigation':obs,'motif_root':motif['record']['root'],'motif_screen':motif['screen'],**BOUND}

def rsc_donor(supp,request):
    """Exact recorded r049 source kit, isolated process; no receipt replay/effect."""
    need(sha(Path(supp).read_bytes())==j.PIN,'SUPPLEMENTARY_PIN')
    base='supplementary-r001/ucm-r049-kit/'
    with tempfile.TemporaryDirectory(prefix='mcct-r5-rsc-') as tmp:
        d=Path(tmp);src=d/'src';src.mkdir()
        with zipfile.ZipFile(supp) as z:
            m=z.read(base+'KIT-MANIFEST.json');need(sha(m)==KIT_PIN,'R049_KIT_PIN');manifest=json.loads(m);paths=extract_prefix(z,base+'src/',src)
            expected={x['path'][4:]:(x['sha256'],x['bytes']) for x in manifest['members'] if x['path'].startswith('src/')}
            need(paths==set(expected) and all((sha((src/n).read_bytes()),(src/n).stat().st_size)==v for n,v in expected.items()),'R049_SOURCE_INVENTORY')
        req=d/'request.json';save(req,request)
        return worker([ROOT/'tools/maturity3r5-rsc-worker.py',src,req],cwd=d)
