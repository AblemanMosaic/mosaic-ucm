"""Declared source/target experiment for Batch B. Timings are local observations."""
import ctypes, hashlib, itertools, json, statistics, subprocess, time
from pathlib import Path
from .core import root,need,sha,validate,independent,check,canonical,features
from .fixtures import make
from .realizations import ARMS,run
from .experiment import measure,write,BASELINE
from .applicability import prepare_problem,prepare_policy,select_prepared,features_v2,key,PROFILE
from .llvm_subset import project,rewrite,verify_translation,byte_functions

SOURCE_CASES=[(24,'local',0),(24,'broad',1),(32,'local',1),(32,'broad',0)]
TARGET_CASES=[(72,'local',0,6),(72,'broad',1,6),(96,'local',1,6),(96,'broad',0,6),(112,'local',0,6),(112,'broad',1,6),(96,'none',0,6),(96,'intermediate',0,6),(32,'local',0,2),(160,'broad',0,6),(96,'local',0,12)]
HORIZONS=(1,4,16,64)
BYTE_SOURCE='''unsigned char xor_cancel(unsigned char x,unsigned char y) { unsigned char t=x^y; return (unsigned char)(t^y); }
unsigned char add_cancel(unsigned char x,unsigned char y) { unsigned char t=x+y; return (unsigned char)(t-y); }
unsigned char mask_merge(unsigned char x,unsigned char y) { return (unsigned char)((x&15)|(y&240)); }
unsigned char affine(unsigned char x) { unsigned char t=x*3; return (unsigned char)(t+7); }
unsigned char self_xor(unsigned char x) { return (unsigned char)(x^x); }
'''


def cfg_source(n,mode,v,revision):
    # Each authored block branches to a fixed next block and a modifiable
    # alternative. A direct exit is included. Source is compiled, never executed.
    lines=['unsigned int subject(unsigned int x) {','goto b0;']
    for i in range(n):
        # Baseline second successor stays within a small region; avoid duplicate target.
        group=i//8*8;alt=group+(i-group+3)%8
        if alt>=n:alt=(i+3)%n
        changed=revision>0 and (mode=='broad' or i==(revision*5+v)%n)
        if changed:alt=(i+9+revision+v)%n
        nxt=f'b{i+1}' if i+1<n else 'exit'
        lines += [f'b{i}:',f'  if (x & {1<<(i%8)}u) goto {nxt}; else goto b{alt};']
    lines += ['exit:','  return x;','}']
    return '\n'.join(lines)+'\n'


def source_graphs(work,clang,cmd):
    train=[];provs=[];d=work/'cfg';d.mkdir()
    for n,mode,v in SOURCE_CASES:
        prefix=f'clang-cfg-{n}-{mode}-{v}';modules=[];records=[]
        for i in range(7):
            c=d/f'{prefix}-{i}.c';ll=c.with_suffix('.ll');c.write_text(cfg_source(n,mode,v,i))
            cmd([clang,'-S','-emit-llvm','-O0','-fno-discard-value-names',c,'-o',ll]);modules.append(ll.read_text());records.append({'revision':i,'source_file':c.name,'source_sha256':sha(c),'llvm_file':ll.name,'llvm_sha256':sha(ll)})
        p=project({'id':prefix,'function':'subject','modules':modules});train.append(p['problem']);provs.append({'problem_root':p['problem_root'],'files':records,'projections':p['provenance']})
    return train,provs


def target_graphs():
    result=[]
    for n,mode,v,h in TARGET_CASES:
        q=make('system-dependencies',mode if mode in ('local','broad') else 'local',v,n,h)
        if mode in ('none','intermediate'):
            initial=set(map(tuple,q['revisions'][0]));r=[q['revisions'][0]]
            for j in range(h):
                e=set(initial)
                if mode=='intermediate':
                    # Exactly four distinct changed outgoing origins, unchanged across revisions.
                    for a in range(4):
                        t=(a+21+j)%n;pair=(a,t);e.symmetric_difference_update([pair])
                r.append([list(t) for t in sorted(e)])
            q=dict(q,id=f'component-{mode}-{v}-{n}-{h}',revisions=r)
        result.append(validate(q))
    return result


def fit_v2(records,motifs):
    need(records and all(r['domain']=='compiler-cfg' for r in records),'TRAINING_DOMAIN');table={}
    for k in sorted({r['feature_key_v2'] for r in records}):
        rows=[r for r in records if r['feature_key_v2']==k]
        scores={a:statistics.mean(r['median_ns'][a]/r['median_ns'][BASELINE] for r in rows) for a in ARMS}
        table[k]={'chosen':min(ARMS,key=lambda a:(scores[a],a)),'normalized_cost':scores,'source_roots':[r['problem_root'] for r in rows]}
    return {'schema':'mosaic.aclab.policy-candidate.v2','standing':'RESEARCH_CANDIDATE_NOT_ADMITTED','authority_effect':'NONE','training_root':root(records),'applicability_profile':PROFILE,'motifs':motifs,'feature_table':table}


