"""Operator-only native qualification from the exact MEC private kit. Never bundles the kit.
Derives a separate application ops.py, leaves all native kernel bytes unchanged.
"""
import argparse,hashlib,json,os,subprocess,sys,tempfile,zipfile
from pathlib import Path,PurePosixPath
KIT='ba0404aee089cb15ad91610d6f0cb36870af9066737bb70645d148b1e6ab343a'
PIN='bd925c811553d56f79d3a62804f31ee82323b6442575426ba4a7f43371af3685'
PATCH=b'\n# CGRE E disposable qualification only; no external effects or revision.\nAPPLICATION_OPS["cgre_fixture_occurrence_record"] = {"description":"CGRE local pure occurrence binding qualification only", "authority":"cgre-fixture-local-operator", "tier":2}\n'
def h(b):return hashlib.sha256(b).hexdigest()
def need(p,msg):
    if not p:raise ValueError(msg)
def qualify(kit,binding_root):
    import re
    need(re.fullmatch('[0-9a-f]{64}',binding_root),'binding root');need(kit.stat().st_size<=32*1024*1024,'kit size');raw=kit.read_bytes();need(h(raw)==KIT,'kit pin')
    import io
    with zipfile.ZipFile(io.BytesIO(raw)) as z,tempfile.TemporaryDirectory(prefix='cgre-ugk-') as td:
        base=Path(td)/'derived';base.mkdir();private=Path(td)/'private';private.mkdir(mode=0o700);prefix='MEC-Batch-F-Runtimes/ugk/'
        names=z.namelist();need(len(names)==len(set(names)),'duplicate archive names');manifest=z.read(prefix+'MEC-UGK-F.json');need(h(manifest)==PIN,'manifest pin');rows=json.loads(manifest)['files'];selected={r['path'] for r in rows};need(len(selected)==len(rows),'duplicate selected files')
        actual={n[len(prefix):] for n in names if n.startswith(prefix) and not n.endswith('/')};need(actual==selected|{'MEC-UGK-F.json'},'selected closure')
        copied=0
        for r in rows:
            n=r['path'];q=PurePosixPath(n);need(not q.is_absolute() and '..' not in q.parts and q.as_posix()==n and '\\' not in n,'member path');b=z.read(prefix+n);need(len(b)==r['bytes'] and h(b)==r['sha256'],'member pin')
            if n.startswith('ugk/'):
                p=base/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b);copied+=1
        ops=base/'ugk/ops.py';original=ops.read_bytes();ops.write_bytes(original+PATCH);kernel_root=h((base/'ugk/kernel.py').read_bytes());env={'PATH':os.defpath,'HOME':str(private),'UGK_GENESIS_DIR':str(private/'genesis'),'PYTHONIOENCODING':'utf-8'}
        # Host Python crypto dependencies, not the kit's platform-specific vendor extension.
        worker=Path(__file__).with_name('qualify_worker.py');r=subprocess.run([sys.executable,'-I','-B',str(worker),str(base),str(private)],input=json.dumps({'binding_root':binding_root}).encode(),stdout=subprocess.PIPE,stderr=subprocess.PIPE,cwd=private,env=env,timeout=90)
        if r.returncode:raise RuntimeError('native fixture did not pass: '+r.stderr.decode(errors='replace')[-3000:])
        need(not r.stderr,'unexpected native stderr');result=json.loads(r.stdout);result.update({'kit_sha256':KIT,'manifest_sha256':PIN,'verified_kit_files':len(rows),'copied_source_files':copied,'original_ops_sha256':h(original),'derived_ops_sha256':h(original+PATCH),'kernel_sha256':kernel_root,'python':sys.version.split()[0],'private_state_retained':False,'dependency_scope':'HOST_PYTHON_NOT_EXACT_VENDOR_ENVIRONMENT'})
        return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--kit',type=Path,required=True);p.add_argument('--binding-root',required=True);p.add_argument('--output',type=Path);a=p.parse_args();r=qualify(a.kit,a.binding_root);s=json.dumps(r,sort_keys=True,indent=2)+'\n';print(s,end='')
    if a.output:
        with a.output.open('x',encoding='utf-8') as f:f.write(s)
