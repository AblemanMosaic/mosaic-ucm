"""Run the local exchange and configuration/evidence pipeline; never invokes native UCM."""
import argparse,hashlib,json
from pathlib import Path
from mosaic_cgre.model import compile_model,digest,shape
from mosaic_cgre.runtime import lower,search,execute
from mosaic_cgre.integration import prepare,verify_exchange,realize_config,export_occurrence,verify_export,impact
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent

def software_manifest():
    # source-profile root, not a native release manifest
    return {p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((ROOT/'src/mosaic_cgre').rglob('*')) if p.is_file() and '__pycache__' not in p.parts}
def build(name,guards=None):
    m=json.loads((HERE/name).read_text());e=lower({'projection':compile_model(m),'guards':guards or {}});return prepare({'executable':e,'expected_root':e['executable_root'],'software_root':digest(software_manifest())})
def pins(q,o):return {'request':q,'occurrence':o,'expected_root':q['expected_root'],'expected_request_root':digest(q),'expected_head':o['head'],'expected_occurrence_root':o['occurrence_root']}
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path);args=parser.parse_args()
    native=build('reflection.model.json');x=build('reflection.standalone.json');e=x['request']['executable'];s={'executable':e,'expected_root':e['executable_root']};r=search(dict(s,goal_type='C'),True);q=dict(s,plan=r['plan'],actions=r['actions']);o=execute(q);v=pins(q,o)
    # Synthetic caller declarations, deliberately not an authenticated receiver evidence subject.
    metadata={'environment_root':digest('fixture-environment'),'verifier_root':digest('fixture-verifier'),'issuer_root':digest('fixture-issuer'),'issued_at':100,'now':101,'not_after':200}
    exp=export_occurrence({'exchange':x,'expected_exchange_root':x['exchange_root'],'verified':v,'metadata':metadata});shape('receiver-evidence',exp)
    checked=verify_export({'export':exp,'expected_export_root':exp['export_root']})
    results=[]
    for strategy,claim,bits,expr in [('FIELD','EXACT',8,'sqrt2'),('FIELD','SIGN',8,'near_zero'),('INTERVAL','SIGN',8,'near_zero'),('INTERVAL','SIGN',128,'near_zero'),('INTERVAL','ENCLOSURE',32,'sqrt2'),('BINARY64','DIAGNOSTIC',8,'sqrt2')]:
        cfg={'STRATEGY':strategy,'CLAIM':claim,'PRECISION_BITS':bits};rr=realize_config({'exchange':x,'expected_exchange_root':x['exchange_root'],'configuration':cfg,'bits':min(bits,8),'expression':expr});shape('receiver-realization',rr);results.append(rr)
    lo=build('reflection.standalone.json',{'adapt':{'expression':'near_zero','request':{'kind':'sign','strategy':'interval','bits':8,'budget':8},'sign':1}})
    hi=build('reflection.standalone.json',{'adapt':{'expression':'near_zero','request':{'kind':'sign','strategy':'interval','bits':8,'budget':128},'sign':1}})
    diff=impact({'before':lo,'expected_before_root':lo['exchange_root'],'after':hi,'expected_after_root':hi['exchange_root'],'receiver_trust_changed':False})
    summary={'native_exchange_root':native['exchange_root'],'native_model_standing':native['request']['executable']['standing'],'native_roster_cases':len(native['rsc_cases']),'local_admissible_configurations':sum(i['expected_admissible'] for i in native['rsc_cases']),'replayed_events':exp['replay']['events'],'export_check':checked,'realization_results':[{'strategy':rr['configuration']['STRATEGY'],'claim':rr['configuration']['CLAIM'],'budget':rr['configuration']['PRECISION_BITS'],'standing':rr['certificate_check']['standing']} for rr in results],'impact':diff,'native_standing':'NOT_RUN','authority_effect':'NONE'}
    if args.output:
        args.output.mkdir(parents=True,exist_ok=True)
        for name,data in [('native-exchange',native),('standalone-exchange',x),('receiver-evidence',exp),('realization-results',results),('receiver-summary',summary),('software-manifest',software_manifest())]:
            (args.output/(name+'.json')).write_text(json.dumps(data,sort_keys=True,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(summary,sort_keys=True,indent=2))
if __name__=='__main__':main()
