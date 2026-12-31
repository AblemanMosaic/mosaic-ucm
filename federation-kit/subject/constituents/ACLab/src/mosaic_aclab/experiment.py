"""Predeclared source/transfer split. No target timings used to fit the policy."""
import platform, sys, statistics, time, json
from pathlib import Path
from .core import root,check,independent,features,feature_key,need,query,verify_query,sha,canonical
from .realizations import ARMS,run
from .fixtures import training,transfer
TRIALS=5
BASELINE='CGRE_NATIVE_FULL'

def write(path,data):
    path.write_bytes(canonical(data)+b'\n')

def measure(q,packed):
    t=time.perf_counter_ns();expected=independent(q);expected_root=root(expected);oracle_ns=time.perf_counter_ns()-t
    rows={a:[] for a in ARMS};physical={}
    for j in range(TRIALS):
        order=ARMS[j%len(ARMS):]+ARMS[:j%len(ARMS)]
        for a in order:
            t=time.perf_counter_ns();obs,work=run(q,a,packed);middle=time.perf_counter_ns();need(obs==expected,'CROSS_REALIZATION_MISMATCH');end=time.perf_counter_ns()
            rows[a].append({'realization_ns':middle-t,'expected_comparison_ns':end-middle,'total_ns':end-t})
            if a in physical:need(physical[a]==work,'WORK_CHANGED')
            physical[a]=work
    return {'id':q['id'],'domain':q['domain'],'problem_root':root(q),'observation_root':expected_root,'features':features(q),'feature_key':feature_key(q),'independent_oracle_ns':oracle_ns,'trials':rows,'physical_rows':physical,'median_ns':{a:statistics.median(x['total_ns'] for x in r) for a,r in rows.items()}}

def fit(records,motifs):
    need(records and all(x['domain']=='compiler-cfg' for x in records),'TRAINING_DOMAIN')
    table={}
    for k in sorted({x['feature_key'] for x in records}):
        cells=[x for x in records if x['feature_key']==k]
        # Equal weighting across source fixture IDs, normalized to their native-full cost.
        scores={a:statistics.mean(x['median_ns'][a]/x['median_ns'][BASELINE] for x in cells) for a in ARMS}
        best=min(ARMS,key=lambda a:(scores[a],a))
        table[k]={'chosen':best,'source_ids':[x['id'] for x in cells],'normalized_cost':scores,'source_roots':[x['problem_root'] for x in cells]}
    return {'schema':'mosaic.aclab.policy-candidate.v1','standing':'RESEARCH_CANDIDATE_NOT_ADMITTED','training_domain':'compiler-cfg','training_root':root(records),'feature_table':table,'motifs':motifs,'authority_effect':'NONE'}

def select(q,policy):
    k=feature_key(q);cell=policy['feature_table'].get(k)
    return {'schema':'mosaic.aclab.selection.v1','problem_root':root(q),'policy_root':root(policy),'feature_key':k,'selected':cell['chosen'] if cell else None,'standing':'RESEARCH_SELECTION' if cell else 'HELD_NO_MATCHED_SOURCE_CLASS','authority_effect':'NONE'}

def exercise(out,packed,motifs,identity):
    from mosaic_cgre.api import invoke
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    train=training();train_records=[];training_started=time.perf_counter_ns()
    for q in train:
        train_records.append(measure(q,packed))
    write(out/'training.json',train_records)
    policy=fit(train_records,motifs);write(out/'policy.json',policy);training_wall_ns=time.perf_counter_ns()-training_started
    # The policy is written before constructing or running the transfer fixtures.
    target=transfer();selections=[];selection_times=[]
    for q in target:
        t=time.perf_counter_ns();selections.append(select(q,policy));selection_times.append(time.perf_counter_ns()-t)
    write(out/'pre-target-selections.json',selections)
    results=[];api_count=0;witnesses=[]
    for q,selection,selection_ns in zip(target,selections,selection_times):
        a=selection['selected'];replay=None
        if a is not None:
            t=time.perf_counter_ns();obs,work=run(q,a,packed);mid=time.perf_counter_ns();v=check(q,obs,root(q));end=time.perf_counter_ns();replay={'realization_ns':mid-t,'fresh_oracle_verification_ns':end-mid,'observation_root':v['observation_root']}
        m=measure(q,packed);med=m['median_ns'];best=min(ARMS,key=lambda x:med[x]);row=dict(m,selection=selection,selection_ns=selection_ns,selected_fresh_replay=replay,measured_best=best)
        if a is not None:
            row.update(selected_over_best=med[a]/med[best],native_full_over_selected=med[BASELINE]/med[a],negative_transfer=med[a]>med[BASELINE],native_full_over_selected_with_recognition=med[BASELINE]/(med[a]+selection_ns))
        results.append(row)
        # All target revisions independently checked via the public CGRE API, with full rows and affected roster.
        expected=independent(q)
        for i in range(1,len(q['revisions'])):
            r=invoke('reachability-patch',{'vertices':len(q['vertices']),'before':q['revisions'][i-1],'after':q['revisions'][i]})
            need(r['standing']=='PASS' and r['authority_effect']=='NONE','CGRE_REFERENCE_API')
            v=r['result'];need(v['before_open_sets']==expected['frames'][i-1]['rows'] and v['after_open_sets']==expected['frames'][i]['rows'] and v['recomputed']==expected['frames'][i]['affected'],'CGRE_REFERENCE_MISMATCH');api_count+=1
        # Select a deterministic reachable and unreachable query if available, plus reflexive query.
        last=len(q['revisions'])-1;rows=expected['frames'][last]['rows'];n=len(rows);pairs=[(0,0)]
        for condition in (True,False):
            hit=next(((s,t) for s in range(n) for t in range(n) if s!=t and ((t in rows[s])==condition)),None)
            if hit:pairs.append(hit)
        for s,t in pairs:
            w=query(q,last,s,t);v=verify_query(q,w,root(q),root(w));need((w['kind']=='PATH')==(t in rows[s]),'QUERY_CORRESPONDENCE');witnesses.append({'id':q['id'],'witness':w,'check':v})
    write(out/'transfer.json',results);write(out/'fixtures.json',train+target);write(out/'agent-witnesses.json',witnesses)
    # All frames across all arms in every trial were compared against complete BFS observations.
    report={'schema':'mosaic.aclab.experiment-report.v1','standing':'BOUNDED_RESEARCH_INFORMATION_ONLY','authority_effect':'NONE','train_fixtures':len(train),'target_fixtures':len(target),'matched_targets':sum(s['selected'] is not None for s in selections),'held_targets':sum(s['selected'] is None for s in selections),'full_trace_comparisons':(len(train)+len(target))*len(ARMS)*TRIALS,'public_cgre_patch_checks':api_count,'agent_witness_checks':len(witnesses),'training_wall_ns':training_wall_ns,'fresh_selected_replays':sum(s['selected'] is not None for s in selections),'policy_root':root(policy),'selections_root':root(selections),'environment':identity,'limitations':['synthetic graphs, not production CFG or system models','in-process warmed library binding; pin verification and load measured separately','fresh complete BFS oracle cost separate; all arms compared against same oracle','no current-use authority or compiler code transformation','not independent external acceptance']}
    write(out/'report.json',report);return report
