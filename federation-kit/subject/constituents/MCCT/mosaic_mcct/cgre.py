"""Native/reference CGRE occurrence and semantic verification for newly proposed rewrites."""
from mcct_common import dump,need,sha
from mcct.model import root
from mcct_e.receiver import model,recover
from pathlib import Path
import subprocess

def build_engine(source,work,logs):
    work=Path(work);logs=Path(logs);logs.mkdir();
    for name,cmd in [('configure',['cmake','-S',str(source),'-B',str(work),'-DCMAKE_BUILD_TYPE=Release','-DCGRE_BUILD_PACKED=OFF','-DCGRE_BUILD_REL=OFF']),('build',['cmake','--build',str(work),'--parallel','4'])]:
        r=subprocess.run(cmd,capture_output=True,timeout=120);(logs/(name+'.stdout')).write_bytes(r.stdout);(logs/(name+'.stderr')).write_bytes(r.stderr);r.check_returncode()
    return work/'native/engine/cg4'

def investigate(name,g,candidate,solver,binary,out):
    from mosaic_cgre.api import invoke
    from mosaic_cgre import model as cm,native_runtime
    out.mkdir();p={'graphs':[g,candidate['graph']],'edges':[{'id':'r00','source':0,'target':1,'rule':candidate['rule'],'site':candidate['site']}]};m,b=model('k_'+name,p);dump(out/'model.json',m);dump(out/'bindings.json',b);bp=sha(binary)
    def ref(op,data):
        r=invoke(op,data);need(r['standing']=='PASS' and r['authority_effect']=='NONE','CGRE_'+op+':'+str(r));return r['result']
    def nat(op,data,pins):return native_runtime.invoke(op,data,binary=binary,binary_sha256=bp,pins=pins)
    q,proof=solver.verify(g,candidate['graph']);(out/'query.smt2').write_text(q);dump(out/'proof.json',proof)
    try:
        e=ref('lower',{'projection':ref('compile',m),'guards':{}});s={'executable':e,'expected_root':e['executable_root']};goal='g'+root(candidate['graph']);tq=dict(s,goal_type=goal);top=ref('topology',tq);nt=nat('topology',tq,[e['executable_root'],cm.digest(tq)]);need(top==nt and top['complete'],'TOPOLOGY');dump(out/'topology.json',top)
        idx=next(i for i,x in enumerate(top['states']) if goal in x['types']);acts=[a for i,j,a in top['edges'] if i==0 and j==idx];need(len(acts)==1,'ONE_STEP_PATH');pl={'schema':'mosaic.cgre.planning-ir.v0.1','model_root':e['projection']['model_root'],'goal_type':goal,'candidate_rules':[a['rule'] for a in acts],'status':'PROPOSED','authority_effect':'NONE'};req=dict(s,plan=pl,actions=acts);occ=ref('execute',req);no=nat('execute',req,[e['executable_root'],cm.digest(req)]);need(no==occ and occ['termination']=='GOAL_REACHED' and recover(occ['final']['graph'],b)==candidate['graph'],'OCCURRENCE');vr={'request':req,'occurrence':occ,'expected_root':e['executable_root'],'expected_request_root':cm.digest(req),'expected_head':occ['head'],'expected_occurrence_root':occ['occurrence_root']};rr=ref('replay',vr);nr=nat('replay',vr,[vr[k] for k in ['expected_root','expected_request_root','expected_head','expected_occurrence_root']]);need(rr==nr,'REPLAY');dump(out/'replay-request.json',vr);dump(out/'replay.json',rr);result={'status':'CGRE_REFERENCE_NATIVE_AGREE','occurrence_root':occ['occurrence_root']}
    except (Exception,) as e:
        result={'status':'HELD_CGRE','reason':type(e).__name__+': '+str(e)[:900],'detail':str(getattr(e,'detail',''))[:512]}
    result.update(source_root=root(g),candidate_root=root(candidate['graph']),proof_status=proof['status'],query_sha256=proof['query_sha256'],engine_sha256=bp,eligible=result['status']=='CGRE_REFERENCE_NATIVE_AGREE' and proof['status']=='UNSAT_NO_DIVERGENCE_IN_ENCODED_DOMAIN');dump(out/'disposition.json',result);return result
