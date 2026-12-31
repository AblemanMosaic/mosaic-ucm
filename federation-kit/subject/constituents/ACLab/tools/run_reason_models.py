#!/usr/bin/env python3
"""Operator-triggered local Ollama experiment. No network calls on import.
No cloud, no auto-download, no hidden retries, no untrusted model tool execution.
"""
import argparse, http.client, json, time, sys, os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from mosaic_aclab.core import canonical,root,strict_json,need
from mosaic_aclab.reason_experiment import schedule,score
from mosaic_aclab.reason_fixtures import fixtures


def request(model,trial,port,timeout,context):
    # Explicit loopback only; http.client does not honor HTTP proxy variables.
    p={'model':model,'messages':trial['messages'],'stream':False,'format':'json',
       'options':{'temperature':0,'seed':trial['seed'],'num_predict':trial['max_tokens'],'num_ctx':context}}
    conn=http.client.HTTPConnection('127.0.0.1',port,timeout=timeout)
    try:
        t=time.perf_counter_ns();conn.request('POST','/api/chat',body=canonical(p),headers={'Content-Type':'application/json'});resp=conn.getresponse();data=resp.read(4*1024*1024+1);elapsed=time.perf_counter_ns()-t
        need(resp.status==200 and len(data)<=4*1024*1024,'LOCAL_MODEL_HTTP_OR_SIZE');r=strict_json(data.decode('utf8'))
        need(type(r) is dict and r.get('done') is True and type(r.get('message',{}).get('content')) is str,'LOCAL_MODEL_RESPONSE')
        return {'request':p,'response':r,'elapsed_ns':elapsed,'prompt_tokens':r.get('prompt_eval_count'),'completion_tokens':r.get('eval_count'),'done_reason':r.get('done_reason')}
    finally:conn.close()


def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--model',required=True);a.add_argument('--port',type=int,default=11434);a.add_argument('--timeout',type=int,default=120);a.add_argument('--context',type=int,default=8192);a.add_argument('--output',type=Path,required=True);a.add_argument('--replicates',type=int,default=1);a.add_argument('--max-tokens',type=int,default=384);a.add_argument('--seed',type=int,default=20261125);a.add_argument('--dry-run',action='store_true');o=a.parse_args()
    need(1<=o.port<=65535 and 1<=o.timeout<=600 and 2048<=o.context<=32768,'LOCAL_MODEL_CONFIG');need(0<len(o.model)<=128,'MODEL_NAME')
    src=Path(__file__).resolve().parents[1];out=o.output.resolve();need(out!=src and src not in out.parents,'EVIDENCE_OUTSIDE_SOURCE');out.mkdir(parents=True,exist_ok=False)
    cases=fixtures();rows=schedule(cases,o.replicates,o.seed,o.max_tokens);by={p['id']:p for p in cases}
    manifest={'schema':'mosaic.aclab.agent-experiment.v1','model_requested':o.model,'mode':'DRY_RUN' if o.dry_run else 'LOCAL_OLLAMA_OPERATOR_RUN','context':o.context,'schedule':rows,'authority_effect':'NONE'}
    (out/'manifest.json').write_bytes(canonical(manifest)+b'\n');print(f'{len(rows)} scheduled trials; manifest sha256 {root(manifest)}')
    if o.dry_run:return
    # No failure-dependent retries or substituted outputs. Append one record per
    # attempted cell; interruption leaves an explicitly incomplete denominator.
    for trial in rows:
        record={'trial_id':trial['trial_id'],'case':trial['case'],'arm':trial['arm'],'replicate':trial['replicate'],'authority_effect':'NONE'}
        try:
            result=request(o.model,trial,o.port,o.timeout,o.context);record.update(result);record['score']=score(by[trial['case']],trial['arm'],result['response']['message']['content']);record['standing']='RECORDED'
        except (OSError,ValueError,TypeError,KeyError,http.client.HTTPException) as exc:record.update(standing='FAILED',error=type(exc).__name__+': '+str(exc)[:160])
        with (out/'trials.jsonl').open('ab') as f:f.write(canonical(record)+b'\n');f.flush();os.fsync(f.fileno())
        print(trial['case'],trial['arm'],record['standing'],flush=True)

if __name__=='__main__':main()
