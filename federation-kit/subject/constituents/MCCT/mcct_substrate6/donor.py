"""Pinned original r049 read-only computational witnesses.
Called in an isolated process with verified source on sys.path. No live state.
"""
import json,sys
from pathlib import Path
from . import model as m
from mosaic_mcct.substrate3.pipeline import make_rsc
from mosaic_mcct.substrate2.campaign import expected_rsc,projected_tessera
from mosaic_mcct.substrate2.api import pack_rsc
from ucm.native_core import build_native_program,lower_native_program,execute_native_reference
from uclop.canonical import Refusal

def investigate():
    base=json.loads((m.ROOT/'contracts/realization-space.json').read_bytes());out={}
    def observe(id,regs,ins,budget,expected,raw_out):
        p=build_native_program(program_id=id,registers=regs,max_steps=budget,instructions=ins,expected_result_i64=expected)
        projection=lower_native_program(p)
        try:actual=execute_native_reference(p);expected_status=0
        except Refusal as e:actual={'status':'REFUSED','reason':e.code};expected_status=m.CODES[e.code]
        s,v,n=raw_out;checked=s or (0 if v==expected else 9)
        m.need(checked==expected_status and (checked!=0 or (actual['result_i64'],actual['steps'])==(v,n)), 'R049_VM_DISAGREEMENT:'+id)
        return {'program_root':p['program_root'],'projection_hex':projection.hex(),'checked':actual}
    for c in m.roster():
        if c['kind']=='wire':continue
        x=c['case'];raw=bytes.fromhex(c['expected']['output_hex'])
        if c['kind']=='vm':
            out[c['id']]={'vm':[observe('t6_'+x['name'],x['registers'],x['instructions'],x['max_steps'],x['expected_result_i64'],m.decode_vm(raw))]}
        elif x['compute']:
            r=m.decode_co(c['raw'],raw);vm=[];cs=[];rows=[]
            for i,ins in enumerate(m.programs(x)):
                v=r['baseline'] if i==0 else r['candidate'];p=observe(x['id']+('_baseline' if i==0 else '_candidate'),[x['value']],ins,x['max_steps'],x['expected'],v)
                m.need(len(bytes.fromhex(p['projection_hex']))==r['projection_bytes'][i],'R049_SIZE');vm.append(p)
                metric='STEPS' if x['policy']=='WORK' else 'BYTES';metric_value=(v[2] if p['checked']['status']=='PASS' else 1000001) if metric=='STEPS' else r['projection_bytes'][i]
                rows.append({'configuration':{'VARIANT':'BASELINE' if i==0 else 'CANDIDATE','CORRESPONDS':r['checked_status'][0]==0 and r['checked_status'][i]==0,'PINNED':True,'LOCAL_ONLY':True},'metrics':{metric:metric_value,'BASELINE_TIE':i}})
            contract=make_rsc(base,{'program_root':vm[0]['program_root']},x['policy']);ex,up,t=expected_rsc(contract,rows)
            m.need((0 if ex['selected_index'] is None else ex['selected_index']+1)==r['choice'],'R049_SELECTION:'+x['id'])
            m.need(projected_tessera(contract,ex)==t,'R049_TESSERA_PROJECTION')
            out[c['id']]={'vm':vm,'rsc':{'contract':contract,'rows':rows,'expected':ex,'upstream':up,'tessera_projection':t,'wire_hex':pack_rsc(contract,rows).hex()}}
    return out

if __name__=='__main__':print(json.dumps(investigate(),sort_keys=True,separators=(',',':')))
