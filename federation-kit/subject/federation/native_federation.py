#!/usr/bin/env python3
"""Turn 7: shared HLIR scheduling, hosted or native controlled, fixture only.
The native supervisor starts a fenced Python provider worker; never a live effect.
"""
from pathlib import Path
import sys, argparse, json, time, os
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));sys.dont_write_bytecode=True
import bootstrap as b
import scheduler as s
import workloads as w
import orchestrate as o
import lifecycle
import ucm02 as u
EDITION='UCM02.T7.R001'
BOUND=b.BOUND
WIRE_LIMIT=8*1024*1024

def canonical(obj):return u.canonical(obj)
def read(path):return u.decode(Path(path).read_bytes())
def write(path,obj):w.write(Path(path),obj)
def require(ok,reason):u.require(ok,reason)
def base(n):return {'id':n['id'],'attempt_id':n['attempt_id'],'authorization':'NOT_ESTABLISHED',**BOUND}
def held(n,code,missing):
    return {**base(n),'status':'DEPENDENCY_HELD','missing':missing} if code==4 else {**base(n),'status':'HELD','missing':s.DECISIONS[code]}
def semantic(rows):return [(r['id'],r['status'],r.get('value'),r.get('missing')) for r in rows]

def compose(plan,start,kernel,dispatch,out,quiet=False):
    """No dispatch before the actual kernel permits it. Never retry a failed lane."""
    w.validate_start(start,plan);require(start.get('scheduler') in ('HOSTED_HLIR','NATIVE_HLIR'),'SCHEDULER_PROFILE')
    prior={};rows=[];trace=[]
    raw,res,order=s.order(plan['nodes'],kernel)
    trace.append({'operation':'order','request_hex':raw.hex(),'response':res,'ordered_ids':[n['id'] for n in order]})
    for n in order:
        raw,res,code,missing=s.gate(n,prior,kernel);tr={'operation':'gate','id':n['id'],'request_hex':raw.hex(),'response':res,'decision':s.DECISIONS[code],'provider_dispatched':code==1,'blocked':missing}
        if code==1:
            try:r=dispatch(n,plan,out,None,prior)
            except (ValueError,OSError,KeyError,IndexError,TypeError) as exc:r={**base(n),'status':'PROVIDER_FAILURE','reason':str(exc)}
            require(r['status'] in ('MATCHED','DISAGREED','PROVIDER_FAILURE'),'PROVIDER_STATUS_NOT_LOCAL')
            require(r['id']==n['id'] and r['attempt_id']==n['attempt_id'] and all(r.get(k)==v for k,v in {**BOUND,'authorization':'NOT_ESTABLISHED'}.items()),'PROVIDER_IDENTITY_OR_AUTHORITY')
        else:r=held(n,code,missing)
        row={**r,'slot_id':n['attempt_id'],'decision_id':o.root('UCM02.T7.DECISION.V1',[start['run_id'],n['attempt_id']])}
        inv=w.invocation(start['run_id'],n['attempt_id']) if code==1 else None
        require('invocation_id' not in row or row['invocation_id']==inv,'PROVIDER_INVOCATION_ID');row['invocation_id']=inv
        # Predecessor provider lineage hashes prior rows before outer occurrence decorations.
        prior[n['id']]=r;rows.append(row);trace.append(tr)
        if not quiet:print(n['id'],row['status'],flush=True,file=sys.stderr)
    return rows,trace

def occurrence(plan,start,rows,trace,provenance,audit):
    expected={n['id']:{'EXTERNAL_AUTHORITY':'HELD','EXTERNAL_EFFECT':'DEPENDENCY_HELD'}.get(n['effect'],'MATCHED') for n in plan['nodes']}
    good=len(rows)==len(expected) and all(r['status']==expected[r['id']] for r in rows) and not audit['blocked_attempts']
    body={'schema':'ucm02.scheduled.occurrence.v1','edition':EDITION,'plan_root':plan['plan_root'],'workload':plan['workload'],'start':start,'rows':rows,'trace_root':o.root('UCM02.T7.SCHED.TRACE.V1',trace),'kernel':provenance,'provider_audit':audit,'external_holds':b.HOLDS,'status':'MATCHED_WITH_EXTERNAL_HOLDS' if good else 'HELD_WORKLOAD',**BOUND}
    return {**body,'occurrence_root':o.root('UCM02.T7.OCCURRENCE.V1',body)}

