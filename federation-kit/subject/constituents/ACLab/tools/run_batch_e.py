#!/usr/bin/env python3
"""Integrated court; builds only trusted exact CGRE and fixed authored helper.
No model calls, production effects, or implicit solver fallback.
"""
import argparse,ctypes,hashlib,json,platform,statistics,subprocess,sys,time,zipfile
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from mosaic_aclab.core import root,sha,need,canonical,independent,check
from mosaic_aclab import consolidation as e,systems,reasoning,fixtures
from mosaic_aclab.system_fixtures import fixtures as scenario_fixtures
from mosaic_aclab.e_fixtures import HELPER_SOURCE,exposure_pair
from mosaic_aclab.batch_b import source_graphs,target_graphs
from mosaic_aclab.realizations import ARMS,Packed,run
from mosaic_aclab.reason_experiment import finite_oracle

def write(p,x):p.write_bytes(canonical(x)+b'\n')
def timed(fn,n=5):
    v=None;ns=[]
    for i in range(n):
        t=time.perf_counter_ns();r=fn();ns.append(time.perf_counter_ns()-t)
        if i:need(v==r,'REPEATED_RESULT_MISMATCH')
        v=r
    return v,ns

def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--cgre-zip',required=True,type=Path);a.add_argument('--work',required=True,type=Path);a.add_argument('--output',required=True,type=Path);a.add_argument('--cc',choices=['gcc','clang'],default='gcc');o=a.parse_args()
    w=o.work.resolve();out=o.output.resolve();need(all(x!=ROOT and ROOT not in x.parents for x in (w,out)),'OUTPUT_INSIDE_SOURCE');need(w!=out and w not in out.parents and out not in w.parents,'OUTPUT_WORK_OVERLAP');need(not w.exists() and not out.exists(),'OUTPUT_EXISTS');w.mkdir(parents=True);out.mkdir(parents=True);logs=[]
    def cmd(args):
        z=subprocess.run([str(x) for x in args],capture_output=True,text=True,check=True,timeout=120);logs.append({'argv':[str(x) for x in args],'stdout':z.stdout,'stderr':z.stderr});return z.stdout
    pin=json.loads((ROOT/'src/mosaic_aclab/pins.json').read_text())['cgre'];need(sha(o.cgre_zip)==pin['sha256'],'CGRE_ARCHIVE_PIN');cmd([sys.executable,'-B',ROOT/'VERIFY.py']);zipfile.ZipFile(o.cgre_zip).extractall(w);cg=w/pin['directory'];cmd([sys.executable,'-B',cg/'VERIFY.py']);sys.path.insert(0,str(cg/'src'));b=w/'build';ver=cmd([o.cc,'--version']).splitlines()[0];clang=cmd(['clang','--version']).splitlines()[0];cmd(['cmake','-S',cg,'-B',b,'-DCMAKE_BUILD_TYPE=Release','-DCMAKE_C_COMPILER='+o.cc]);cmd(['cmake','--build',b,'--parallel','2']);cmd(['ctest','--test-dir',b,'--output-on-failure']);engine=b/'native/engine/cg4';ep=sha(engine);lib=b/'native/reachability/libcgrk_packed.so';lp=sha(lib);packed=Packed(lib,lp)
    # Authored workflow helper, real Clang input. Stable relative source name
    # is used by copying exact source to the evidence directory after compilation.
    hp=w/'helper.c';hp.write_text(HELPER_SOURCE);ll=w/'helper.ll';opt=w/'helper-O2.ll';cmd(['clang','-S','-emit-llvm','-O0','-Xclang','-disable-O0-optnone','-fno-discard-value-names',hp,'-o',ll]);cmd(['clang','-S','-emit-llvm','-O2','-fno-discard-value-names',hp,'-o',opt]);source=ll.read_text()
    # Exclude the transport-only path from semantic comparisons. The actual
    # unmodified source is retained; no source normalization in verifier.
    ps=scenario_fixtures();hs=[root(p) for p in ps];t=time.perf_counter_ns();ir=e.integrated_review(ps,hs,source,hashlib.sha256(source.encode()).hexdigest());integrated_ns=time.perf_counter_ns()-t
    dst=w/'helper-candidate.ll';dst.write_text(ir['rewrite']['candidate']);helper_checks=[];helper_truth=bytearray((i&1)&(j&1) for i in range(256) for j in range(256));
    for kind,inp in [('original',ll),('candidate',dst),('clang-O2',opt)]:
        so=w/(kind+'.so');cmd(['clang','-shared','-fPIC','-O0',inp,'-o',so]);dll=ctypes.CDLL(str(so));f=dll.review_mask;f.argtypes=[ctypes.c_ubyte,ctypes.c_ubyte];f.restype=ctypes.c_ubyte;actual=bytearray(f(i,j) for i in range(256) for j in range(256));need(actual==helper_truth,'HELPER_NATIVE_TRUTH');helper_checks.append({'arm':kind,'input_tuples':len(actual),'truth_sha256':hashlib.sha256(actual).hexdigest(),'binary_sha256':sha(so)})
    for p in (hp,ll,opt,dst):(out/p.name).write_bytes(p.read_bytes())
    write(out/'integrated-review.json',ir);write(out/'helper-checks.json',helper_checks)
    # Independent oracle of each additional review verdict, plus actual native
    # execution/replay of the declared reasoning problem.
    gate_roots={};(out/'review-proofs').mkdir()
    for c in ir['cases']:
        p=c['reasoning_problem'];cert=c['reasoning_certificate'];pr=root(p);cr=root(cert);oracle=finite_oracle(p);need(cert['answers']==oracle['answers'],'REVIEW_FINITE_ORACLE');ref=reasoning.execute(p,cert,pr,cr);native=reasoning.execute(p,cert,pr,cr,binary=engine,binary_sha256=ep);need(ref==native,'REVIEW_NATIVE_MISMATCH');record={'id':c['id'],'reasoning_problem':p,'certificate':cert,'oracle':oracle,'execution':native,'authority_effect':'NONE'};gate_roots[c['id']]=root(record);write(out/'review-proofs'/f"{c['id']}.json",record)
    # Compare complete conventional MILP results with exhaustive oracle for
    # all cases, including search-held cases. Never upgrade the original hold.
    milp_records=[]
    for p,c in zip(ps,ir['investigation']['results']):
        pr=root(p);base,bt=timed(lambda:e.milp(p,pr),3);oracle,ot=timed(lambda:systems.oracle(p),3);prod,pt=timed(lambda:systems.solve(p,pr),3);checked,ct=timed(lambda:systems.verify(p,prod,pr,root(prod)),3)
        need(base['status'] in ('SOLVER_OPTIMAL','SOLVER_INFEASIBLE','EMPTY_START_DOMAIN','SELF_PRECEDENCE_INFEASIBLE'),'BASELINE_NOT_COMPLETE');need(base['candidate']==oracle['candidate'],'BASELINE_ORACLE_MISMATCH');need(prod==c['certificate'] and checked==c['check'],'SCHEDULE_RECHECK_MISMATCH');need(not prod['complete'] or prod['candidate']==base['candidate'],'BASELINE_PRODUCER_MISMATCH')
        milp_records.append({'id':p['id'],'problem_root':pr,'baseline':base,'independent_oracle':oracle,'producer_status':prod['status'],'producer_certificate_root':root(prod),'timings_ns':{'milp':bt,'oracle':ot,'producer':pt,'verify':ct},'authority_effect':'NONE'})
    write(out/'milp.json',milp_records)
    # All old source/target cases, actual compiler projections, and a paired
    # counterexample: same changed-origin count, different ancestor exposure.
    cg_cases,prov=source_graphs(w,'clang',cmd);write(out/'cfg-provenance.json',prov)
    group=[('A',q) for q in fixtures.training()+fixtures.transfer()]+[('B',q) for q in cg_cases+target_graphs()]+[('D',ir['investigation']['dependency_graph'])]+[('E',q) for q in exposure_pair()]
    profiles=[];frame_count=0
    for origin,q in group:
        h=root(q);profile,rt=timed(lambda:e.invalidation_profile(q,h),3);obs,ft=timed(lambda:independent(q),3);need([f['affected_origins'] for f in profile['frames']]==[f['affected'] for f in obs['frames'][1:]],'PROFILE_ORACLE_MISMATCH');physical={}
        for arm in ARMS:
            v,work=run(q,arm,packed);need(v==obs,'GRAPH_ARM_MISMATCH');check(q,v,h);physical[arm]=sum(work);frame_count+=len(obs['frames']);need(sum(work)==profile['selective_rows' if arm.endswith('SELECTIVE') else 'full_rows'],'PROFILE_PHYSICAL_MISMATCH')
        profiles.append({'origin':origin,'problem':q,'profile':profile,'observation_root':root(obs),'physical_rows':physical,'timing_ns':{'reverse_profile':rt,'full_observation':ft},'authority_effect':'NONE'})
    write(out/'profiles.json',profiles)
    import scipy
    semantics={'review_cases':[{k:c[k] for k in ('id','schedule_certificate_root','gate_verdict','helper_inputs','helper_output','reasoning_problem','reasoning_certificate','standing')} for c in ir['cases']],'review_execution_roots':gate_roots,'helper_truth_sha256':hashlib.sha256(helper_truth).hexdigest(),'baseline':[{'id':r['id'],'candidate':r['baseline']['candidate'],'status':r['baseline']['status']} for r in milp_records],'profiles':[{'origin':r['origin'],'profile':r['profile'],'observation_root':r['observation_root'],'physical_rows':r['physical_rows']} for r in profiles],'authority_effect':'NONE'};write(out/'semantic.json',semantics)
    rep={'standing':'HOST_BOUNDED_INTEGRATED_RESEARCH_INFORMATION_ONLY','environment':{'python':sys.version,'platform':platform.platform(),'scipy':scipy.__version__,'compiler':ver,'clang':clang,'engine_sha256':ep,'packed_sha256':lp,'cgre_sha256':pin['sha256'],'source_manifest_sha256':sha(ROOT/'SHA256SUMS')},'scenarios':len(ps),'baseline_comparisons':len(milp_records),'baseline_statuses':dict(Counter(r['baseline']['status'] for r in milp_records)),'review_standings':dict(Counter(c['standing'] for c in ir['cases'])),'review_native_comparisons':len(gate_roots),'helper_translation_tuples':sum(r['input_tuples'] for r in ir['translation']['functions']),'helper_spec_inputs':ir['helper_spec_inputs'],'helper_native_checks':sum(r['input_tuples'] for r in helper_checks),'integrated_ns':integrated_ns,'profile_graphs':len(profiles),'profile_update_frames':sum(len(r['profile']['frames']) for r in profiles),'graph_frame_comparisons':frame_count,'semantic_root':root(semantics),'model_trials':0,'authority_effect':'NONE'};write(out/'report.json',rep);write(out/'build-log.json',logs);print(json.dumps(rep,indent=2))
if __name__=='__main__':main()
