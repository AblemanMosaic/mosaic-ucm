#!/usr/bin/env python3
"""Passive K evidence check, independent of candidate generation and native RSC selection."""
import argparse,sys,json,collections
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mcct_common import read,need,sha,digest,ROOT,dump
from mcct_h.rsc import POLICIES
from mcct_i.lineage import region_rows
from mcct_j.wasm import regions
from mcct.model import root,canonical,evaluate
from mcct_g.lower import PROFILES
from mcct_e.proof import Z3
p=argparse.ArgumentParser();p.add_argument('evidence',type=Path);p.add_argument('--z3',type=Path);p.add_argument('--out',type=Path);a=p.parse_args();d=a.evidence;s=read(d/'summary.json');met=read(d/'direct-metrics.json');sel=read(d/'rsc-selections.json');cases=read(d/'cases.json');work={r['id']:r for r in read(d/'workloads.json')};proofs={r['id']:r for r in read(d/'proofs.json')};counts=collections.Counter();by={}
for n,cs in cases.items():
    g=work[n]['declaration']['graph'];need(not ({canonical(c['inputs']) for c in cs['training']}&{canonical(c['inputs']) for c in cs['heldout']}),'HELDOUT_LEAK')
    for c in cs['training']+cs['heldout']:need(evaluate(g,c['inputs'])==c['outcome'],'ORACLE');counts['oracle_cases']+=1
for profile in PROFILES:
    dd=d/'direct'/profile;obs,codes,und=region_rows(dd/'kernels.o');need(not und,'UNDEFINED');local=[r for r in met if r['target']==profile];need(set(codes)=={r['symbol'] for r in local},'REGION_COVERAGE')
    for r in local:
        code=codes[r['symbol']];need(digest(code)==r['code_sha256'] and len(code)==r['metrics']['BYTES'],'REGION_BYTES');need(r['train']['calls']==len(cases[r['workload']]['training']) and r['heldout']['calls']==len(cases[r['workload']]['heldout']),'CASE_COUNT');key=(r['workload'],profile,r['choice']);by[key]=r;counts['direct_regions']+=1
        if not r['choice'].startswith('original_'):
            name=r['choice'].rsplit('_',1)[0];pr=proofs[name];need(pr['eligible'] and pr['candidate_root']==r['graph_root'] and pr['query_sha256']==r['query_sha256'],'UNQUALIFIED_GRAPH')
    for policy in POLICIES:
        _,out,und=region_rows(dd/('selected-'+policy+'.o'));need(not und and set(out)=={'mcct_'+n for n in work},'SELECTED_CLOSURE')
        for row in [r for r in sel if r['target']==profile and r['policy']==policy]:
            n=row['workload'];rs=[r for r in local if r['workload']==n];expected=min(rs,key=lambda r:tuple(r['metrics'][k] for k in POLICIES[policy]));selected=row['selection']['selected'];need(selected==expected['choice'],'SELECTION_RANK');need(out['mcct_'+n]==codes[expected['symbol']],'SELECTED_BYTES');counts['rsc_selections']+=1
for name in ('gimple','llvm','wasm'):
    q=d/'conventional'/name;r=read(q/'compilation.json');p=q/('kernels.wasm' if name=='wasm' else 'kernels.o');need(sha(p)==r['artifact_sha256'],'CONVENTIONAL_ARTIFACT');actual=regions(p.read_bytes(),list(r['regions'])) if name=='wasm' else region_rows(p)[0]['regions'];need(actual==r['regions'],'CONVENTIONAL_REGION');need((q/'observed.jsonl').read_bytes()==(d/'conventional/expected.jsonl').read_bytes(),'CONVENTIONAL_WITNESS');counts['conventional_regions']+=len(actual)
for ident,r in proofs.items():
    q=d/'proposals'/ident/'query.smt2';need(sha(q)==r['query_sha256'],'QUERY_HASH');
    if a.z3:
        obs=Z3(a.z3).run(q.read_text()).strip();need(obs=='unsat' if r['proof_status'].startswith('UNSAT') else obs in ('unknown','sat'),'QUERY_DISPOSITION');counts['solver_replays']+=1
need(counts['direct_regions']==s['direct_regions'] and counts['rsc_selections']==s['rsc_selections'],'SUMMARY_COUNTS');need(sum(r['train']['calls']+r['heldout']['calls'] for r in met)==s['direct_executions'],'EXECUTION_COUNTS')
r={'status':'PASS','counts':dict(counts),'standing':'INFORMATION_ONLY','authority_effect':'NONE','nonclaim':'Passive check reranks recorded costs and checks region hashes; does not reexecute native or direct instructions.'};print(json.dumps(r,sort_keys=True));
if a.out:dump(a.out,r)