def summary(ev,trace):return {'edition':EDITION,'status':ev['status'],'workload':ev['workload'],'scheduler':ev['start']['scheduler'],'plan_root':ev['plan_root'],'occurrence_root':ev['occurrence_root'],'nodes':len(ev['rows']),'matched':sum(r['status']=='MATCHED' for r in ev['rows']),'held':sum(r['status'] in ('HELD','DEPENDENCY_HELD') for r in ev['rows']),'kernel_calls':len(trace),'local_provider_dispatches':sum(t.get('provider_dispatched',False) for t in trace),'external_holds':len(ev['external_holds']),'provider_audit':ev['provider_audit'],**BOUND}

def ctx_plan(distribution,inputs,workload,ceiling):
    ctx=b.Hosted(distribution,inputs,workload);p=ctx.plan({'framed_input_bytes_max':ceiling} if workload=='link-frame' else {},b.HOST_CAPS);return ctx,p

def provider_audit(before):return {'fence_installed':b.FENCE.installed,'blocked_attempts':b.FENCE.denied[before:],'provider_native_dispatches':0,'new_effects':0,'new_grants':0}

def kernel_provenance(inter):return {'source':u.identity(s.SOURCE.read_bytes()),'image_root':inter.image['image_root'],'config':s.CONFIG,'standing':'INFORMATION_ONLY','authority_effect':'NONE'}

# Dedicated trusted worker; it cannot launch executables. The parent is a
# separately authorized Linux supervisor. A second check prevents external
# effects from entering the worker even if a dispatch decision is misrouted.
def worker(a,dispatcher_factory=b.HostedDispatcher):
    b.FENCE.install();before=len(b.FENCE.denied);plan=read(a.plan);start=read(a.start)
    ctx=b.Hosted(a.distribution,a.inputs,plan['workload']);require(ctx.plan(plan['parameters'],plan['selection']['capabilities'])==plan,'WORKER_PLAN');ctx.prepare();w.validate_start(start,plan)
    dispatcher=dispatcher_factory(ctx,start['run_id']);ordered=o.topological(plan['nodes']);seen={}
    def emit(v):sys.stdout.buffer.write(canonical(v));sys.stdout.buffer.flush()
    # canonical() ends in LF; line-framed stdio is local trusted transport.
    emit({'ready':True,'plan_root':plan['plan_root']})
    while True:
        data=sys.stdin.buffer.readline(WIRE_LIMIT+1)
        require(data and len(data)<=WIRE_LIMIT and data.endswith(b'\n'),'WORKER_WIRE')
        q=u.decode(data)
        if q=={'finish':True}:emit({'audit':provider_audit(before),'dispatched':list(seen)});return 0
        require(set(q)=={'id','prior'} and type(q['prior']) is list,'WORKER_REQUEST')
        prior={r['id']:r for r in q['prior']};i=len(prior);require(len(q['prior'])==i<len(ordered) and list(prior)==[n['id'] for n in ordered[:i]],'WORKER_PREFIX')
        for j,n in enumerate(ordered[:i]):
            r=prior[n['id']];pre={x['id']:prior[x['id']] for x in ordered[:j]};_,_,code,missing=s.gate(n,pre,s.reference)
            if code==1:require(n['id'] in seen and seen[n['id']]==r,'WORKER_PRIOR_DISPATCH')
            else:require(r==held(n,code,missing),'WORKER_PRIOR_HOLD')
        n=ordered[i];require(q['id']==n['id'] and n['id'] not in seen,'WORKER_SLOT')
        require(s.gate(n,prior,s.reference)[2]==1,'WORKER_NOT_LOCAL')
        try:r=dispatcher.execute(n,plan,a.out,None,prior)
        except (ValueError,OSError,KeyError,IndexError,TypeError) as exc:r={**base(n),'status':'PROVIDER_FAILURE','reason':str(exc)}
        seen[n['id']]=r;emit({'row':r})

