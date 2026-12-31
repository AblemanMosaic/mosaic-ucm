"""Reproduce F selected native checks with explicit, exact private inputs.
No downloading, installing globally, arbitrary effect dispatch or native admission grant.
The supplied MEC kit stays outside the deliverable; only two selected components are extracted.
"""
import argparse,hashlib,json,os,stat,subprocess,sys,tempfile,zipfile,platform
from copy import deepcopy
from pathlib import Path,PurePosixPath
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'))
from mosaic_cgre.model import canonical,digest,need,compile_model,strict_json
from mosaic_cgre.runtime import lower,search,execute
from mosaic_cgre.checkpoint import prepare,check
from mosaic_cgre.integration import prepare as receiver_prepare
from mosaic_cgre.infrastructure import seal_binding,verify_binding
PIN={'ucm':'65767d695889f55b45aca2feb88c885f52c13663d46387908c70f1358a5ad92d','semcrys':'5e809e7ccad168e70a6466ea08645a2fa65e4f93624f80431d6e0565d1581ccc','mec':'b9f992277ec3afcd8306fbe98f63bd2f6d77bec83571224b5432a4b98643b033','kit':'ba0404aee089cb15ad91610d6f0cb36870af9066737bb70645d148b1e6ab343a'}
def h(raw):return hashlib.sha256(raw).hexdigest()
def extract(path,expected,dest,prefixes=None):
    raw=path.read_bytes();need(h(raw)==expected,'ARCHIVE_PIN');dest.mkdir();seen=set()
    import io
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        for i in z.infolist():
            name=i.filename;p=PurePosixPath(name);need(not p.is_absolute() and '..' not in p.parts and '\\' not in name and ':' not in name and name not in seen,'ARCHIVE_MEMBER');seen.add(name)
            if prefixes and not any(name.startswith(a) for a in prefixes):continue
            kind=(i.external_attr>>16)&0o170000;need(kind in (0,stat.S_IFREG,stat.S_IFDIR),'ARCHIVE_MEMBER_KIND');target=dest.joinpath(*p.parts)
            if i.is_dir():target.mkdir(parents=True,exist_ok=True);continue
            need(i.file_size<=64*1024*1024,'ARCHIVE_MEMBER_SIZE');target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(z.read(i))
    return dest

def save(p,v):p.write_text(json.dumps(v,sort_keys=True,indent=2)+'\n',encoding='utf-8')
def load(p):return json.loads(p.read_bytes())
def run_worker(name,args,data,scratch):
    r=subprocess.run([sys.executable,'-I','-B',str(Path(__file__).with_name(name)),*map(str,args)],input=canonical(data),capture_output=True,cwd=scratch,timeout=240,check=False)
    if r.returncode:raise RuntimeError(name+': '+r.stderr.decode(errors='replace')[-2000:])
    return strict_json(r.stdout.decode())
