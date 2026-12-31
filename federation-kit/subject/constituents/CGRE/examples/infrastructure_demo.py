"""Native CMBA qualification of persisted CGRE occurrences; optional exact wheel.
Outputs new deterministic bindings, not release authority. No input-selected code.
"""
import argparse,json,time
from pathlib import Path
from mosaic_cgre.infrastructure import prepare_binding,seal_binding,verify_binding,semantic_projection,verify_semantic_projection
from mosaic_cgre.runtime import lower,evaluate
from mosaic_cgre.model import compile_model,digest
from mosaic_cgre.verification import replay
ROOT=Path(__file__).resolve().parents[1]
def load(name):return json.loads((ROOT/name).read_text())
def pins(q,o):return {'request':q,'occurrence':o,'expected_root':q['expected_root'],'expected_request_root':digest(q),'expected_head':o['head'],'expected_occurrence_root':o['occurrence_root']}
def cases():
    m=load('examples/reflection.standalone.json');counter=load('examples/counter.standalone.json');out=[('reflection-model',{'kind':'model','subject':m}),('counter-model',{'kind':'model','subject':counter})]
    e=lower({'projection':compile_model(m),'guards':{}});out.append(('reflection-compilation',{'kind':'compilation','subject':e}))
    guarded=[]
    for bits in (8,128):
        q={'expression':'near_zero','request':{'kind':'sign','strategy':'interval','bits':8,'budget':bits},'sign':1};ee=lower({'projection':compile_model(m),'guards':{'adapt':q}});guarded.append(ee);out.append((f'guarded-compilation-{bits}',{'kind':'compilation','subject':ee}))
    verified=None
    for row in load('tests/fixtures/reference/occurrences.json'):
        v=pins(row['request'],row['occurrence']);out.append((row['case'],{'kind':'occurrence','subject':v}));
        if 'extra' in v['request']['executable']['instructions']:verified=v
    assert verified is not None
    out.append(('revision-proposal',{'kind':'constitutional-revision','subject':{'verified':verified,'proposed_ceiling':sorted(verified['request']['executable']['instructions'])}}))
    for kind,strategy,bits,expr in [('exact','field',8,'sqrt2'),('sign','interval',8,'near_zero'),('sign','interval',128,'near_zero'),('diagnostic','binary64',8,'sqrt2')]:
        q={'executable':e,'expected_root':e['executable_root'],'expression':expr,'request':{'kind':kind,'strategy':strategy,'bits':8,'budget':bits}};r=evaluate(q)['numeric_receipt'];out.append((f'numeric-{kind}-{strategy}-{bits}',{'kind':'mathematical-evidence','subject':dict(q,receipt=r,expected_receipt_root=r['receipt'])}))
    return out

def main():
    a=argparse.ArgumentParser();a.add_argument('--wheel',required=True,type=Path);a.add_argument('--output',type=Path);args=a.parse_args();rows=[];timings=[];all_cases=cases()
    for name,q in all_cases:
        t=time.perf_counter_ns();b=seal_binding(q,args.wheel);t1=time.perf_counter_ns();c=verify_binding({'source':q,'sealed':b,'expected_binding_root':b['native']['binding']['binding_root'],'expected_custody_root':b['custody_root']},args.wheel);t2=time.perf_counter_ns();rows.append({'case':name,'source':q,'sealed':b,'verification':c});timings.append({'case':name,'seal_ns':t1-t,'verify_ns':t2-t})
    lo,hi=[r['sealed'] for r in rows if r['case'].startswith('guarded-compilation')];x=lo['plan']['values'];y=hi['plan']['values'];changed=sorted(k for k in x if x[k]!=y[k]);assert 'model' not in changed and 'guards' in changed and 'executable' in changed
    semantic=[]
    for n in ('counter','reflection'):
        m=load('examples/'+n+'.standalone.json');p=semantic_projection(m);v=verify_semantic_projection({'model':m,'projection':p,'expected_root':p['projection_root']});semantic.append({'case':n,'projection':p,'verification':v})
    summary={'native_cmba_version':'0.1.0a7','binding_cases':len(rows),'profiles':sorted({r['source']['kind'] for r in rows}),'replayed_events':sum(len(r['source']['subject']['occurrence']['events']) for r in rows if r['source']['kind']=='occurrence'),'bound_dimensions':sum(len(r['sealed']['native']['binding']['body']['dimensions']) for r in rows),'native_reconstructions':len(rows),'changed_precision_dimensions':changed,'unchanged_precision_dimensions':sorted(set(x)-set(changed)),'numeric_standings':[r['sealed']['plan']['values']['source-standing'] for r in rows if r['source']['kind']=='mathematical-evidence'],'semantic_roundtrips':len(semantic),'authority_effect':'NONE'}
    if args.output:
        args.output.mkdir(parents=True,exist_ok=True)
        for n,v in [('bindings',rows),('semantic-projections',semantic),('summary',summary),('observed-timings',timings)]: (args.output/(n+'.json')).write_text(json.dumps(v,sort_keys=True,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(summary,sort_keys=True,indent=2))
if __name__=='__main__':main()
