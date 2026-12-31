"""MEC's own CGSOS adapter, selected private storage only. One attempt per write.
No provider deployment, migration authority, or retry of uncertain operations.
"""
import sys,json,hashlib
from pathlib import Path
mec,cgsos,cgre,store=map(Path,sys.argv[1:5]);sys.path[:0]=[str(mec),str(cgre/'src')]
from mosaic_environment_compiler.integration_storage import ConstitutionalDocumentStore,admit_storage_source
from mosaic_cgre.model import canonical,strict_json,need
from mosaic_cgre.checkpoint import check,prepare,resume
from mosaic_cgre.runtime import execute

def main(q):
    cp=q['checkpoint'];pin=q['expected_checkpoint_root'];check({'checkpoint':cp,'expected_checkpoint_root':pin});ad=admit_storage_source(cgsos)
    # This local owner is a declared test fixture; storage permission is not CGRE authority.
    with ConstitutionalDocumentStore(cgsos,store,create=True,storage_id='cgre-f-checkpoint-fixture') as s:
        before=s.mutate('document.create','cgre.prefix',canonical(cp).decode('ascii'));need(before['status']=='COMMITTED','PREFIX_STORAGE');proof0=s.verify_integrity();need(proof0['passed'],'STORAGE_INTEGRITY')
    # Explicit close/reopen, then reconstruct and resume. No re-sending the first write.
    with ConstitutionalDocumentStore(cgsos,store,storage_id='cgre-f-checkpoint-fixture') as s:
        restored=s.read();need(restored['content'].encode()==canonical(cp),'PREFIX_RESTORE');c=strict_json(restored['content']);r=resume({'checkpoint':c,'expected_checkpoint_root':pin,'goal_type':q['goal_type'],'actions':q['actions']});v=r['verified'];need(v['occurrence']==execute(v['request']),'ONE_SHOT_CORRESPONDENCE');cp2=prepare(v)
        after=s.mutate('document.revise','cgre.suffix',canonical(cp2).decode('ascii'));need(after['status']=='COMMITTED','SUFFIX_STORAGE');proof1=s.verify_integrity();need(proof1['passed'],'STORAGE_INTEGRITY');hist=s.retention_inspect();rows=hist['blob_reads'];need({z['content'] for z in rows}=={canonical(cp).decode(),canonical(cp2).decode()},'HISTORY_RECONSTRUCTION')
    with ConstitutionalDocumentStore(cgsos,store,storage_id='cgre-f-checkpoint-fixture') as s:
        need(s.read()['content'].encode()==canonical(cp2),'SUCCESSOR_RESTORE');proof2=s.verify_integrity();need(proof2['passed'],'STORAGE_FINAL_INTEGRITY')
    # Do not expose local source paths; exact private input archive and selected manifest pinned separately.
    return {'schema':'mosaic.cgre.f.storage.v1','source_admission':{k:ad[k] for k in ('status','profile_id','abi_id','files')},'prefix_checkpoint':cp,'prefix_mutation':before,'resume':r,'successor_checkpoint':cp2,'successor_mutation':after,'native_integrity':[proof0,proof1,proof2],'retained_generations':[{'generation':z['generation'],'kind':z['kind'],'content_sha256':z['content_sha256'],'blob_id':z['blob_id']} for z in rows],'standalone_computation':'ONE_SHOT_IDENTICAL','storage_scope':'OWNED_LOCAL_FIXTURE_ONLY','authority_effect':'NONE','current_use':'NOT_ESTABLISHED'}
if __name__=='__main__': print(json.dumps(main(json.load(sys.stdin)),sort_keys=True))