def sample(fn,n=31):
    trials=[];res=None
    for _ in range(n):
        t=time.perf_counter_ns();res=fn();trials.append(time.perf_counter_ns()-t)
    return res,trials


def selection_measure(q,p):
    expected=root(q);pin=root(p)
    def cold():return select_prepared(prepare_problem(q,expected),prepare_policy(p,pin))
    # Hold policy ready for each fresh problem: separate policy and problem costs.
    pp,pt=sample(lambda:prepare_policy(p,pin));qp,qt=sample(lambda:prepare_problem(q,expected));c,ct=sample(cold)
    warm,wt=sample(lambda:select_prepared(qp,pp),101);need(c==warm,'PREPARED_SELECTION_MISMATCH')
    # Independent old feature counts, compare numeric features (not new bands).
    old=features(q);new=features_v2(q);need(all(old[k]==new[k] for k in ('vertices','updates','max_changed_sources')),'FEATURE_COUNT_MISMATCH')
    # Compare repeated *fresh* selection to repeated validation, not a result cache.
    repeats=[]
    for h in HORIZONS:
        def c_run():return [cold() for _ in range(h)]
        def p_run():
            a=prepare_problem(q,expected);b=prepare_policy(p,pin);return [select_prepared(a,b) for _ in range(h)]
        x,xt=sample(c_run,5);y,yt=sample(p_run,5);need(x==y==[c]*h,'REPEAT_SELECTION_MISMATCH')
        repeats.append({'horizon':h,'fresh_ns':xt,'prepared_ns':yt,'fresh_median_ns':statistics.median(xt),'prepared_median_ns':statistics.median(yt)})
    return c,{'cold_ns':ct,'problem_prepare_ns':qt,'policy_prepare_ns':pt,'warm_ns':wt,'repeats':repeats}


def compiler_trial(work,clang,cmd):
    d=work/'compiler';d.mkdir();c=d/'byte.c';c.write_text(BYTE_SOURCE);src=d/'original.ll';dst=d/'candidate.ll';opt=d/'clang-O2.ll'
    cmd([clang,'-S','-emit-llvm','-O0','-Xclang','-disable-O0-optnone','-fno-discard-value-names',c,'-o',src]);cmd([clang,'-S','-emit-llvm','-O2','-fno-discard-value-names',c,'-o',opt]);source=src.read_text()
    t=time.perf_counter_ns();r=rewrite(source);rewrite_ns=time.perf_counter_ns()-t;dst.write_text(r['candidate']);t=time.perf_counter_ns();v=verify_translation(source,r['candidate']);validation_ns=time.perf_counter_ns()-t
    paths={};build_ns={}
    for kind,inp in [('original',src),('candidate',dst),('clang-O2',opt)]:
        out=d/(kind+'.so');t=time.perf_counter_ns();cmd([clang,'-shared','-fPIC','-O0',inp,'-o',out]);build_ns[kind]=time.perf_counter_ns()-t;paths[kind]=out
    libs={k:ctypes.CDLL(str(path)) for k,path in paths.items()};checks=[];truth={r['function']:r for r in v['functions']}
    for name,(args,_) in byte_functions(source).items():
        funcs={k:getattr(lib,name) for k,lib in libs.items()}
        for f in funcs.values():f.argtypes=[ctypes.c_ubyte]*len(args);f.restype=ctypes.c_ubyte
        # Independent source-intent oracle for exactly the five authored functions.
        oracle={'xor_cancel':lambda x,y:x,'add_cancel':lambda x,y:x,'mask_merge':lambda x,y:(x&15)|(y&240),'affine':lambda x:(x*3+7)&255,'self_xor':lambda x:0}[name]
        digest=hashlib.sha256();vals=tuple(itertools.product(range(256),repeat=len(args)))
        t=time.perf_counter_ns()
        for inp in vals:
            expected=oracle(*inp);need(all(f(*inp)==expected for f in funcs.values()),'NATIVE_BYTE_MISMATCH');digest.update(bytes([expected]))
        oracle_check_ns=time.perf_counter_ns()-t;need(digest.hexdigest()==truth[name]['truth_table_sha256'],'BYTE_TRUTH_ROOT')
        times={k:[] for k in funcs}
        for i in range(5):
            order=list(funcs);order=order[i%3:]+order[:i%3]
            for k in order:
                f=funcs[k];t=time.perf_counter_ns();out=bytes(f(*inp) for inp in vals);elapsed=time.perf_counter_ns()-t;need(hashlib.sha256(out).hexdigest()==digest.hexdigest(),'BYTE_TIMED_RESULT');times[k].append(elapsed)
        checks.append({'function':name,'input_tuples':len(vals),'native_realizations':list(funcs),'native_checks':len(vals)*len(funcs),'source_oracle_ns':oracle_check_ns,'truth_table_sha256':digest.hexdigest(),'ffi_sweep_ns':times,'ffi_sweep_median_ns':{k:statistics.median(a) for k,a in times.items()}})
    # Count actual body instructions in standard Clang output (not in restricted checker grammar).
    from .llvm_subset import functions
    std={name:sum(bool(l.strip()) and not l.strip().startswith(';') and not l.split(';',1)[0].strip().endswith(':') for l in body.splitlines()) for name,(_,body,_,__) in functions(opt.read_text()).items()}
    return {'schema':'mosaic.aclab.compiler-experiment.v1','standing':'BOUNDED_TRANSLATION_CHECKED_INFORMATION_ONLY','authority_effect':'NONE','rewrite':{k:x for k,x in r.items() if k!='candidate'},'validation':v,'native_checks':checks,'clang_O2_body_instruction_counts':std,'rewrite_ns':rewrite_ns,'exhaustive_validation_ns':validation_ns,'build_ns':build_ns,'artifact_sha256':{p.name:sha(p) for p in [c,src,dst,opt,*paths.values()]},'limitations':['exhaustive finite byte input domain, not arbitrary LLVM','same module shell; pure isolated function body profile','Clang O2 is competent standard baseline','FFI sweep includes Python call overhead; not instruction-cycle benchmark']}


