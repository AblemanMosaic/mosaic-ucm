#!/usr/bin/env python3
"""Turn 8: closed composition routes, measured-byte ledger and obligation checks.
All providers remain pinned, trusted local fixtures. No new authority or effects.
"""
from pathlib import Path
import argparse,json,sys
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));sys.dont_write_bytecode=True
import bootstrap as b
import composition as c
import native_federation as nf
import scheduler as s
import lifecycle
import ucm02 as u
import orchestrate as o
import workloads as w
EDITION='UCM02.T8.R001'
BOUND=b.BOUND
require=u.require
write=nf.write;read=nf.read

class GuardedDispatcher(b.HostedDispatcher):
    """Provider-side interpreted HLIR ledger checks each admitted input BEFORE
    the original provider uses it; original deadline and output checks remain.
    The ledger does not govern allocations or IO not reported by the provider.
    """
    def __init__(self,ctx,run_id):super().__init__(ctx,run_id);self.kernel=c.Interpreted()
    def execute(self,node,plan,out,recorded,prior):
        v,_=c.checked(self.kernel,c.route_request(node));require(v[0]==1,'COMPOSITION_PROVIDER_ROUTE_HELD')
        ledger=c.Ledger(node['budget'],self.kernel);admit=self.ctx.admit
        def guarded(raw,label):
            require(type(raw) is bytes,'REQUEST_BYTES_TYPE');left=ledger.charge(0,len(raw),label);admit(raw,label);require(left[0]==self.ctx.input_left,'PROVIDER_LEDGER_DISAGREEMENT')
        self.ctx.admit=guarded
        try:r=super().execute(node,plan,out,recorded,prior)
        finally:self.ctx.admit=admit
        obs=r['resource_observation'];require(obs['measured_input_bytes']==node['budget']['input_bytes_max']-ledger.left[0],'PROVIDER_LEDGER_SUM');ledger.charge(1,obs['provider_row_bytes_before_envelope'],'provider-row')
        return r

def check_step(kernel,trace,raw,op,**extra):
    v,r=c.checked(kernel,raw);trace.append({'operation':op,'request_hex':raw.hex(),'response':r,**extra});return v

def preflight(plan,kernel):
    """Validate entire fixed composition before any provider dispatch."""
    trace=[]
    require(plan['external_holds']==b.HOLDS and all(plan.get(k)==v for k,v in BOUND.items()),'PLAN_AUTHORITY_OR_HOLDS')
    for node in plan['nodes']:
        require(all(node.get(k)==v for k,v in BOUND.items()) and node['provider']['authority_effect']=='NONE','NODE_AUTHORITY')
        v=check_step(kernel,trace,c.route_request(node),'route',id=node['id']);require(v[0]==(2 if node['effect'] in ('EXTERNAL_AUTHORITY','EXTERNAL_EFFECT') else 1),'COMPOSITION_PLAN_ROUTE_HELD:'+node['id']+':'+str(v[0]))
    return trace

def review_row(n,r,kernel,trace):
    # Do not synthesize measurements for a provider failure. It stays a failure.
    if r['status']=='PROVIDER_FAILURE':trace.append({'operation':'provider-failure','id':n['id'],'measurement':'NOT_ESTABLISHED'});return
    require(r['status'] in ('MATCHED','DISAGREED'),'COMPOSITION_PROVIDER_STATUS')
    obs=r['resource_observation'];roster=obs['input_roster'];require(type(roster) is list and roster and roster[0]=={'label':'federation-request',**u.identity(u.canonical(n['request']))},'FIRST_CHARGE_BINDING')
    ledger=c.Ledger(n['budget'],kernel,trace)
    for m in roster:
        require(set(m)=={'label','bytes','sha256'} and type(m['label']) is str and len(bytes.fromhex(m['sha256']))==32,'CHARGE_MEASUREMENT_SHAPE');ledger.charge(0,m['bytes'],n['id']+'/'+m['label'])
    require(obs['measured_input_bytes']==n['budget']['input_bytes_max']-ledger.left[0],'MEASURED_INPUT_SUM')
    raw=u.canonical({k:v for k,v in r.items() if k not in ('resource_observation','invocation_id')});require(len(raw)==obs['provider_row_bytes_before_envelope'],'OUTPUT_MEASUREMENT_BINDING');ledger.charge(1,len(raw),n['id']+'/provider-row')
    v=check_step(kernel,trace,c.match_request(n['obligation']['expected'],r['value']),'observation',id=n['id']);require(v[0]==(1 if o.exact(n['obligation']['expected'],r['value']) else 5),'OBLIGATION_IDENTITY_DISAGREEMENT');require(r['status']==('MATCHED' if v[0]==1 else 'DISAGREED'),'OBLIGATION_STATUS_DISAGREEMENT')
    trace.append({'operation':'settlement','id':n['id'],'input_left':ledger.left[0],'output_left':ledger.left[1],'deadline':obs['cooperative_deadline'],'authority_effect':'NONE'})

