"""Actual UCM transtemporal archive: local reconstruct, never apply a rollback."""
import sys,json
from pathlib import Path
ucm,cgre,scratch=map(Path,sys.argv[1:4]);sys.path[:0]=[str(ucm/'src'),str(cgre/'src')]
from mosaic_cgre.model import canonical,need,digest
from mosaic_cgre.checkpoint import check
from ucm.transtemporal_archive import ingest_tree,verify_revision,materialize_revision,diff_revisions,storage_report

def main(q):
    repo=scratch/'archive';src=scratch/'revision';src.mkdir();cps=[q['prefix_checkpoint'],q['successor_checkpoint']];records=[]
    model=cps[0]['verified']['request']['executable']['projection'];(src/'model.json').write_bytes(canonical(model['model']))
    jurisdiction=digest('CGRE_F_LOCAL_UNBOUND_JURISDICTION')
    for i,cp in enumerate(cps,1):
        check({'checkpoint':cp,'expected_checkpoint_root':cp['checkpoint_root']});(src/'checkpoint.json').write_bytes(canonical(cp));rev=f'r{i:03d}';ing=ingest_tree(source=src,repository=repo,revision=rev,semantic_root=model['model_root'],governance_root=model['domains']['policy'],jurisdiction_root=jurisdiction,parent_revision=None if i==1 else 'r001');v=verify_revision(repository=repo,revision=rev);records.append({'ingest':ing,'verification':v})
    restore=[]
    for i,cp in reversed(list(enumerate(cps,1))):
        rev=f'r{i:03d}';target=scratch/('restored-'+rev);v=materialize_revision(repository=repo,revision=rev,destination=target);need((target/'checkpoint.json').read_bytes()==canonical(cp),'ARCHIVE_CHECKPOINT');need((target/'model.json').read_bytes()==canonical(model['model']),'ARCHIVE_MODEL');restore.append(v)
    delta=diff_revisions(repository=repo,before='r001',after='r002');need(delta['changed']==['checkpoint.json'] and delta['unchanged_count']==1,'ARCHIVE_DELTA');report=storage_report(repository=repo);need((repo/'HEAD').read_text().strip()=='r002','ARCHIVE_HEAD_CHANGED');return {'schema':'mosaic.cgre.f.archive.v1','revisions':records,'materializations':restore,'diff':delta,'storage':report,'head':'r002','rollback':'RECONSTRUCTION_ONLY_NO_LIVE_STATE_CHANGE','authority_effect':'NONE'}
if __name__=='__main__':print(json.dumps(main(json.load(sys.stdin)),sort_keys=True))
