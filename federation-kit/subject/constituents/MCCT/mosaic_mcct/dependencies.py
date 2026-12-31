"""One exact-source binding path, separate from the ordinary compiler."""
import sys,zipfile,tarfile,stat,io,json
from pathlib import Path,PurePosixPath
from mcct_common import ROOT,read,digest,sha,need

def _name(s):
    n=PurePosixPath(s.rstrip('/'));need(n.parts and not n.is_absolute() and '..' not in n.parts and '\\' not in s and ':' not in s,'ARCHIVE_PATH');return n

def _zip(data,dst,root):
    seen=set();dst.mkdir()
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for m in z.infolist():
            n=_name(m.filename);need(n.parts[0]==root and str(n) not in seen and not stat.S_ISLNK(m.external_attr>>16),'ZIP_MEMBER');seen.add(str(n));q=dst.joinpath(*n.parts)
            if m.is_dir():q.mkdir(parents=True,exist_ok=True)
            else:q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(z.read(m))
    return dst/root

def bind(private,work,ids=('UCM','CGRE_CORE','JNANA_STAGE_D')):
    work=Path(work);need(not work.exists(),'NEW_DEPENDENCY_WORK');work.mkdir(parents=True);private=Path(private)
    lock=read(ROOT/'spec/history-lock.json');p=next(x for x in lock if x['file']=='MCCT-BATCH-A-R001-PRIVATE-INPUTS.zip');need(sha(private)==p['sha256'],'PRIVATE_ARCHIVE_PIN')
    deps={x['id']:x for x in read(ROOT/'spec/dependency-lock.json')['dependencies']};bound={};records=[]
    with zipfile.ZipFile(private) as z:
        for k in ids:
            pin=deps[k];raw=z.read('MCCT-A-R001-inputs/'+pin['filename']);need(digest(raw)==pin['observed_sha256'],'DEPENDENCY_PIN_'+k)
            if k in ('UCM','CGRE_CORE'):
                r=_zip(raw,work/k,'mosaic-ucm-main' if k=='UCM' else 'mosaic-cgre');manifest=read(r/'MANIFEST.json') if k=='UCM' else None
                if manifest:
                    expected={x['path']:x['sha256'] for x in manifest['members']};need(len(expected)==len(manifest['members']) and all((r/x['path']).stat().st_size==x['bytes'] for x in manifest['members']),'UCM_MANIFEST_SIZE');excluded='MANIFEST.json'
                else:
                    entries=[l.split('  ',1) for l in (r/'SHA256SUMS').read_text().splitlines()];expected={n:h for h,n in entries};need(len(expected)==len(entries),'CGRE_MANIFEST_DUPLICATE');excluded='SHA256SUMS'
                actual={f.relative_to(r).as_posix():sha(f) for f in r.rglob('*') if f.is_file() and f.relative_to(r).as_posix()!=excluded};need(actual==expected,'DEPENDENCY_INVENTORY_'+k);count=len(expected)
            elif k=='JNANA_STAGE_D':
                r=work/k;r.mkdir();files={}
                with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as t:
                    for m in t.getmembers():
                        if m.isdir():continue
                        n=_name(m.name);need(m.isfile() and m.name not in files,'TAR_MEMBER');files[m.name]=m
                    prefix=next(n.split('/')[0] for n in files if n.endswith('/MANIFEST.json') and n.count('/')==1);manifest=json.load(t.extractfile(files[prefix+'/MANIFEST.json']));expected=manifest['files'];need(len(expected)==manifest['file_count'],'JNANA_MANIFEST')
                    for n,h in expected.items():need(prefix+'/'+n in files and digest(t.extractfile(files[prefix+'/'+n]).read())==h,'JNANA_MEMBER')
                    mods={n:h for n,h in expected.items() if n.startswith('src/mcrm/') and n.endswith('.py')};need(len(mods)==7,'MCRM_MODULES')
                    for n in ('src/jnana_mcir_admission_readiness.py','src/jnana_local_mcir_admission_court.py'):
                        need(n in expected,'JNANA_ADMISSION_MODULE');mods[n]=expected[n]
                    for n in mods:q=r.joinpath(*_name(n).parts);q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(t.extractfile(files[prefix+'/'+n]).read())
                    count=len(expected)
            elif k=='UGK':
                r=work/k;r.mkdir();seen=set();count=0
                with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as t:
                    for m in t.getmembers():
                        if m.name.rstrip('/') in ('.',''):continue
                        n=_name(m.name);need(str(n) not in seen and (m.isdir() or m.isfile()),'UGK_MEMBER');seen.add(str(n));q=r.joinpath(*n.parts)
                        if m.isdir():q.mkdir(parents=True,exist_ok=True)
                        else:q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(t.extractfile(m).read());count+=1
                need((r/'RELEASE.txt').is_file() and sha(r/'ugk/invariants.py')=='9e3cc389d9ad28c8f17d1ebd305bebb62ea86e5fc067ed44be5482d3d9abeedf','UGK_INVARIANTS_PIN')
            else:raise ValueError('UNKNOWN_DEPENDENCY')
            bound[k]=r;records.append({'id':k,'archive_sha256':digest(raw),'members_verified':count,'standing':'SOURCE_BYTE_BOUND_NOT_AUTHORITY'})
            sys.path.insert(0,str(r if k=='UGK' else r/'src'))
    return bound,records