def compose(plan,start,sk,ck,dispatch,out,quiet=False):
    trace=preflight(plan,ck)
    def guarded(n,p,out,recorded,prior):
        link_decision=None
        if n['operation']=='mcct.link-with-byte-ceiling':
            q=n['request'];link_decision=check_step(ck,trace,c.frame(3,q['frame']['bytes'],q['framed_input_bytes_max']),'link-ceiling',id=n['id'])[0]
        r=dispatch(n,p,out,recorded,prior)
        review_row(n,r,ck,trace)
        if link_decision is not None and r['status']!='PROVIDER_FAILURE':
            require(r['value']['hosted_dispatches']==int(link_decision==1) and r['value']['resource_decision']==('SATISFIED' if link_decision==1 else 'REFUSED'),'LINK_CEILING_DISAGREEMENT')
        return r
    rows,sched=nf.compose(plan,start,sk,guarded,out,quiet);return rows,sched,trace

def occurrence(plan,start,rows,st,ct,sp,cp,audit):
    ev=nf.occurrence(plan,start,rows,st,sp,audit);ev.pop('occurrence_root');ev.update(edition=EDITION,schema='ucm02.composed.occurrence.v1',composition_kernel=cp,composition_trace_root=o.root('UCM02.T8.COMPOSITION.TRACE.V1',ct));return {**ev,'occurrence_root':o.root('UCM02.T8.OCCURRENCE.V1',ev)}

def summary(ev,st,ct):
    r=nf.summary(ev,st);r.update(edition=EDITION,composition_calls=sum('response' in x for x in ct),routes_validated=sum(x['operation']=='route' for x in ct),charges=sum(x['operation']=='charge' for x in ct),observation_checks=sum(x['operation']=='observation' for x in ct),settlements=sum(x['operation']=='settlement' for x in ct));return r

def run(a):
    require(a.authorize_fixture_execution,'EXPLICIT_FIXTURE_AUTHORIZATION_REQUIRED');d=a.distribution.resolve();out=a.out.resolve();require(not out.is_relative_to(d),'OUTPUT_OUTSIDE_SEALED_DISTRIBUTION');ctx,plan=nf.ctx_plan(d,a.inputs,a.workload,a.ceiling);out.mkdir(parents=True,exist_ok=False)
    start={**w.start_record(plan),'scheduler':'HOSTED_HLIR' if a.kernel=='hosted' else 'NATIVE_HLIR','provider_realization':'HOSTED','composition_profile':EDITION};write(out/'plan.json',plan);write(out/'start.json',start)
    if a.kernel=='hosted':
        b.FENCE.install();before=len(b.FENCE.denied);ctx.prepare();sk=s.Interpreted();ck=c.Interpreted();sp=nf.kernel_provenance(sk);cp=c.provenance(ck);rows,st,ct=compose(plan,start,sk,ck,GuardedDispatcher(ctx,start['run_id']).execute,out);audit=nf.provider_audit(before)
    else:
        require(sys.platform=='linux' and __import__('platform').machine()=='x86_64','NATIVE_HOST_REQUIRED');require(a.build is not None and not a.build.resolve().is_relative_to(d) and not a.build.resolve().is_relative_to(out),'FRESH_BUILD_DIRECTORY_REQUIRED');build=a.build.resolve();build.mkdir(parents=True,exist_ok=False);sys.path.insert(0,str(d/'constituents/MCCT'));sys.setrecursionlimit(max(sys.getrecursionlimit(),10000));paths,spb=s.build(d,build/'scheduler');paths2,cpb=c.build(build/'scheduler/generation',build/'composition');sk=s.Native(paths['reconstructed']);ck=c.Native(paths2['reconstructed']);sp={**nf.kernel_provenance(s.Interpreted()),'native_build':spb};cp={**c.provenance(c.Interpreted()),'native_build':cpb}
        proxy=nf.Proxy(d,a.inputs,out,worker_script=__file__)
        try:rows,st,ct=compose(plan,start,sk,ck,proxy.execute,out);audit=proxy.finish()
        finally:proxy.close()
    ev=occurrence(plan,start,rows,st,ct,sp,cp,audit);write(out/'trace.json',st);write(out/'composition-trace.json',ct);write(out/'occurrence.json',ev);lifecycle.seal(out);return summary(ev,st,ct)

