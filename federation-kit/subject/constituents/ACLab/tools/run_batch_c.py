#!/usr/bin/env python3
"""Reproduce Batch C from the exact CGRE archive. No LLM inference or network."""
import argparse, json, platform, statistics, subprocess, sys, time, zipfile
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from mosaic_aclab.core import canonical, root, sha, need, strict_json
from mosaic_aclab import reasoning as r
from mosaic_aclab.reason_fixtures import fixtures
from mosaic_aclab.reason_experiment import ARMS, finite_oracle, conventional, payloads, score, scripted, schedule


def write(p,x):p.write_bytes(canonical(x)+b'\n')


def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--cgre-zip',required=True,type=Path);a.add_argument('--work',required=True,type=Path);a.add_argument('--output',required=True,type=Path);a.add_argument('--cc',choices=('gcc','clang'),default='gcc');o=a.parse_args()
    w=o.work.resolve();out=o.output.resolve();need(all(x!=ROOT and ROOT not in x.parents for x in (w,out)),'OUTPUT_INSIDE_SOURCE');need(w!=out and w not in out.parents and out not in w.parents,'OUTPUT_WORK_OVERLAP');need(not w.exists() and not out.exists(),'OUTPUT_EXISTS');w.mkdir(parents=True);out.mkdir(parents=True);logs=[]
    def cmd(args):
        z=subprocess.run([str(x) for x in args],capture_output=True,text=True,check=True,timeout=120);logs.append({'argv':[str(x) for x in args],'stdout':z.stdout,'stderr':z.stderr});return z.stdout
    pin=json.loads((ROOT/'src/mosaic_aclab/pins.json').read_text())['cgre'];need(sha(o.cgre_zip)==pin['sha256'],'CGRE_ARCHIVE_PIN');cmd([sys.executable,'-B',ROOT/'VERIFY.py']);zipfile.ZipFile(o.cgre_zip).extractall(w);cg=w/pin['directory'];cmd([sys.executable,'-B',cg/'VERIFY.py']);sys.path.insert(0,str(cg/'src'));b=w/'build';ver=cmd([o.cc,'--version']).splitlines()[0];cmd(['cmake','-S',cg,'-B',b,'-DCMAKE_BUILD_TYPE=Release','-DCMAKE_C_COMPILER='+o.cc]);cmd(['cmake','--build',b,'--parallel','2']);cmd(['ctest','--test-dir',b,'--output-on-failure']);engine=b/'native/engine/cg4';ep=sha(engine)
    cases=fixtures();records=[];roots={};counts=Counter();controls={arm:Counter() for arm in ARMS};plan_count=0;plan_standings=Counter();timings=[];prompt_sizes={arm:[] for arm in ARMS};(out/'cases').mkdir()
    for p in cases:
        h=root(p);c=r.solve(p,h);ch=root(c);check=r.verify(p,c,h,ch);oracle=finite_oracle(p);base=conventional(p)
        need(base['answers']==c['answers'] and base['scans']==c['scans'] and base['complete']==c['complete'],'CONVENTIONAL_CORRESPONDENCE')
        need(set(c['known'])<=set(oracle['known']) and (not c['complete'] or c['known']==oracle['known'] and c['answers']==oracle['answers']),'FINITE_ORACLE_CORRESPONDENCE')
        py=r.execute(p,c,h,ch);native=r.execute(p,c,h,ch,binary=engine,binary_sha256=ep);need(py==native,'NATIVE_EXECUTION_CORRESPONDENCE')
        # Deterministic bounded dialogue: checked claims only after verification.
        commands=[{'op':'derive'},{'op':'verify'}]+[{'op':'ask','query':q} for q in p['queries']];session=r.session(p,h,commands,len(commands));need(session['checked']==check and [x['result']['answer'] for x in session['events'][2:]]==[c['answers'][q] for q in p['queries']],'SESSION_CORRESPONDENCE');need(r.session(p,h,commands,len(commands)-1)['standing']=='HELD_CALL_BUDGET','SESSION_LIMIT')
        plans=[]
        # Fixed plan sub-court covers every signed query in three cases per domain.
        if p['id'].endswith(('_conjunctive','_explicit_negative','_conflict')):
            for q in p['queries']:
                for literal in (q,'!'+q):
                    a=r.plan_literal(p,h,literal);n=r.plan_literal(p,h,literal,binary=engine,binary_sha256=ep);need(a==n,'NATIVE_PLAN_CORRESPONDENCE');st=n['plan']['standing'];need((literal in oracle['known'] and st=='GOAL_FOUND') or (literal not in oracle['known'] and st=='NO_PATH_IN_DECLARED_GRAPH' and n['plan']['complete']),'PLAN_ORACLE_CORRESPONDENCE');plans.append(n);plan_count+=1;plan_standings[st]+=1
        body={'problem':p,'certificate':c,'check':check,'oracle':oracle,'conventional':base,'execution':native,'session':session,'plans':plans,'authority_effect':'NONE'};write(out/'cases'/f"{p['id']}.json",body);roots[p['id']]=root(body);counts.update(c['answers'].values());records.append({'case':p['id'],'root':roots[p['id']],'complete':c['complete'],'scans':c['scans'],'valuations':oracle['valuations'],'events':len(native['occurrence']['events']),'queries':len(p['queries'])})
        inputs,_=payloads(p)
        for arm in ARMS:
            raw=scripted(p,arm,inputs[arm]);s=score(p,arm,raw);controls[arm].update({k:int(s[k]) for k in ('format_valid','correct','queries','unsupported_definitive','reference_correct','all_correct')});controls[arm]['trials']+=1
        ts={k:[] for k in ('conventional_ns','producer_ns','checker_ns')}
        for _ in range(7):
            _,t=payloads(p);ts['conventional_ns'].append(t['B_CONVENTIONAL_TOOL']['tool_ns']);ts['producer_ns'].append(t['C_VERIFIED_TOOL']['tool_ns']);ts['checker_ns'].append(t['C_VERIFIED_TOOL']['verify_ns'])
        timings.append({'case':p['id'],'samples':ts,'medians':{k:int(statistics.median(v)) for k,v in ts.items()}})
    sched=schedule(cases);need(len(sched)==3*len(cases),'MODEL_SCHEDULE_DENOMINATOR');write(out/'model-dry-schedule.json',{'mode':'DRY_RUN_NO_INFERENCE','schedule':sched,'authority_effect':'NONE'})
    for t in sched:prompt_sizes[t['arm']].append(sum(len(m['content'].encode('utf8')) for m in t['messages']))
    report={'standing':'HOST_BOUNDED_REASONING_INFORMATION_ONLY','authority_effect':'NONE','environment':{'python':sys.version,'platform':platform.platform(),'compiler':ver,'cgre_archive_sha256':pin['sha256'],'native_binary_sha256':ep,'source_manifest_sha256':sha(ROOT/'SHA256SUMS')},'cases':len(cases),'queries':sum(x['queries'] for x in records),'complete_cases':sum(x['complete'] for x in records),'valuations':sum(x['valuations'] for x in records),'proof_events':sum(x['events'] for x in records),'scan_work':sum(x['scans'] for x in records),'verdicts':dict(counts),'plans':plan_count,'plan_standings':dict(plan_standings),'semantic_roots':roots,'controls':{k:dict(v) for k,v in controls.items()},'control_kind':'SCRIPTED_PIPELINE_CONTROLS_NOT_LLM','actual_model_trials':0,'model_trials_scheduled':len(sched),'prompt_bytes_median':{k:int(statistics.median(v)) for k,v in prompt_sizes.items()},'records':records,'tool_medians_ns':{k:int(statistics.median(t['medians'][k] for t in timings)) for k in timings[0]['medians']},'native_ctest':'PASS','notes':['Model tokens and model latency NOT_RUN; prompt bytes are not tokens.','Synthetic repeated logical shapes across four label domains, not independent real-world tasks.','Native CGRE planning has a separate budget; it cannot override held scan-bound conclusions.']}
    write(out/'report.json',report);write(out/'timing-trials.json',timings);write(out/'build-log.json',logs);print(json.dumps({k:v for k,v in report.items() if k not in ('semantic_roots','records')},indent=2))
if __name__=='__main__':main()