class Proxy:
    def __init__(self,distribution,inputs,out,worker_script=None):
        import subprocess
        args=[sys.executable,'-I','-S','-B',str(Path(worker_script or __file__).resolve()),'worker','--distribution',str(distribution),'--plan',str(out/'plan.json'),'--start',str(out/'start.json'),'--out',str(out)]
        if inputs is not None:args+=['--inputs',str(inputs)]
        self.p=subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.PIPE,bufsize=0)
        self.buffer=b'';self.dispatched=[]
        try:require(self.receive(180)=={'ready':True,'plan_root':read(out/'plan.json')['plan_root']},'WORKER_READY')
        except BaseException:self.close();raise
    def send(self,v):
        data=canonical(v);require(len(data)<=WIRE_LIMIT,'WORKER_REQUEST_LIMIT')
        import selectors
        until=time.monotonic()+30;fd=self.p.stdin.fileno();os.set_blocking(fd,False)
        with selectors.DefaultSelector() as sel:
            sel.register(fd,selectors.EVENT_WRITE);pos=0
            while pos<len(data):
                t=until-time.monotonic();require(t>0 and sel.select(t),'WORKER_SEND_DEADLINE')
                try:n=os.write(fd,data[pos:]);require(n>0,'WORKER_SEND_EOF');pos+=n
                except BlockingIOError:continue
    def receive(self,seconds):
        import selectors
        until=time.monotonic()+seconds
        with selectors.DefaultSelector() as sel:
            sel.register(self.p.stdout,selectors.EVENT_READ)
            while b'\n' not in self.buffer:
                t=until-time.monotonic();require(t>0 and sel.select(t),'WORKER_DEADLINE');data=os.read(self.p.stdout.fileno(),65536);require(bool(data),'WORKER_EOF');self.buffer+=data;require(len(self.buffer)<=WIRE_LIMIT,'WORKER_RESPONSE_LIMIT')
        line,self.buffer=self.buffer.split(b'\n',1);return u.decode(line)
    def execute(self,n,plan,out,recorded,prior):
        self.send({'id':n['id'],'prior':list(prior.values())});v=self.receive(n['budget']['timeout_seconds']+15);require(set(v)=={'row'},'WORKER_RESPONSE');self.dispatched.append(n['id']);return v['row']
    def finish(self):
        self.send({'finish':True});v=self.receive(30);require(v['dispatched']==self.dispatched and self.p.wait(timeout=30)==0,'WORKER_FINISH');return v['audit']
    def close(self):
        if self.p.poll() is None:self.p.kill();self.p.wait(timeout=30)
        self.p.stdin.close();self.p.stdout.close()

def run(a):
    require(a.authorize_fixture_execution,'EXPLICIT_FIXTURE_AUTHORIZATION_REQUIRED');d=a.distribution.resolve();out=a.out.resolve();require(not out.is_relative_to(d),'OUTPUT_OUTSIDE_SEALED_DISTRIBUTION');ctx,plan=ctx_plan(d,a.inputs,a.workload,a.ceiling)
    out.mkdir(parents=True,exist_ok=False);start={**w.start_record(plan),'scheduler':'HOSTED_HLIR' if a.kernel=='hosted' else 'NATIVE_HLIR','provider_realization':'HOSTED'};write(out/'plan.json',plan);write(out/'start.json',start)
    if a.kernel=='hosted':
        b.FENCE.install();before=len(b.FENCE.denied);ctx.prepare();k=s.Interpreted();prov=kernel_provenance(k);rows,trace=compose(plan,start,k,b.HostedDispatcher(ctx,start['run_id']).execute,out);audit=provider_audit(before)
    else:
        require(sys.platform=='linux' and __import__('platform').machine()=='x86_64','NATIVE_HOST_REQUIRED');require(a.build is not None and not a.build.resolve().is_relative_to(d) and not a.build.resolve().is_relative_to(out),'FRESH_BUILD_DIRECTORY_REQUIRED');sys.path.insert(0,str(d/'constituents/MCCT'));sys.setrecursionlimit(max(sys.getrecursionlimit(),10000));paths,build=s.build(d,a.build.resolve());k=s.Native(paths['reconstructed']);prov={**kernel_provenance(s.Interpreted()),'native_build':build};proxy=Proxy(d,a.inputs,out)
        try:rows,trace=compose(plan,start,k,proxy.execute,out);audit=proxy.finish()
        finally:proxy.close()
    ev=occurrence(plan,start,rows,trace,prov,audit);write(out/'trace.json',trace);write(out/'occurrence.json',ev);lifecycle.seal(out);return summary(ev,trace)