def verify(a):
    b.FENCE.install();before=len(b.FENCE.denied);files=lifecycle.exactfiles(a.out);u.verify_manifest(files);require(set(files)=={'plan.json','start.json','trace.json','composition-trace.json','occurrence.json','SHA256SUMS'},'EVIDENCE_INVENTORY');plan=read(a.out/'plan.json');start=read(a.out/'start.json');stored=read(a.out/'occurrence.json');ctx=b.Hosted(a.distribution,a.inputs,plan['workload']);require(ctx.plan(plan['parameters'],plan['selection']['capabilities'])==plan,'PLAN_RECONSTRUCTION');ctx.prepare();sk=s.Interpreted();ck=c.Interpreted();sp=nf.kernel_provenance(sk);cp=c.provenance(ck)
    require(start.get('composition_profile')==EDITION,'COMPOSITION_PROFILE');require(all(stored['kernel'].get(k)==v for k,v in sp.items()) and all(stored['composition_kernel'].get(k)==v for k,v in cp.items()),'KERNEL_PROVENANCE')
    if start['scheduler']=='NATIVE_HLIR':
        from mcct_boot4r5 import campaign as b5
        from mcct_general3 import direct
        for mod,inter,prov,field in ((s,sk,sp,'kernel'),(c,ck,cp,'composition_kernel')):
            expected,_=b5.expect([mod.SOURCE.read_bytes()],mod.CONFIG);n=stored[field]['native_build'];require(n['native_images']['reconstructed']==u.identity(expected[4]) and n['native_images']['direct']==u.identity(direct.build(inter.image)[0]),'NATIVE_IMAGE_RECONSTRUCTION:'+field);prov['native_build']=n
        require(sp['native_build']['compiler_fixed_points']==read(a.distribution/'constituents/MCCT/spec/maturity4r5-abi.json')['expected_fixed_points'],'FIXED_POINTS')
    rows,st,ct=compose(plan,start,sk,ck,GuardedDispatcher(ctx,start['run_id']).execute,a.out,quiet=True);audit=nf.provider_audit(before);ev=occurrence(plan,start,rows,st,ct,sp,cp,audit);require(u.canonical(st)==files['trace.json'] and u.canonical(ct)==files['composition-trace.json'] and u.canonical(ev)==files['occurrence.json'],'EXACT_COMPOSITION_REPLAY');return {**summary(ev,st,ct),'passive_replay':True,'archived_executables_launched':0}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='op',required=True);sub.add_parser('discover')
    for name in ('run','verify','worker'):
        q=sub.add_parser(name);q.add_argument('--distribution',type=Path,default=ROOT.parent);q.add_argument('--inputs',type=Path);q.add_argument('--out',type=Path,required=True)
        if name=='run':q.add_argument('--kernel',choices=('hosted','native'),required=True);q.add_argument('--workload',choices=('link-frame','recorded-lifecycle'),required=True);q.add_argument('--ceiling',type=int,default=1413);q.add_argument('--build',type=Path);q.add_argument('--authorize-fixture-execution',action='store_true')
        if name=='worker':q.add_argument('--plan',type=Path,required=True);q.add_argument('--start',type=Path,required=True)
    a=p.parse_args(argv)
    if a.op=='worker':return nf.worker(a,GuardedDispatcher)
    r=c.ABI if a.op=='discover' else run(a) if a.op=='run' else verify(a);print(json.dumps(r,indent=2,sort_keys=True));return int(r.get('status')=='HELD_WORKLOAD')
if __name__=='__main__':
    try:sys.exit(main())
    except (ValueError,OSError,KeyError,IndexError,TypeError,ImportError) as exc:print('HELD:',str(exc),file=sys.stderr);sys.exit(2)
