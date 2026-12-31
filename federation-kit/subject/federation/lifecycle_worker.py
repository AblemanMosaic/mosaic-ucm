"""Worker loaded only with exact verified donor and MCCT source exports."""
import json,sys
from pathlib import Path

def main():
    from mcct_substrate6r3 import donor,model
    from ucm.realization import select_configuration
    q=json.loads(Path(sys.argv[2]).read_bytes())
    if sys.argv[1]=='contracts':
        rows=[donor.constraint(x['id'],q['contract']['realization_contract'],q['before'],x['after']) for x in q['variants']]
        ob=donor.obligation('journal',q['contract'])
        v={'constraints':rows,'obligation':ob}
    elif sys.argv[1]=='preference':
        v=select_configuration(q['contract'],q['candidates'])
    elif sys.argv[1]=='graph':
        from mcct_substrate6r5.worker import aclab
        v=aclab(q['graph'],q['facts'])
    elif sys.argv[1]=='setup':
        from mcct_substrate6r5.campaign import companion_check,r049
        from mosaic_mcct.dependencies import bind
        w=Path(q['work']);w.mkdir();ext,comp=companion_check(q['atlas'],q['aclab'],w);deps,records=bind(Path(q['private']),w/'donor',('UCM','CGRE_CORE'));src,identity=r049(Path(q['supplementary']),deps['UCM'],w)
        v={'paths':[str(src),str(ext/'mosaic-aclab/src'),str(deps['CGRE_CORE']/'src')],'companion_identity':comp,'donors':records,'r049':identity}
    elif sys.argv[1]=='bind':
        from mcct_substrate6r5.model import exact_tree
        from ucm.thr_cas import build_thr_manifest,verify_thr_manifest
        from ucm.pippi_cmba import _load_cmba,CMBA_WHEEL_SHA256
        payload=exact_tree(Path(q['payload_directory']));thr=build_thr_manifest(application_id='UCM02-T3-LIFECYCLE',payloads=payload,meaning=q['meaning'],admissibility=q['admissibility'],locality=q['locality'],receipts=q['receipts']);assert verify_thr_manifest(thr,payloads=payload)==thr
        modules,identity=_load_cmba(CMBA_WHEEL_SHA256);b=modules['cmba_core.bindings'];e=modules['cmba_core.evaluation'];r=modules['cmba_core.registry'];profile=b.profile_reference(r.contract('cmba.generic'));values={'ucm02.thr':thr,'ucm02.dispositions':q['admissibility'],'ucm02.receipts':q['receipts']};dims=[b.dimension(k,'observable-record','ucm02.t3.'+k.split('.')[-1]+'.v1',v,critical=False) for k,v in sorted(values.items())];binding=b.bind(profile,dims,relations=[b.relation('thr-body','references-native-root',b.reference('mosaic.ucm.thr-body',thr['h_body']))]);inspection=b.inspect(binding,values,expected_root=binding['binding_root']);ctx=e.context_for(binding,epoch=0,jurisdiction='ucm02-t3-disposable-fixture');ctx['authority_snapshot']={'recognition':'NOT_ESTABLISHED','authority_effect':'NONE'};receipt=e.evaluate(binding,values,ctx);replay=e.replay(receipt,binding,values,ctx)
        if receipt['body']['result']['status']!='MATCH_FOR_SUPPLIED_EVIDENCE' or replay['status']!='MATCH_EXACT_EVALUATION_REPLAY':raise ValueError('CMBA_REPLAY')
        v={'thr':thr,'cmba':{'identity':identity,'binding':binding,'values':values,'inspection':inspection,'context':ctx,'receipt':receipt,'replay':replay,'authority_effect':'NONE'}}
    else:raise ValueError('worker operation')
    print(json.dumps(v,sort_keys=True,ensure_ascii=True,allow_nan=False))
if __name__=='__main__':main()
