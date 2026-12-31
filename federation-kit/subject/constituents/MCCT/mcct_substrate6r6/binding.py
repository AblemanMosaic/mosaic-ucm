"""Actual pinned UCM THR and CMBA binding of this fixture evidence."""
import json,sys
from pathlib import Path
from . import model as m
from mcct_substrate6r5.model import exact_tree

def run(q):
    from ucm.thr_cas import build_thr_manifest,verify_thr_manifest
    from ucm.pippi_cmba import _load_cmba,CMBA_WHEEL_SHA256
    payloads=exact_tree(Path(q['directory']));thr=build_thr_manifest(application_id='MCCT-T6R6-FIXTURE-ADOPTION',payloads=payloads,meaning=q['meaning'],admissibility=q['admissibility'],locality=q['locality'],receipts=q['receipts']);m.need(verify_thr_manifest(thr,payloads=payloads)==thr,'THR_REPLAY')
    modules,identity=_load_cmba(CMBA_WHEEL_SHA256);b=modules['cmba_core.bindings'];e=modules['cmba_core.evaluation'];r=modules['cmba_core.registry'];profile=b.profile_reference(r.contract('cmba.generic'));values={'mcct.thr':thr,'mcct.dispositions':q['admissibility'],'mcct.receipts':q['receipts']};dims=[b.dimension(k,'observable-record','mcct.t6r6.'+k.split('.')[-1]+'.v1',v,critical=False) for k,v in sorted(values.items())];binding=b.bind(profile,dims,relations=[b.relation('thr-body','references-native-root',b.reference('mosaic.ucm.thr-body',thr['h_body']))]);inspection=b.inspect(binding,values,expected_root=binding['binding_root']);ctx=e.context_for(binding,epoch=0,jurisdiction=m.JURISDICTION);ctx['authority_snapshot']={'recognition':'NOT_ESTABLISHED','authority_effect':'NONE'};receipt=e.evaluate(binding,values,ctx);replay=e.replay(receipt,binding,values,ctx);m.need(receipt['body']['result']['status']=='MATCH_FOR_SUPPLIED_EVIDENCE' and replay['status']=='MATCH_EXACT_EVALUATION_REPLAY','CMBA_REPLAY');return thr,{'identity':identity,'binding':binding,'values':values,'inspection':inspection,'context':ctx,'receipt':receipt,'replay':replay,'claim_ceiling':'EXACT_VALUES_AND_STRUCTURE_ONLY','authority_effect':'NONE'}
if __name__=='__main__':print(json.dumps(run(json.loads(Path(sys.argv[1]).read_bytes())),sort_keys=True,ensure_ascii=True,allow_nan=False))