def verify(a):
    # No archived executables or provider effects: interpret kernel and replay the
    # trusted read-only fixture providers with the original invocation identities.
    b.FENCE.install();before=len(b.FENCE.denied);files=lifecycle.exactfiles(a.out);u.verify_manifest(files);require(set(files)=={'plan.json','start.json','trace.json','occurrence.json','SHA256SUMS'},'EVIDENCE_INVENTORY')
    plan=read(a.out/'plan.json');start=read(a.out/'start.json');stored=read(a.out/'occurrence.json');ctx=b.Hosted(a.distribution,a.inputs,plan['workload']);require(ctx.plan(plan['parameters'],plan['selection']['capabilities'])==plan,'PLAN_RECONSTRUCTION');ctx.prepare();k=s.Interpreted();prov=kernel_provenance(k)
    require(all(stored['kernel'].get(key)==value for key,value in prov.items()),'SCHEDULER_SOURCE_PROVENANCE')
    if start['scheduler']=='NATIVE_HLIR':
        # Independently regenerate the reconstructed executable using hosted
        # token-slot witness, without executing recorded binaries.
        from mcct_boot4r5 import campaign as b5
        from mcct_general3 import direct
        expected,_=b5.expect([s.SOURCE.read_bytes()],s.CONFIG);n=stored['kernel']['native_build'];require(n['native_images']['reconstructed']==u.identity(expected[4]) and n['native_images']['direct']==u.identity(direct.build(k.image)[0]),'SCHEDULER_NATIVE_IMAGE_RECONSTRUCTION');require(n['compiler_fixed_points']==read(a.distribution/'constituents/MCCT/spec/maturity4r5-abi.json')['expected_fixed_points'],'FIXED_POINTS');prov={**prov,'native_build':n}
    rows,trace=compose(plan,start,k,b.HostedDispatcher(ctx,start['run_id']).execute,a.out,quiet=True);audit=provider_audit(before);ev=occurrence(plan,start,rows,trace,prov,audit)
    require(canonical(trace)==files['trace.json'] and canonical(ev)==files['occurrence.json'],'EXACT_SCHEDULER_REPLAY');return {**summary(ev,trace),'passive_replay':True,'archived_executables_launched':0}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='op',required=True);sub.add_parser('discover')
    for name in ('run','verify','worker'):
        q=sub.add_parser(name);q.add_argument('--distribution',type=Path,default=ROOT.parent);q.add_argument('--inputs',type=Path);q.add_argument('--out',type=Path,required=True)
        if name=='run':q.add_argument('--kernel',choices=('hosted','native'),required=True);q.add_argument('--workload',choices=('link-frame','recorded-lifecycle'),required=True);q.add_argument('--ceiling',type=int,default=1413);q.add_argument('--build',type=Path);q.add_argument('--authorize-fixture-execution',action='store_true')
        if name=='worker':q.add_argument('--plan',type=Path,required=True);q.add_argument('--start',type=Path,required=True)
    a=p.parse_args(argv)
    if a.op=='worker':return worker(a)
    result=u.spec('native-scheduler-abi.json') if a.op=='discover' else run(a) if a.op=='run' else verify(a)
    print(json.dumps(result,sort_keys=True,indent=2));return int(result.get('status')=='HELD_WORKLOAD')
if __name__=='__main__':
    try:sys.exit(main())
    except (ValueError,OSError,KeyError,IndexError,TypeError,ImportError) as exc:print('HELD:',str(exc),file=sys.stderr);sys.exit(2)
