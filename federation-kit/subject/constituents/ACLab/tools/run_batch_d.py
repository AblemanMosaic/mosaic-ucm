#!/usr/bin/env python3
"""Exact-source Batch D court. No real construction data, effects, or LLM calls."""
import argparse,json,platform,subprocess,sys,time,zipfile,statistics
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from mosaic_aclab.core import canonical, root, sha, need, check, query, verify_query
from mosaic_aclab import systems, reasoning
from mosaic_aclab.system_fixtures import fixtures
from mosaic_aclab.realizations import ARMS, Packed, run
from mosaic_aclab.reason_experiment import finite_oracle

def write(p,x):p.write_bytes(canonical(x)+b'\n')
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--cgre-zip',required=True,type=Path);a.add_argument('--batch-b-evidence',type=Path);a.add_argument('--work',required=True,type=Path);a.add_argument('--output',required=True,type=Path);a.add_argument('--cc',choices=('gcc','clang'),default='gcc');o=a.parse_args()
    w=o.work.resolve();out=o.output.resolve();need(all(x!=ROOT and ROOT not in x.parents for x in (w,out)),'OUTPUT_INSIDE_SOURCE');need(w!=out and w not in out.parents and out not in w.parents,'OUTPUT_WORK_OVERLAP');need(not w.exists() and not out.exists(),'OUTPUT_EXISTS');w.mkdir(parents=True);out.mkdir(parents=True);logs=[]
    def cmd(args):
        z=subprocess.run([str(x) for x in args],capture_output=True,text=True,check=True,timeout=120);logs.append({'argv':[str(x) for x in args],'stdout':z.stdout,'stderr':z.stderr});return z.stdout
    pin=json.loads((ROOT/'src/mosaic_aclab/pins.json').read_text())['cgre'];need(sha(o.cgre_zip)==pin['sha256'],'CGRE_ARCHIVE_PIN');cmd([sys.executable,'-B',ROOT/'VERIFY.py']);zipfile.ZipFile(o.cgre_zip).extractall(w);cg=w/pin['directory'];cmd([sys.executable,'-B',cg/'VERIFY.py']);sys.path.insert(0,str(cg/'src'));b=w/'build';ver=cmd([o.cc,'--version']).splitlines()[0];cmd(['cmake','-S',cg,'-B',b,'-DCMAKE_BUILD_TYPE=Release','-DCMAKE_C_COMPILER='+o.cc]);cmd(['cmake','--build',b,'--parallel','2']);cmd(['ctest','--test-dir',b,'--output-on-failure']);engine=b/'native/engine/cg4';ep=sha(engine);lib=b/'native/reachability/libcgrk_packed.so';lp=sha(lib);packed=Packed(lib,lp)
    ps=fixtures();hs=[root(p) for p in ps];inv=systems.investigate(ps,hs);write(out/'investigation.json',inv);g=inv['dependency_graph'];obs=inv['dependency_observation'];graphs={};times={};witnesses=[];gates={};case_records=[];counts=Counter();gate_counts=Counter();(out/'gates').mkdir();(out/'cases').mkdir()
    # All four realizations check every complete frame in the 16-scenario projection.
    for arm in ARMS:
        samples=[];physical=None
        for _ in range(5):
            t=time.perf_counter_ns();a,work=run(g,arm,packed);v=check(g,a,root(g));samples.append(time.perf_counter_ns()-t);need(a==obs,'GRAPH_OBSERVATION_MISMATCH');need(physical is None or physical==work,'GRAPH_WORK_MISMATCH');physical=work
        times[arm]=samples;graphs[arm]={'observation_root':root(obs),'physical_rows':physical,'frames':len(obs['frames']),'trials':len(samples)}
    # Every scenario gets a path/cut query for every ordered pair of distinct tasks.
    for rev in range(len(ps)):
        for a in range(len(g['vertices'])):
            for z in range(len(g['vertices'])):
                if a==z:continue
                wit=query(g,rev,a,z);v=verify_query(g,wit,root(g),root(wit));need((wit['kind']=='PATH')==(z in obs['frames'][rev]['rows'][a]),'IMPACT_MISMATCH');witnesses.append({'witness':wit,'check':v})
    write(out/'impact-witnesses.json',witnesses)
    transfer={'standing':'NOT_RUN_NO_POLICY_ARCHIVE','authority_effect':'NONE'}
    if o.batch_b_evidence:
        from mosaic_aclab.applicability import select_repeat, features_v2
        need(sha(o.batch_b_evidence)=='09c4e845b94fc5885d0a91df77b4f3b307b6f8ecc08a5b54c5d96f4d79aba5da','BATCH_B_EVIDENCE_PIN')
        with zipfile.ZipFile(o.batch_b_evidence) as z:policy=json.loads(z.read('evidence-B/'+o.cc+'/policy.json'))
        sel=select_repeat({'problem':g,'expected_problem_root':root(g),'policy':policy,'expected_policy_root':root(policy),'count':4});need(all(s['standing']=='HELD_NO_MATCHED_SOURCE_CLASS' and s['selected'] is None for s in sel['selections']),'POLICY_SCOPE');transfer={'standing':'HELD_NO_MATCHED_SOURCE_CLASS','features':features_v2(g),'policy':policy,'selection':sel,'archive_sha256':sha(o.batch_b_evidence),'authority_effect':'NONE'}
    write(out/'transfer.json',transfer)
    for p,r in zip(ps,inv['results']):
        c=r['certificate'];gc=c['gate_certificate'];gate=p['gate'];gh=root(gate);ch=root(gc);oracle=finite_oracle(gate);need(set(gc['known'])<=set(oracle['known']) and (not gc['complete'] or gc['answers']==oracle['answers'] and gc['known']==oracle['known']),'GATE_ORACLE')
        ref=reasoning.execute(gate,gc,gh,ch);native=reasoning.execute(gate,gc,gh,ch,binary=engine,binary_sha256=ep);need(ref==native,'GATE_NATIVE_CORRESPONDENCE');gate_record={'problem':gate,'certificate':gc,'execution':native,'oracle':oracle,'authority_effect':'NONE'};gates[p['id']]=root(gate_record);write(out/'gates'/f"{p['id']}.json",gate_record)
        # Exhaustive oracle is also run on held cases for research comparison only;
        # its optimum is not exposed by the bounded operational certificate.
        independent=systems.oracle(p);need(not c['complete'] or independent['candidate']==c['candidate'],'SCHEDULE_ORACLE');need(c['complete'] or r['check']['oracle'] is None,'HOLD_SCOPE')
        trials={'producer_ns':[],'independent_verify_ns':[],'oracle_ns':[]}
        for _ in range(5):
            t=time.perf_counter_ns();new=systems.solve(p,root(p));trials['producer_ns'].append(time.perf_counter_ns()-t);need(new==c,'DETERMINISM')
            t=time.perf_counter_ns();v=systems.verify(p,new,root(p),root(new));trials['independent_verify_ns'].append(time.perf_counter_ns()-t);need(v==r['check'],'VERIFY_DETERMINISM')
            t=time.perf_counter_ns();other=systems.oracle(p);trials['oracle_ns'].append(time.perf_counter_ns()-t);need(other==independent,'ORACLE_DETERMINISM')
        body={'scenario':p,'result':r,'research_oracle':independent,'gate_execution_root':gates[p['id']],'authority_effect':'NONE'};write(out/'cases'/f"{p['id']}.json",body);counts[c['status']]+=1;gate_counts[c['gate_verdict']]+=1
        case_records.append({'id':p['id'],'semantic_root':root(body),'status':c['status'],'gate':c['gate_verdict'],'proceed':c['proceed_standing'],'candidate':c['candidate'],'probes':c['probes'],'oracle_assignments':independent['assignments'],'oracle_feasible':independent['feasible_assignments'],'trials':trials,'medians_ns':{k:int(statistics.median(v)) for k,v in trials.items()}})
    report={'standing':'HOST_BOUNDED_SYSTEMS_ENGINEERING_INFORMATION_ONLY','authority_effect':'NONE','environment':{'python':sys.version,'platform':platform.platform(),'compiler':ver,'cgre_archive_sha256':pin['sha256'],'engine_sha256':ep,'packed_sha256':lp,'source_manifest_sha256':sha(ROOT/'SHA256SUMS')},'scenarios':len(ps),'status_counts':dict(counts),'gate_counts':dict(gate_counts),'total_oracle_assignments':sum(r['oracle_assignments'] for r in case_records),'complete_oracle_assignments':sum(r['oracle_assignments'] for r in case_records if r['status']!='HELD_SEARCH_BUDGET'),'graph_observation_root':root(obs),'graph_realizations':graphs,'graph_timing_trials_ns':times,'graph_frame_comparisons':len(ps)*len(ARMS)*5,'impact_witnesses':len(witnesses),'impact_counts':dict(Counter(w['witness']['kind'] for w in witnesses)),'impact_root':root(witnesses),'historical_policy_transfer':transfer['standing'],'native_gate_comparisons':len(gates),'gate_roots':gates,'investigation_root':root(inv),'records':case_records,'native_ctest':'PASS','scope':'SYNTHETIC_NOT_SITE_DATA','llm_trials':0}
    write(out/'report.json',report);write(out/'build-log.json',logs);print(json.dumps({k:v for k,v in report.items() if k not in ('records','graph_timing_trials_ns','gate_roots')},indent=2))
if __name__=='__main__':main()