def exercise_b(out,work,packed,motifs,identity,clang,cmd):
    out.mkdir(parents=True,exist_ok=False);train,provs=source_graphs(work,clang,cmd);start=time.perf_counter_ns();records=[]
    for q in train:
        r=measure(q,packed);r['feature_key_v2']=key(features_v2(q));records.append(r)
    policy=fit_v2(records,motifs);write(out/'training.json',records);write(out/'policy.json',policy);training_ns=time.perf_counter_ns()-start
    # No target measurements before policy is written and selections frozen.
    targets=target_graphs();selections=[];recognition=[]
    for q in targets:
        s,m=selection_measure(q,policy);selections.append(s);recognition.append(m)
    write(out/'pre-target-selections.json',selections);write(out/'recognition.json',recognition)
    results=[]
    for q,s,m in zip(targets,selections,recognition):
        r=measure(q,packed);a=s['selected'];med=r['median_ns'];best=min(ARMS,key=lambda a:med[a]);r.update(selection=s,measured_best=best)
        if a:
            obs,_=run(q,a,packed);t=time.perf_counter_ns();verification=check(q,obs,root(q));verification_ns=time.perf_counter_ns()-t;need(verification['observation_root']==r['observation_root'],'SELECTED_REPLAY')
            r.update(selected_fresh_replay=verification,selected_verify_ns=verification_ns,selected_over_best=med[a]/med[best],native_full_over_selected=med[BASELINE]/med[a],cost_by_horizon=[{'horizon':h['horizon'],'selected_plus_recognition_ns':h['horizon']*med[a]+h['prepared_median_ns'],'native_full_ns':h['horizon']*med[BASELINE],'best_measured_ns':h['horizon']*med[best],'native_full_plus_same_oracle_ns':h['horizon']*(med[BASELINE]+verification_ns),'best_plus_same_oracle_ns':h['horizon']*(med[best]+verification_ns),'selected_plus_recognition_and_fresh_oracle_ns':h['horizon']*(med[a]+verification_ns)+h['prepared_median_ns']} for h in m['repeats']])
        results.append(r)
    write(out/'transfer.json',results);write(out/'fixtures.json',train+targets);write(out/'cfg-provenance.json',provs)
    compiler=compiler_trial(work,clang,cmd);write(out/'compiler.json',compiler)
    report={'schema':'mosaic.aclab.batch-b-report.v1','standing':'HOST_BOUNDED_RESEARCH_INFORMATION_ONLY','authority_effect':'NONE','source_fixtures':len(train),'transfer_fixtures':len(targets),'actual_clang_modules':sum(len(p['files']) for p in provs),'full_trace_comparisons':(len(train)+len(targets))*len(ARMS)*5,'matched_targets':sum(s['selected'] is not None for s in selections),'held_targets':sum(s['selected'] is None for s in selections),'training_ns':training_ns,'policy_root':root(policy),'selections_root':root(selections),'translation_input_tuples':sum(r['input_tuples'] for r in compiler['validation']['functions']),'native_function_checks':sum(r['native_checks'] for r in compiler['native_checks']),'environment':identity,'limitations':['generated C CFGs projected from actual Clang IR, not industrial corpus','synthetic target dependency fixtures','single host; FFI overhead included','policy remains candidate; Atlas motif mapping authored','no canonical CEIR, receiver or production admission']}
    write(out/'report.json',report);return report
