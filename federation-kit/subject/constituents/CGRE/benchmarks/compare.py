"""Compare exact matched outputs, logical work, and wall-clock observations.
Synthetic workloads, not general speedup claims. Run outside frozen packet for output."""
import argparse,json,time,statistics,platform
from pathlib import Path
from mosaic_cgre import runtime as rt,optimized as opt

def med(fn,n=7):
    times=[]
    for _ in range(n):
        t=time.perf_counter_ns();fn();times.append(time.perf_counter_ns()-t)
    return int(statistics.median(times))
def run_match(m,g,i):
    b=rt.Budget(100000);rows=list(m(g,i,b));return rows,b.used

def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path);a=p.parse_args();matches=[]
    for n in (32,128,256):
        ns={f'n{i:04}':'A' for i in range(n)};ids=list(ns);g={'nodes':ns,'edges':[[ids[i],'next',ids[i+1]] for i in range(n-1)]};i={'variables':[['x','A'],['y','A']],'require_edges':[['x','next','y']]};ix=opt.IndexedMatcher();baseline=run_match(rt.matchings,g,i);candidate=run_match(ix,g,i);assert baseline==candidate
        memo=opt.MatchMemo();assert run_match(memo,g,i)==baseline;assert run_match(memo,g,i)==baseline;hit=memo.hits
        matches.append({'vertices':n,'matches':len(baseline[0]),'logical_candidate_work_each':baseline[1],'indexed_candidate_probes':ix.probes,'index_lookups':ix.index_lookups,'memo_hits_after_repeat':hit,'reference_median_ns':med(lambda:run_match(rt.matchings,g,i)),'indexed_median_ns':med(lambda:run_match(opt.IndexedMatcher(),g,i)),'memo_repeat_median_ns':med(lambda:run_match(memo,g,i))})
    topology=[]
    for n in (64,256,512):
        es={(i,i+1) for i in range(n-1) if (i+1)%8};alt=es-{(2,3)};r=opt.Reachability(n,es);affected=r.patch(alt);assert r.opens()==opt.Reachability(n,alt).opens();r.patch(es)
        # Measure alternating patches on maintained state, excluding initial closure (reported separately).
        def patch_pair():r.patch(alt);r.patch(es)
        def full_pair():opt.Reachability(n,alt);opt.Reachability(n,es)
        topology.append({'vertices':n,'recomputed_rows':len(affected),'reused_rows':n-len(affected),'full_pair_median_ns':med(full_pair),'incremental_pair_median_ns':med(patch_pair),'initial_full_median_ns':med(lambda:opt.Reachability(n,es))})
    data={'host':platform.platform(),'python':platform.python_version(),'match':matches,'reachability':topology,'measurement':'7-run medians; one host; not end-to-end planner timing','authority_effect':'NONE'};s=json.dumps(data,indent=2,sort_keys=True)+'\n';print(s,end='');
    if a.output:a.output.write_text(s,encoding='utf-8')
if __name__=='__main__':main()
