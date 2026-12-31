"""Batch E: bounded cross-track integration; no new effects or receiver authority."""
from collections import deque
from .core import canonical, root, need, validate, independent, query, verify_query, check
from . import systems, reasoning, llvm_subset
import hashlib


def invalidation_profile(p,expected):
    """Reverse traversal from changed origins. No closure or timing used.
    Old-graph ancestors are the conservative affected roster, not necessarily
    rows whose reachability changes. Frame zero is initial preparation.
    """
    validate(p);need(root(p)==expected,'GRAPH_PIN');n=len(p['vertices']);frames=[]
    for before,after in zip(p['revisions'],p['revisions'][1:]):
        changed=sorted({a for a,b in set(map(tuple,before))^set(map(tuple,after))})
        reverse=[[] for _ in range(n)]
        for a,b in before:reverse[b].append(a)
        seen=set(changed);todo=deque(changed)
        while todo:
            for a in reverse[todo.popleft()]:
                if a not in seen:seen.add(a);todo.append(a)
        frames.append({'changed_origins':changed,'affected_origins':sorted(seen)})
    return {'schema':'mosaic.aclab.invalidation-profile.v1','problem_root':expected,'vertices':n,'frames':frames,
            'full_rows':n*len(p['revisions']),'selective_rows':n+sum(len(f['affected_origins']) for f in frames),
            'standing':'STRUCTURAL_WORK_ESTIMATE_NOT_ELAPSED_PREFERENCE','authority_effect':'NONE'}


def milp(p,expected):
    """Conventional time-indexed binary MILP, optional SciPy/HiGHS dependency.
    Each start variable is one-hot. Separate sequential objectives avoid large
    coefficient scalarization. Solver claims do not certify exact optimality.
    A caller can compare candidate with the independent finite oracle.
    """
    systems.bind(p,expected)
    import numpy as np
    import scipy
    from scipy.optimize import milp as solve, Bounds, LinearConstraint
    from scipy.sparse import coo_matrix
    ts=p['tasks'];ds=[list(d) for d in systems.domains(p)];h=p['horizon']
    def result(status, candidate, phases):
        return {'schema':'mosaic.aclab.milp-comparison.v1','problem_root':expected,'status':status,'candidate':candidate,'phases':phases,'scipy_version':scipy.__version__,'authority_effect':'NONE','standing':'CONVENTIONAL_BASELINE_NOT_EXACT_CERTIFICATE'}
    if any(not d for d in ds):return result('EMPTY_START_DOMAIN',None,[])
    ix=[{s:i for i,s in enumerate(d,offset)} for offset,d in zip(np.cumsum([0]+[len(d) for d in ds[:-1]]),ds)]
    z=sum(len(d) for d in ds);nv=z+1;rows=[];lo=[];hi=[]
    def add(coeff,l,u):rows.append({int(k):v for k,v in coeff.items() if v});lo.append(l);hi.append(u)
    starts=[];cost={}
    for t,m in zip(ts,ix):
        add({j:1 for j in m.values()},1,1);starts.append({j:s for s,j in m.items()})
        add({**{j:s+t['duration'] for s,j in m.items()},z:-1},-np.inf,0)
        for s,j in m.items():cost[j]=sum(v*p['resources'][r]['rate'][k] for r,v in t['demand'].items() for k in range(s,s+t['duration']))
    ids={t['id']:i for i,t in enumerate(ts)}
    for a,b in p['dependencies']:
        i,j=ids[a],ids[b]
        if i==j:return result('SELF_PRECEDENCE_INFEASIBLE',None,[])
        add({**starts[i],**{k:-v for k,v in starts[j].items()}},-np.inf,-ts[i]['duration'])
    for r,cal in p['resources'].items():
        for k in range(h):
            add({j:t['demand'].get(r,0) for t,m in zip(ts,ix) for s,j in m.items() if s<=k<s+t['duration']},-np.inf,cal['capacity'][k])
    phases=[];chosen=None
    for label,obj in [('makespan',{z:1}),('variable_cost',cost)]+[(f'start_{t["id"]}',s) for t,s in zip(ts,starts)]:
        rr=[];cc=[];vv=[]
        for i,row in enumerate(rows):
            for j,v in row.items():rr.append(i);cc.append(j);vv.append(v)
        mat=coo_matrix((vv,(rr,cc)),shape=(len(rows),nv)).tocsc()
        c=np.zeros(nv)
        for j,v in obj.items():c[j]=v
        ans=solve(c,integrality=np.ones(nv),bounds=Bounds(np.zeros(nv),np.array([1]*z+[h])),constraints=LinearConstraint(mat,lo,hi),options={'time_limit':10.0,'mip_rel_gap':0.0})
        phases.append({'objective':label,'solver_status':int(ans.status)})
        if ans.status==2 and len(phases)==1:return result('SOLVER_INFEASIBLE',None,phases)
        if ans.status!=0 or ans.x is None:return result('SOLVER_HELD',None,phases)
        x=np.rint(ans.x).astype(int);need(float(np.max(np.abs(ans.x-x)))<1e-5,'MILP_NONINTEGER_RESULT')
        need(all(all(x[j] in (0,1) for j in m.values()) and sum(int(x[j]) for j in m.values())==1 for m in ix),'MILP_ONE_HOT')
        chosen=[next(s for s,j in m.items() if x[j]==1) for m in ix]
        cand=systems.evaluate(p,chosen);need(cand is not None,'MILP_CANDIDATE_INVALID')
        need(int(x[z])>=cand['makespan'],'MILP_MAKESPAN')
        value=sum(v*int(x[j]) for j,v in obj.items());need(abs(float(ans.fun)-value)<1e-4,'MILP_OBJECTIVE_READBACK')
        phases[-1]['integer_objective']=value;add(obj,value,value)
    return result('SOLVER_OPTIMAL',systems.evaluate(p,chosen),phases)


