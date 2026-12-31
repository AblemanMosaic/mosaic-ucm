#!/usr/bin/env python3
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
d=json.loads((ROOT/'witnesses/SRC34_MUTATION_RESULTS.json').read_text(encoding='utf-8'))
results=[{'case_id':x['case_id'],'status':x['status'],'observed':x['observed']} for x in d['cases']]
out={'schema':'goorrt.src34.mutation_court_result.v0.1','status':'PASS' if all(x['status']=='PASS' for x in results) else 'FAIL','case_count':len(results),'pass_count':sum(x['status']=='PASS' for x in results),'results':results}
print(json.dumps(out,indent=2,sort_keys=True)); raise SystemExit(0 if out['status']=='PASS' else 1)
