"""Operator-only SemCrys Standard CLI qualification, NOT run in Batch E.
Use an explicitly approved standalone executable (and independently admitted distribution).
No global cache adoption or semantic-equivalence claim. Scratch files only.
"""
import argparse,hashlib,json,os,subprocess,tempfile
from pathlib import Path
from mosaic_cgre.infrastructure import semantic_projection,verify_semantic_projection
from mosaic_cgre.model import canonical,strict_json

def h(b):return hashlib.sha256(b).hexdigest()
def need(v,msg):
    if not v:raise ValueError(msg)
def main():
    p=argparse.ArgumentParser();p.add_argument('--executable',type=Path,required=True);p.add_argument('--sha256',required=True);p.add_argument('--model',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();exe=a.executable.resolve(strict=True);need(exe.is_file() and h(exe.read_bytes())==a.sha256,'executable pin')
    m=strict_json(a.model.read_text(encoding='utf-8'));v=semantic_projection(m);verify_semantic_projection({'model':m,'projection':v,'expected_root':v['projection_root']});payload=canonical(v)
    with tempfile.TemporaryDirectory(prefix='cgre-semcrys-') as d:
        d=Path(d);src=d/'projection.json';src.write_bytes(payload);archive=d/'projection.crys';restored=d/'restored';records=[]
        # Keep explicit private cache/home roots. This is not an OS sandbox; see receiver contract.
        env=dict(os.environ,HOME=str(d),XDG_CACHE_HOME=str(d/'cache'),XDG_CONFIG_HOME=str(d/'config'),USERPROFILE=str(d),LOCALAPPDATA=str(d/'local'),APPDATA=str(d/'roaming'))
        for args in [['--help-json'],['pack',str(src),'-o',str(archive)],['verify',str(archive)],['unpack',str(archive),str(restored)]]:
            need(h(exe.read_bytes())==a.sha256,'executable changed');r=subprocess.run([str(exe),*args],cwd=d,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=180);records.append({'operation':args[0],'exit_code':r.returncode,'stdout_sha256':h(r.stdout),'stderr_sha256':h(r.stderr)});need(r.returncode==0,'SemCrys command failed: '+args[0])
        files=[f for f in restored.rglob('*') if f.is_file()];need(len(files)==1 and not files[0].is_symlink() and files[0].name=='projection.json' and files[0].read_bytes()==payload,'roundtrip mismatch');result={'schema':'mosaic.cgre.semcrys-roundtrip.v0.1','executable_sha256':a.sha256,'projection_root':v['projection_root'],'payload_sha256':h(payload),'archive_sha256':h(archive.read_bytes()),'input_bytes':len(payload),'archive_bytes':archive.stat().st_size,'operations':records,'standing':'LOCAL_EXACT_BYTE_ROUNDTRIP','semantic_equivalence':'NOT_ESTABLISHED','distribution_closure':'NOT_ESTABLISHED','authority_effect':'NONE'}
    with a.output.open('x',encoding='utf-8') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n')
    print(json.dumps(result,sort_keys=True))
if __name__=='__main__':main()
