"""Source-pinned UCM and SemCrys observations on six application families."""
import argparse,json,sys,tempfile,subprocess
from pathlib import Path
from copy import deepcopy
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'integrations/continuity'))
from qualify_continuity import PIN,extract,run_worker
from mosaic_cgre.model import digest,canonical,need
from mosaic_cgre.checkpoint import prepare
from mosaic_cgre import applications as app
from mosaic_cgre.integration import prepare as exchange
SELECT=['chip-relaxed','geometry-positive-low','adaptive-recovery','migration-reconciled','configuration-admitted','knowledge-alternatives']
def native_ucm(root,exchanges):
    sys.path[:0]=[str(root/'src'),str(ROOT/'integrations/continuity')];sys.argv=[sys.argv[0],str(root),str(ROOT)]
    from ucm_worker import manifest
    from ucm import realization as rsc,amcas
    from ucm.contract_workbench import initialize_amcas_contract,doctor_contract
    from ucm.authoring import lint_amcas_contract
    m=manifest();rows=[]
    for x in exchanges:
        e=x['exchange'];c=rsc.validate_contract(e['rsc']);decl=deepcopy(e['amcas_initializer']);decl['subject_root']=e['roots']['model'];decl['manifest_root']=e['roots']['software'];decl['realization_contract']=c;am=amcas.validate_contract(initialize_amcas_contract(**decl));lint=lint_amcas_contract(am);doctor=doctor_contract('AMCAS',am);ir=amcas.compile_contract(am);need(ir['realization_contract_root']==c['root'] and doctor['readiness']=='PASS_AUTHORING_ONLY','UCM_APPLICATION_AUTHORING');rows.append({'case':x['case'],'model_root':e['roots']['model'],'contract':am,'compiled':ir,'lint':lint,'doctor':doctor,'rsc_root':c['root'],'authority_effect':'NONE'})
    return {'source_manifest':m,'cases':rows,'standing':'NATIVE_AUTHORING_ONLY','authority_effect':'NONE'}
def main():
    p=argparse.ArgumentParser();p.add_argument('--ucm',type=Path,required=True);p.add_argument('--semcrys',type=Path,required=True);p.add_argument('--records',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();records={x['case']:x for x in json.loads(a.records.read_text())};models=[];ex=[];software=digest({'scope':'G_APPLICATION_FIXTURE','application_source_sha256':__import__('hashlib').sha256((ROOT/'src/mosaic_cgre/applications.py').read_bytes()).hexdigest()});cp=None
    for name in SELECT:
        x=records[name];r=x['result'];v=r['witness']['verified'] if x['kind']=='bounded-net' else r['verified'] if x['kind']=='precision-route' else r['isolation'];e=v['request']['executable'];models.append(e['projection']['model']);ex.append({'case':name,'exchange':exchange({'executable':e,'expected_root':e['executable_root'],'software_root':software})})
        if name=='geometry-positive-low':cp=prepare(v)
    with tempfile.TemporaryDirectory(prefix='cgre-g-receivers-') as d:
        d=Path(d);u=extract(a.ucm,PIN['ucm'],d/'u')/'mosaic-ucm-main';s=extract(a.semcrys,PIN['semcrys'],d/'s')/'semcrys-core-main';uc=native_ucm(u,ex);sc=run_worker('semcrys_worker.py',[s,ROOT,d],{'models':models,'checkpoint':cp},d)
    a.output.mkdir(parents=True,exist_ok=True)
    for name,value in [('ucm-application-authoring.json',uc),('semcrys-application-projections.json',sc)]: (a.output/name).write_text(json.dumps(value,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    print(json.dumps({'ucm_models':len(uc['cases']),'ucm_manifest_members':uc['source_manifest']['member_count'],'semcrys_models':len(sc['semantic_cases']),'semcrys_entries':sum(x['registry']['entry_count'] for x in sc['semantic_cases']),'restored_files':sc['transport']['restored_files'],'authority_effect':'NONE'},sort_keys=True))
if __name__=='__main__':main()