def pinned(q,o):return {'request':q,'occurrence':o,'expected_root':q['expected_root'],'expected_request_root':digest(q),'expected_head':o['head'],'expected_occurrence_root':o['occurrence_root']}
def main():
    p=argparse.ArgumentParser();[p.add_argument('--'+k,type=Path,required=True) for k in PIN];p.add_argument('--output',type=Path,required=True);p.add_argument('--native-library',type=Path);p.add_argument('--native-sha256');a=p.parse_args();need((a.native_library is None)==(a.native_sha256 is None),'NATIVE_ARGUMENT_PAIR');out=a.output.resolve();need(not out.exists(),'OUTPUT_REQUIRES_NEW_DIRECTORY');out.mkdir(parents=True)
    with tempfile.TemporaryDirectory(prefix='cgre-f-') as d:
        d=Path(d);u=extract(a.ucm,PIN['ucm'],d/'u')/'mosaic-ucm-main';s=extract(a.semcrys,PIN['semcrys'],d/'s')/'semcrys-core-main';m=extract(a.mec,PIN['mec'],d/'m')/'MEC-CORE-ARCHIVE-R2';k=extract(a.kit,PIN['kit'],d/'k',['MEC-Batch-F-Runtimes/cgsos/','MEC-Batch-F-Runtimes/cmba/'])/'MEC-Batch-F-Runtimes'
        mani=load(m/'MANIFEST.json');need(len(mani['files'])==mani['file_count'],'MEC_COUNT');need(all(h((m/r['path']).read_bytes())==r['sha256'] and (m/r['path']).stat().st_size==r['bytes'] for r in mani['files']),'MEC_MEMBER');wheel=next((m/'wheel').glob('*.whl'));wm=extract(wheel,h(wheel.read_bytes()),d/'mw');cmba=next((k/'cmba').glob('*.whl'))
        model=load(ROOT/'examples/reflection.standalone.json');exe=lower({'projection':compile_model(model),'guards':{}});subject={'executable':exe,'expected_root':exe['executable_root']};prefix=search(dict(subject,goal_type='B'),True);q=dict(subject,plan=prefix['plan'],actions=prefix['actions']);cp=prepare(pinned(q,execute(q)));whole=search(dict(subject,goal_type='C'),True);need(whole['actions'][:len(q['actions'])]==q['actions'],'PREFIX_PLAN');inventory={p.relative_to(ROOT).as_posix():h(p.read_bytes()) for folder in ('src','native','integrations/continuity') for p in sorted((ROOT/folder).rglob('*')) if p.is_file() and '__pycache__' not in p.parts};software={'profile':'CGRE-F-LOCAL','source_pins':PIN,'source_inventory':inventory};save(out/'software.json',software);exchange=receiver_prepare(dict(subject,software_root=digest(software)))
        input={'exchange':exchange,'checkpoint':cp};save(out/'receiver-input.json',input)
        ures=run_worker('ucm_worker.py',[u,ROOT],input,d);save(out/'ucm.json',ures)
        # The native compression run restores exact checkpoint bytes. Use those bytes as input to persistence.
        sc=run_worker('semcrys_worker.py',[s,ROOT,d],{'models':[model,load(ROOT/'examples/counter.standalone.json')],'checkpoint':cp},d);save(out/'semcrys.json',sc)
        restored=next((d/'restored').rglob('checkpoint.json'));need(restored.read_bytes()==canonical(cp),'RESTORED_CHECKPOINT');cp_restored=strict_json(restored.read_text());check({'checkpoint':cp_restored,'expected_checkpoint_root':cp['checkpoint_root']})
        inp={'checkpoint':cp_restored,'expected_checkpoint_root':cp['checkpoint_root'],'actions':whole['actions'][len(q['actions']):],'goal_type':'C'};st=run_worker('storage_worker.py',[wm,k/'cgsos',ROOT,d/'store'],inp,d);save(out/'storage.json',st)
        ar=run_worker('archive_worker.py',[u,ROOT,d],{'prefix_checkpoint':st['prefix_checkpoint'],'successor_checkpoint':st['successor_checkpoint']},d);save(out/'transtemporal.json',ar)
        # Only explicitly operator-selected and pinned native libraries may be loaded.
        nr=None
        if a.native_library is not None:
            raw=a.native_library.read_bytes();need(h(raw)==a.native_sha256,'NATIVE_LIBRARY_PIN');lib=d/('native'+a.native_library.suffix);lib.write_bytes(raw);nr=run_worker('native_resume_worker.py',[ROOT,lib,a.native_sha256],inp,d);need(nr['result']==st['resume'],'CROSS_REALIZATION_CONTINUATION');save(out/'native-resume.json',nr)
        # Different process checks the restored full occurrence; no persistent cache or shared memory.
        v=st['resume']['verified'];r=subprocess.run([sys.executable,'-B','-m','mosaic_cgre','verify','--input','-'],input=canonical(v),capture_output=True,cwd=d,env=dict(os.environ,PYTHONPATH=str(ROOT/'src'),PYTHONDONTWRITEBYTECODE='1'),timeout=60);need(r.returncode==0,'RESTORED_PROCESS_REPLAY');rv=strict_json(r.stdout.decode());need(rv['result']==st['resume']['replay'],'REPLAY_RESULT_MISMATCH');save(out/'separate-process-replay.json',rv)
        # Native CMBA closes both occurrences. Roots are fixture pins, not independently trusted signatures.
        bindings=[]
        for name,ver in [('prefix',cp['verified']),('successor',v)]:
            source={'kind':'occurrence','subject':ver};sealed=seal_binding(source,cmba);checked=verify_binding({'source':source,'sealed':sealed,'expected_binding_root':sealed['native']['binding']['binding_root'],'expected_custody_root':sealed['custody_root']},cmba);bindings.append({'name':name,'source':source,'sealed':sealed,'verification':checked})
        save(out/'bindings.json',bindings)
        summary={'schema':'mosaic.cgre.f.summary.v1','source_pins':PIN,'host':{'python':platform.python_version(),'system':platform.system(),'machine':platform.machine()},'ucm_manifest_members':ures['source_manifest']['member_count'],'rsc_cases':len(ures['rsc']['cases']),'native_rsc_numeric_cases':len(ures['rsc']['numeric_realizations']),'rsc_admitted':sum(r['actual'] for r in ures['rsc']['cases']),'affected_projections':ures['dependency']['local_impact']['affected_projections'],'amcas':ures['amcas']['doctor']['readiness'],'ccp':ures['ccp']['decision']['decision'],'pippi':ures['pippi']['turn']['status'],'dkn':ures['dkn']['status'],'thr_g0':ures['thr']['verification']['g0'],'semantic_cases':len(sc['semantic_cases']),'semantic_entries':sum(x['registry']['entry_count'] for x in sc['semantic_cases']),'semcrys_restored_files':sc['transport']['restored_files'],'semcrys_archive_bytes':sc['transport']['archive_bytes'],'storage_source_members':len(st['source_admission']['files']),'storage_integrity_checks':len(st['native_integrity']),'transtemporal_revisions':len(ar['revisions']),'transtemporal_materializations':len(ar['materializations']),'native_suffix_calls':None if nr is None else nr['bridge_calls'],'native_suffix_standing':'NOT_RUN' if nr is None else nr['standing'],'retained_generations':st['retained_generations'],'prefix_events':st['resume']['prefix_events'],'suffix_events':st['resume']['suffix_events'],'match_work':v['occurrence']['match_work'],'separate_process_replay':rv['result']['standing'],'native_cmba_bindings':len(bindings),'native_provider_migration':'HELD','native_current_use':'NOT_ESTABLISHED','authority_effect':'NONE'};save(out/'summary.json',summary);print(json.dumps(summary,sort_keys=True))
if __name__=='__main__':main()
