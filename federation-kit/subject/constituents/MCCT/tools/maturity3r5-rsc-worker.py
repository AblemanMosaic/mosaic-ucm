#!/usr/bin/env python3
"""Pinned r049 RSC reference/packing worker, not a deployment authority."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(Path(sys.argv[1]).resolve()),str(ROOT)]
from ucm.realization import validate_contract
from mosaic_mcct.substrate3.pipeline import make_rsc
from mosaic_mcct.substrate2.campaign import expected_rsc,projected_tessera
from mosaic_mcct.substrate2.api import pack_rsc,decode_rsc
req=json.loads(Path(sys.argv[2]).read_bytes());out={}
for key,metrics in req['objectives'].items():
    c=make_rsc(json.loads((ROOT/'contracts/realization-space.json').read_bytes()),{'program_root':req['subject_root']},'WORK');c.pop('root',None);c['contract_id']='MCCT.T3R5.JOURNAL';c['contract_version']='T3.R005';c['subject']['subject_id']='MCCT.T3R5.JOURNAL';c['subject']['preserved_identity']=['EXACT_VALIDATED_JOURNAL','COUNT','WHOLE_SHA256','TERMINAL_ROOT'];c['subject']['forbidden_overrides']=['AUTHORITY','ROOT_PROFILE','SIGNING','EFFECTS'];c['possibility']['intended_variation']=['R004 versus R005 reusable row workspace and incremental hash, same plain output.'];c['objectives'][0].update(metric_id=key,measurement=metrics['measurement']);c['lowering']['targets'][0]['preservation_criteria']=c['subject']['preserved_identity'];c=validate_contract(c)
    cs=[{'configuration':{'VARIANT':n,'CORRESPONDS':req['eligible'][i],'PINNED':True,'LOCAL_ONLY':True},'metrics':{key:v,'BASELINE_TIE':i}} for i,(n,v) in enumerate(zip(['BASELINE','CANDIDATE'],metrics['values']))];expect,up,tess=expected_rsc(c,cs);wire=pack_rsc(c,cs)
    r={'contract':c,'candidates':cs,'expected':expect,'upstream':up,'tessera':tess,'wire_hex':wire.hex()}
    if 'native_outputs' in req:
        native=decode_rsc(bytes.fromhex(req['native_outputs'][key]),c,cs);r['native']=native;r['native_matches']=native==expect and projected_tessera(c,native)==tess
    out[key]=r
print(json.dumps(out,sort_keys=True))
