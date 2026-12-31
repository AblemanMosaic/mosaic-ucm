"""Small-workload timing observations, not a universal performance claim."""
import json,platform,time,statistics
from mosaic_cgre import applications as a, runtime,optimized

def ms(fn):
    times=[]
    for _ in range(7):
        t=time.perf_counter_ns();fn();times.append(time.perf_counter_ns()-t)
    return round(statistics.median(times)/1_000_000,5)
def run():
    out=[]
    for k in ('chip-relaxed','petri-conflict','petri-source'):
        q=a.NETS[k];p=a.net_compile(q);s=a.subject(p['model']);req=dict(s,goal_type=a.SENTINEL);ref=runtime.topology(req);opt=optimized.topology(req);assert ref==opt and opt['complete'];v,e,_,_=a.oracle(q)
        out.append({'case':k,'states':len(v),'edges':len(e),'logical_match_work':opt['match_work'],'direct_integer_oracle_ms':ms(lambda:a.oracle(q)),'reference_topology_ms':ms(lambda:runtime.topology(req)),'indexed_topology_ms':ms(lambda:optimized.topology(req)),'domain_lowering_ms':ms(lambda:a.net_compile(q))})
    return {'host':platform.platform(),'python':platform.python_version(),'samples_per_case':7,'unit':'milliseconds','comparison_scope':'Small finite models; topology includes runtime bind, guard setup, closure; direct oracle only integer BFS. No equivalent receipt and topology closure services in oracle. Model construction excluded from topology timings.','observations':out}
if __name__=='__main__':print(json.dumps(run(),indent=2,sort_keys=True))
