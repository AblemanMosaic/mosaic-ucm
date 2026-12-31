"""Build the deterministic application evidence and an offline evidence viewer.
Use --output to write to an explicitly selected directory outside the frozen tree.
"""
import argparse,json
from pathlib import Path
from mosaic_cgre import applications as a, verification
from mosaic_cgre.model import digest, shape

def run():
    records=[];summary=[]
    for c in a.CASES:
        x=a.app_run({'case':c});shape('application-result',x);r=x['result'];records.append(x)
        if x['kind']=='bounded-net':
            w=r['witness'];v=w['verified'];proof=w['replay'];row=dict(states=len(r['states']),edges=len(r['edges']),blocked=len(r['capacity_blocked']),deadlocks=len(r['deadlocks']),target=w['target'],complete=r['complete'],rule_variants=r['compiled_rules'])
        elif x['kind']=='precision-route':
            v=r['verified'];proof=r['replay'];row=dict(route=r['route'],states=len(r['topology']['states']),edges=len(r['topology']['edges']),holds=r['topology']['held_candidates'],sign=r['clearance_sign_oracle'])
        else:
            v=r['refused_activation'];proof=r['replay'];row=dict(isolation=r['isolation']['occurrence']['termination'],revision=r['proposal']['standing'])
        assert verification.replay(v)==proof
        row.update(case=c,kind=x['kind'],standing=r['standing'],termination=v['occurrence']['termination'],events=len(v['occurrence']['events']),receipt_head=v['occurrence']['head'],occurrence_root=v['occurrence']['occurrence_root']);summary.append(row)
    return {'schema':'mosaic.cgre.g.application-summary.v1','authority_effect':'NONE','cases':summary,'cases_root':digest(records),'replayed_events':sum(x['events'] for x in summary),'net_states':sum(x['states'] for x in summary if x['kind']=='bounded-net'),'net_edges':sum(x['edges'] for x in summary if x['kind']=='bounded-net'),'net_cases':len(a.NETS),'application_cases':len(records)},records

def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path);o=p.parse_args();s,records=run()
    if o.output:
        o.output.mkdir(parents=True,exist_ok=True)
        for n,v in [('summary.json',s),('occurrences.json',records)]: (o.output/n).write_text(json.dumps(v,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    print(json.dumps(s,indent=2,sort_keys=True))
if __name__=='__main__':main()
