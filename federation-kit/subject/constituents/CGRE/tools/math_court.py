"""Predeclared finite mathematical roster; no claims of general CBMD theorem proof."""
import argparse,json,itertools
from pathlib import Path
from mosaic_cgre import applications as a, runtime as rt, optimized
from mosaic_cgre.model import digest

def roster():
    # Every initial marking of each 2-vertex capacity pair in {1,2}^2, weights 1,2.
    for w,c0,c1 in itertools.product((1,2),(1,2),(1,2)):
        for x,y in itertools.product(range(c0+1),range(c1+1)):
            yield a.net(f'pair_w{w}_c{c0}{c1}_m{x}{y}',['left','right'],[c0,c1],[x,y],[('fire_left',[w,0],[0,w]),('fire_right',[0,w],[w,0])])
    # Every legal five-chip marking of the two 3-vertex weighted path capacity profiles.
    for c in ('chip-blocked','chip-relaxed'):
        n=a.NETS[c]
        for x in itertools.product(*(range(k+1) for k in n['capacity'])):
            if sum(x)!=5:continue
            yield dict(n,id=n['id']+'_m'+''.join(map(str,x)),initial=list(x))

def run():
    rows=[]
    for q in roster():
        p=a.net_compile(q);s=a.subject(p['model']);req=dict(s,goal_type=a.SENTINEL);r=optimized.topology(req);ref=rt.topology(req);assert r==ref and r['complete']
        seen,es,blocked,_=a.oracle(q);m=p['model'];expected={digest({'graph':a.graph_for(q['capacity'],x),'active':m['active'],'ceiling':m['ceiling'],'epoch':0}):x for x in seen};states=[expected[z['root']] for z in r['states']];edges={(states[i],p['variants'][action['rule']],states[j]) for i,j,action in r['edges']};assert set(states)==seen and edges==es and len(edges)==len(r['edges'])
        rows.append({'id':q['id'],'input':q,'model_root':s['executable']['projection']['model_root'],'topology_root':digest(r),'states':len(states),'edges':len(edges),'blocked':len(blocked),'standing':'PASS_BOUNDED'})
    return {'schema':'mosaic.cgre.g.finite-math-court.v1','roster':'ALL_INITIAL_MARKINGS_CAPACITY_PAIRS_1_2_WEIGHT_1_2_PLUS_ALL_FIVE_CHIP_WEIGHTED_PATH_MARKINGS','cases':len(rows),'state_instances':sum(x['states'] for x in rows),'edge_instances':sum(x['edges'] for x in rows),'blocked_instances':sum(x['blocked'] for x in rows),'results':rows,'standing':'PASS_BOUNDED','authority_effect':'NONE'}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path);o=p.parse_args();r=run();s=json.dumps(r,indent=2,sort_keys=True)+'\n'
    if o.output:o.output.write_text(s,encoding='utf-8')
    print(json.dumps({k:v for k,v in r.items() if k!='results'},indent=2))
