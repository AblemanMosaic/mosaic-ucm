"""Operator-controlled optional native checks. Input paths never enter agent IR."""
import argparse,json,hashlib
from pathlib import Path
from mosaic_cgre import runtime,verification,infrastructure,checkpoint,applications
from mosaic_cgre.native_rel import NativeRewriter
from mosaic_cgre.model import need

def qualify(records,library,pin,wheel):
    native=NativeRewriter(library,pin);rows=[];bindings=[]
    for x in records:
        r=x['result'];v=r['witness']['verified'] if x['kind']=='bounded-net' else r['verified'] if x['kind']=='precision-route' else r['refused_activation']
        o=runtime.execute(v['request'],rewriter=native);need(o==v['occurrence'],'NATIVE_APPLICATION_CORRESPONDENCE');verification.replay(v)
        rows.append({'case':x['case'],'events':len(o['events']),'head':o['head'],'standing':'BOUNDED_NATIVE_CORRESPONDENCE'})
        source={'kind':'occurrence','subject':v};sealed=infrastructure.seal_binding(source,wheel);q={'source':source,'sealed':sealed,'expected_binding_root':sealed['native']['binding']['binding_root'],'expected_custody_root':sealed['custody_root']};proof=infrastructure.verify_binding(q,wheel);bindings.append({'case':x['case'],'source':source,'sealed':sealed,'verification':proof})
    return {'authority_effect':'NONE','native_library_sha256':pin,'native_cases':rows,'native_calls':native.calls,'binding_cases':len(bindings),'native_events':sum(x['events'] for x in rows),'current_use':'NOT_ESTABLISHED'},bindings

def main():
    p=argparse.ArgumentParser();p.add_argument('--records',type=Path,required=True);p.add_argument('--library',type=Path,required=True);p.add_argument('--sha256',required=True);p.add_argument('--wheel',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();s,b=qualify(json.loads(a.records.read_text()),a.library,a.sha256,a.wheel);a.output.mkdir(parents=True,exist_ok=True)
    for n,v in [('native-summary.json',s),('native-bindings.json',b)]: (a.output/n).write_text(json.dumps(v,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    print(json.dumps(s,indent=2,sort_keys=True))
if __name__=='__main__':main()
