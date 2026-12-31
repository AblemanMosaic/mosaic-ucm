"""Isolated pinned donor workers: actual ACLab/CGRE and UCM THR/CMBA."""
import sys,json
from pathlib import Path
from . import model as m

def aclab(graph,facts):
    from mosaic_aclab.core import root,independent,check,query,verify_query
    from mosaic_aclab.applicability import prepare_problem,features_v2
    from mosaic_aclab.realizations import run
    p=prepare_problem(graph,root(graph));full,fullrows=run(graph,'PYTHON_FULL_BFS');selective,selrows=run(graph,'CGRE_PYTHON_SELECTIVE');m.need(full==selective==independent(graph),'ACLAB_CORRESPONDENCE');checked=check(graph,selective,p.problem_root);qs=[]
    for x in facts['queries']:
        q=query(graph,x['revision'],x['source'],x['target']);v=verify_query(graph,q,p.problem_root,root(q));m.need(q['kind']==x['expected'],'QUERY_DISPOSITION');qs.append({'case':x['case'],'witness':q,'verification':v})
    return {'problem_root':p.problem_root,'observation_root':root(full),'observation':full,'correspondence':checked,'features':features_v2(graph),'feature_key':p.feature_key,'physical_rows':{'full':fullrows,'selective':selrows},'query_results':qs,'rows_compared':len(graph['vertices'])*len(graph['revisions']),'selection':'HELD_NO_MATCHED_TRAINING_POLICY','authority_effect':'NONE'}

def bind_revision(payloads,meaning,admissibility,locality,receipts):
    from ucm.thr_cas import build_thr_manifest,verify_thr_manifest
    from ucm.pippi_cmba import _load_cmba,CMBA_WHEEL_SHA256
    thr=build_thr_manifest(application_id='MCCT-T6R5-FIXTURE-LINEAGE',payloads=payloads,meaning=meaning,admissibility=admissibility,locality=locality,receipts=receipts)
    m.need(verify_thr_manifest(thr,payloads=payloads)==thr,'THR_REPLAY')
    modules,identity=_load_cmba(CMBA_WHEEL_SHA256);b=modules['cmba_core.bindings'];e=modules['cmba_core.evaluation'];r=modules['cmba_core.registry'];profile=b.profile_reference(r.contract('cmba.generic'))
    values={'mcct.thr':thr,'mcct.dispositions':admissibility,'mcct.receipts':receipts}
    dims=[b.dimension(k,'observable-record','mcct.t6r5.'+k.split('.')[-1]+'.v1',v,critical=False) for k,v in sorted(values.items())]
    binding=b.bind(profile,dims,relations=[b.relation('thr-body','references-native-root',b.reference('mosaic.ucm.thr-body',thr['h_body']))]);inspection=b.inspect(binding,values,expected_root=binding['binding_root']);ctx=e.context_for(binding,epoch=0,jurisdiction='mcct-r4-fixture-lineage');ctx['authority_snapshot']={'recognition':'NOT_ESTABLISHED','authority_effect':'NONE'};receipt=e.evaluate(binding,values,ctx);replay=e.replay(receipt,binding,values,ctx)
    m.need(receipt['body']['result']['status']=='MATCH_FOR_SUPPLIED_EVIDENCE' and replay['status']=='MATCH_EXACT_EVALUATION_REPLAY','CMBA_REPLAY')
    return thr,{'identity':identity,'binding':binding,'values':values,'inspection':inspection,'context':ctx,'receipt':receipt,'replay':replay,'claim_ceiling':'COMMITMENT_STRUCTURE_AND_EXACT_VALUES_ONLY','authority_effect':'NONE'}

def main():
    op=sys.argv[1];q=json.loads(Path(sys.argv[2]).read_bytes())
    if op=='aclab':r=aclab(q['graph'],q['facts'])
    elif op=='binding':
        payloads=m.exact_tree(Path(q['payload_directory']));r=bind_revision(payloads,q['meaning'],q['admissibility'],q['locality'],q['receipts'])
    else:raise ValueError('UNKNOWN_WORKER')
    print(json.dumps(r,sort_keys=True,ensure_ascii=True,allow_nan=False))
if __name__=='__main__':main()
