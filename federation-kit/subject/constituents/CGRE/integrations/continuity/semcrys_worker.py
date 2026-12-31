"""Run native source-pinned SemCrys transport and typed-key integerization in scratch."""
import sys,json,hashlib
from pathlib import Path
sc,cgre,scratch=map(Path,sys.argv[1:4]);sys.path[:0]=[str(sc/'src'),str(cgre/'src')]
from mosaic_cgre.model import canonical,need
from mosaic_cgre.infrastructure import semantic_projection,verify_semantic_projection
from semcrys_core.semantic import build_registry,integerize,restore
from semcrys_lite.core import tokenize_text
from semcrys import standard_archive
import subprocess,os

def sha(raw):return hashlib.sha256(raw).hexdigest()
def main(q):
    out=[]
    for model in q['models']:
        p=semantic_projection(model);verify_semantic_projection({'model':model,'projection':p,'expected_root':p['projection_root']})
        # Explicit local typed identities; tokens are not inferred canonical semantic identities.
        entries=[{'integer_id':r['id']+1,'semantic_key':r['kind']+':'+r['label'],'surface':'Term'+str(r['id']+1)} for r in p['legend']]
        reg=build_registry(entries);text=' '.join(r['surface'] for r in entries).encode();stream=integerize(text,reg);need(restore(stream,reg)==text and stream['semantic_event_count']==len(entries),'NATIVE_SEMANTIC_RESTORE')
        out.append({'model_root':p['model_root'],'projection':p,'registry':reg,'stream':stream,'restored_sha256':sha(text),'canonical_identity':'NOT_ESTABLISHED'})
    folder=scratch/'transport';folder.mkdir();(folder/'checkpoint.json').write_bytes(canonical(q['checkpoint']));(folder/'projections.json').write_bytes(canonical([row['projection'] for row in out]));archive=scratch/'transport.crys';dest=scratch/'restored';ops=[]
    env=dict(os.environ,PYTHONPATH=str(sc/'src'),PYTHONDONTWRITEBYTECODE='1',HOME=str(scratch),XDG_CACHE_HOME=str(scratch/'cache'),XDG_CONFIG_HOME=str(scratch/'config'))
    for name,args in [('pack',['pack','transport','-o','transport.crys','--no-cache','--workers','1']),('verify',['verify','transport.crys']),('unpack',['unpack','transport.crys','restored'])]:
        r=subprocess.run([sys.executable,'-B','-m','semcrys','--progress','quiet',*args],cwd=scratch,env=env,capture_output=True,timeout=120);need(r.returncode==0,'SEMCRYS_'+name.upper()+':'+r.stderr.decode(errors='replace')[-300:]);v=json.loads(r.stdout);need(v['status']=='PASS','SEMCRYS_STATUS');ops.append({'operation':name,'result':{k:value for k,value in v.items() if k!='output'},'stdout_sha256':sha(r.stdout),'projection':'EXCLUDES_DISPOSABLE_OUTPUT_PATH'})
    actual={x.name:x.read_bytes() for x in dest.rglob('*') if x.is_file()};expected={x.name:x.read_bytes() for x in folder.iterdir()};need(actual==expected,'SEMCRYS_TRANSPORT_RESTORE')
    # Return the archive outside the scratch worker only through the operator output; no cache or authority adoption.
    return {'schema':'mosaic.cgre.f.semcrys.v1','semantic_cases':out,'transport':{'operations':ops,'source_hashes':{k:sha(v) for k,v in expected.items()},'archive_sha256':sha(archive.read_bytes()),'archive_bytes':archive.stat().st_size,'restored_files':len(actual),'standing':'NATIVE_EXACT_RECONSTRUCTION'},'authority_effect':'NONE'}
if __name__=='__main__': print(json.dumps(main(json.load(sys.stdin)),sort_keys=True))
