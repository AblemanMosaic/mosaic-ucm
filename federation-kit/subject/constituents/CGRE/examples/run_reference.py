"""Deterministic experiment suite; writes only when caller supplies --output."""
import argparse,json
from pathlib import Path
from mosaic_cgre.model import compile_model,digest,shape
from mosaic_cgre.runtime import lower,search,topology,execute
from mosaic_cgre.verification import replay,evidence
HERE=Path(__file__).resolve().parent

def load(name):return json.loads((HERE/(name+'.standalone.json')).read_text(encoding='utf-8'))
def subject(m,guards=None):
    e=lower({'projection':compile_model(m),'guards':guards or {}});return {'executable':e,'expected_root':e['executable_root']}
def witness(q):
    o=execute(q);shape('occurrence',o)
    v={'request':q,'occurrence':o,'expected_root':q['expected_root'],'expected_request_root':digest(q),'expected_head':o['head'],'expected_occurrence_root':o['occurrence_root']}
    return o,replay(v),evidence(v)
def counter(n):
    m=load('counter');g=m['initial'];nodes=g['nodes'];nodes={k:v for k,v in nodes.items() if v!='cell:A'};es=[e for e in g['edges'] if not (e[0]=='rootA' or e[0].startswith('A'))]
    prev='rootA'
    for i in range(n):
        name='A'+str(i);nodes[name]='cell:A';es.append([name,'prev',prev]);prev=name
    es.append(['rootA','top',prev]);m['initial']={'nodes':nodes,'edges':sorted(es)};m['limits']['match_candidates']=100000
    return m

def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path);a=p.parse_args();cases=[];records=[]
    for n in (0,1,2,4,8,16,32):
        s=subject(counter(n));pl=search(dict(s,goal_type='pc:halt'),True);assert pl['standing']=='GOAL_FOUND',(n,pl['cutoffs'])
        q=dict(s,plan=pl['plan'],actions=pl['actions']);o,v,ev=witness(q);types=list(o['final']['graph']['nodes'].values());expect=(0,3+2*n,3*n+1);got=(types.count('cell:A'),types.count('cell:B'),len(o['events']));assert expect==got and o['termination']=='GOAL_REACHED'
        cases.append({'initial_a':n,'initial_b':3,'final_a':got[0],'final_b':got[1],'steps':got[2],'planner_work':pl['match_work'],'replayed':v['events']});records.append({'case':'counter_'+str(n),'request':q,'occurrence':o,'replay':v,'evidence':ev})
    ref=[]
    for bits in (8,128):
        guard={'adapt':{'expression':'near_zero','request':{'kind':'sign','strategy':'interval','bits':8,'budget':bits},'sign':1}}
        s=subject(load('reflection'),guard);pl=topology(dict(s,goal_type='C'))
        ref.append({'budget_bits':bits,'states':len(pl['states']),'edges':len(pl['edges']),'standing':pl['standing'],'holds':pl['held_candidates'],'complete':pl['complete'],'minimal_open_sets':pl['minimal_open_sets']})
        if pl['actions'] is not None:q=dict(s,plan=pl['plan'],actions=pl['actions'])
        else:q=dict(s,plan={'schema':'mosaic.cgre.planning-ir.v0.1','model_root':s['executable']['projection']['model_root'],'goal_type':'C','candidate_rules':['adapt'],'status':'PROPOSED','authority_effect':'NONE'},actions=[{'rule':'adapt','match':{'x':'start'}}])
        o,v,ev=witness(q);ref[-1]['termination']=o['termination'];ref[-1]['certificate_standing']=o['guard_records']['adapt']['result']['standing'];records.append({'case':'guard_'+str(bits),'request':q,'occurrence':o,'replay':v,'evidence':ev})
    summary={'counter_cases':cases,'precision_guard_cases':ref,'replayed_events':sum(r['replay']['events'] for r in records),'authority_effect':'NONE','claim_boundary':'LOCAL_REFERENCE_ONLY'}
    if a.output:
        a.output.mkdir(parents=True,exist_ok=True)
        for name,data in [('reference-summary.json',summary),('reference-occurrences.json',records)]:
            (a.output/name).write_text(json.dumps(data,sort_keys=True,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(summary,sort_keys=True,indent=2))
if __name__=='__main__':main()
