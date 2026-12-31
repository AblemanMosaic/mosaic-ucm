#!/usr/bin/env python3
"""Summarize explicitly recorded provider trials; missing cells are not passes."""
import argparse,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from mosaic_aclab.core import strict_json,root,need,canonical
from mosaic_aclab.reason_experiment import ARMS,score,messages,payloads
from mosaic_aclab.reason_fixtures import fixtures

def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('directory',type=Path);a.add_argument('--manifest-root',required=True);o=a.parse_args();p=o.directory
    m=strict_json((p/'manifest.json').read_bytes());need(root(m)==o.manifest_root,'MANIFEST_PIN');need(m['mode']=='LOCAL_OLLAMA_OPERATOR_RUN','NOT_MODEL_RUN')
    cases={f['id']:f for f in fixtures()};s={r['trial_id']:r for r in m['schedule']};need(len(s)==len(m['schedule']),'DUPLICATE_TRIAL_ID');rs={}
    if (p/'trials.jsonl').exists():
        for line in (p/'trials.jsonl').read_bytes().splitlines():
            r=strict_json(line);tid=r['trial_id'];need(tid in s and tid not in rs,'TRIAL_ID');t=s[tid];need(all(r[k]==t[k] for k in ('case','arm','replicate')),'TRIAL_BINDING');rs[tid]=r
    out={}
    for arm in ARMS:
        trials=[t for t in s.values() if t['arm']==arm];stats={'scheduled':len(trials),'recorded':0,'failed':0,'missing':0,'format_valid':0,'queries_scheduled':0,'correct':0,'all_correct':0,'unsupported_definitive':0,'reference_correct':0,'prompt_tokens_observed':0,'completion_tokens_observed':0,'token_cells_complete':0,'elapsed_ns_recorded':0,'tool_ns_scheduled':0,'verify_ns_scheduled':0}
        for t in trials:
            case=cases[t['case']];stats['queries_scheduled']+=len(case['queries']);stats['tool_ns_scheduled']+=t['preparation']['tool_ns'];stats['verify_ns_scheduled']+=t['preparation']['verify_ns']
            need(root(case)==t['problem_root'],'PROBLEM_PIN');need(root({k:t[k] for k in ('case','problem_root','arm','replicate','seed','max_tokens','messages')})==t['trial_id'],'TRIAL_ROOT');inputs,_=payloads(case);need(t['messages']==messages(case,inputs[arm]),'PROMPT_CORRESPONDENCE')
            r=rs.get(t['trial_id']);
            if r is None:stats['missing']+=1;continue
            if r['standing']!='RECORDED':stats['failed']+=1;continue
            need(r['request']['messages']==t['messages'] and r['request']['model']==m['model_requested'] and r['request']['options']=={'temperature':0,'seed':t['seed'],'num_predict':t['max_tokens'],'num_ctx':m['context']},'MODEL_REQUEST_BINDING')
            check=score(case,arm,r['response']['message']['content']);need(check==r['score'],'SCORE_CORRESPONDENCE');stats['recorded']+=1
            for k in ('format_valid','correct','all_correct','unsupported_definitive','reference_correct'):stats[k]+=int(check[k])
            for k,v in [('prompt_tokens_observed',r.get('prompt_tokens')),('completion_tokens_observed',r.get('completion_tokens'))]:
                if type(v) is int and v>=0:stats[k]+=v
            if all(type(r.get(k)) is int and r[k]>=0 for k in ('prompt_tokens','completion_tokens')):stats['token_cells_complete']+=1
            stats['elapsed_ns_recorded']+=r['elapsed_ns']
        out[arm]=stats
    print(canonical({'schema':'mosaic.aclab.agent-experiment-summary.v1','manifest_root':o.manifest_root,'standing':'LOCAL_OBSERVED_NOT_INDEPENDENTLY_ATTESTED','arms':out,'authority_effect':'NONE'}).decode())
if __name__=='__main__':main()