def integrated_review(ps,expected_roots,source,source_sha256):
    """One declared workflow: exact schedule, dependency witness, verified byte
    helper and signed review eligibility. A review candidate is not permission.
    LLVM text is interpreted; it is not compiled or loaded by this operation.
    """
    need(type(source)is str and len(source)<=65536 and hashlib.sha256(source.encode()).hexdigest()==source_sha256,'HELPER_PIN')
    parsed=llvm_subset.byte_functions(source);need(set(parsed)=={'review_mask'} and len(parsed['review_mask'][0])==2,'HELPER_PROFILE')
    # Independent functional specification, not just source/candidate equivalence.
    for a in range(256):
        for b in range(256):need(llvm_subset.execute_byte(parsed['review_mask'],(a,b))==((a&1)&(b&1)),'HELPER_SPEC')
    rewrite=llvm_subset.rewrite(source);translation=llvm_subset.verify_translation(source,rewrite['candidate']);cp=llvm_subset.byte_functions(rewrite['candidate'])['review_mask']
    inv=systems.investigate(ps,expected_roots);g=inv['dependency_graph'];gh=root(g);profile=invalidation_profile(g,gh)
    need([x['affected_origins'] for x in profile['frames']]==[f['affected'] for f in inv['dependency_observation']['frames'][1:]],'INVALIDATION_CORRESPONDENCE')
    cases=[]
    for i,(p,r) in enumerate(zip(ps,inv['results'])):
        c=r['certificate'];gate=c['gate_verdict'];optimal=c['status']=='OPTIMAL_IN_DECLARED_MODEL'
        mask=llvm_subset.execute_byte(cp,(int(optimal),int(gate=='SUPPORTED')))
        # Fixed query on first and last tasks, including one-node scenarios.
        w=query(g,i,0,len(g['vertices'])-1);wc=verify_query(g,w,gh,root(w))
        facts=['dependency_checked','helper_checked']
        if optimal:facts.append('schedule_optimal')
        elif c['status']=='INFEASIBLE_IN_DECLARED_MODEL':facts.append('!schedule_optimal')
        if gate=='SUPPORTED':facts.append('gate_supported')
        elif gate=='REFUTED':facts.append('!gate_supported')
        if mask:facts.append('mask_support')
        # Conflicted, unknown and incomplete gates do not grant exclusive support.
        # Preserve full signed gate certificate in the source investigation.
        rp={'schema':reasoning.PROFILE,'id':'review_'+str(i),'atoms':['dependency_checked','gate_supported','helper_checked','mask_support','review_candidate','schedule_optimal'],'facts':sorted(facts),'rules':[{'id':'r1','if':['dependency_checked','gate_supported','helper_checked','mask_support','schedule_optimal'],'then':'review_candidate'},{'id':'r2','if':['!schedule_optimal'],'then':'!review_candidate'},{'id':'r3','if':['!gate_supported'],'then':'!review_candidate'}],'queries':['review_candidate'],'max_scans':16,'scope':'DECLARED_SIGNED_HORN_ONLY'}
        rh=root(rp);rc=reasoning.solve(rp,rh);rv=reasoning.verify(rp,rc,rh,root(rc));answer=rc['answers']['review_candidate'];need((answer=='SUPPORTED')==bool(mask),'REVIEW_CORRESPONDENCE')
        cases.append({'id':p['id'],'schedule_certificate_root':root(c),'gate_verdict':gate,'dependency_witness':w,'dependency_check':wc,'helper_inputs':[int(optimal),int(gate=='SUPPORTED')],'helper_output':mask,'reasoning_problem':rp,'reasoning_certificate':rc,'reasoning_check':rv,'standing':'MODEL_REVIEW_CANDIDATE_ONLY' if answer=='SUPPORTED' else 'HELD','authority_effect':'NONE'})
    return {'schema':'mosaic.aclab.integrated-review.v1','scenario_roots':expected_roots,'helper_source_sha256':source_sha256,'helper_specification':'(a & 1) & (b & 1) over two unsigned bytes','helper_spec_inputs':65536,'rewrite':rewrite,'translation':translation,'investigation':inv,'invalidation_profile':profile,'cases':cases,'authority_effect':'NONE'}
