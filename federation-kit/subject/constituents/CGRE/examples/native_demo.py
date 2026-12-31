"""Run the same standalone graph/guard computation in Python and native C17.
All pins are locally derived for this example, not external attestations.
"""
import argparse,json,hashlib,tempfile,os,subprocess,sys
from pathlib import Path
from mosaic_cgre import model,runtime,checkpoint,verification,native_runtime as native

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--binary',type=Path,required=True);p.add_argument('--checker',type=Path,required=True);a=p.parse_args()
    engine=a.binary.resolve();checker=a.checker.resolve();pin=lambda x:hashlib.sha256(x.read_bytes()).hexdigest();ep=pin(engine);cp=pin(checker)
    m=json.loads((Path(__file__).resolve().parent/'reflection.standalone.json').read_text());guard={'adapt':{'expression':'near_zero','request':{'kind':'sign','strategy':'interval','bits':8,'budget':128},'sign':1}}
    e=runtime.lower({'projection':model.compile_model(m),'guards':guard});s={'executable':e,'expected_root':e['executable_root']}
    def call(op,q=None,pins=(),**kwargs):return native.invoke(op,q,binary=engine,binary_sha256=ep,pins=pins,**kwargs)
    def req(op,q):return call(op,q,[s['expected_root'],model.digest(q)])
    q=dict(s,goal_type='C');plan=req('plan',q);assert plan==runtime.search(q,True) and plan['standing']=='GOAL_FOUND'
    assert req('plan-specialized',q)==plan;assert req('topology',q)==runtime.topology(q)
    series={'request':q,'repetitions':2};repeated=req('search-repeat',series)
    full=dict(s,plan=plan['plan'],actions=plan['actions']);occ=req('execute',full);assert occ==runtime.execute(full)==req('execute-specialized',full)
    def verify_request(r,o):return {'request':r,'occurrence':o,'expected_root':s['expected_root'],'expected_request_root':model.digest(r),'expected_head':o['head'],'expected_occurrence_root':o['occurrence_root']}
    def verify_pins(v):return [v[k] for k in ('expected_root','expected_request_root','expected_head','expected_occurrence_root')]
    v=verify_request(full,occ);vp=verify_pins(v);assert call('replay',v,vp)==verification.replay(v)
    checked=call('composite-verify',v,vp,checker=checker,checker_sha256=cp);assert checked['standing']=='LOCAL_REPLAY_AND_POSITIVE_NUMERIC_CHECKS'
    for label,receipt in occ['guard_records'].items():
        doc=m['expressions'][guard[label]['expression']];rp=[model.digest(doc),model.digest(receipt['request']),receipt['receipt']]
        assert native.invoke('numeric-check',{'document':doc,'receipt':receipt},binary=checker,binary_sha256=cp,pins=rp)['standing']=='POSITIVE_CLAIM_CHECKED'
    prefixplan=req('plan',dict(s,goal_type='B'));prefix=dict(s,plan=prefixplan['plan'],actions=prefixplan['actions']);prefixv=verify_request(prefix,req('execute',prefix));saved=call('checkpoint-prepare',prefixv,verify_pins(prefixv));assert saved==checkpoint.prepare(prefixv)
    root=saved['checkpoint_root'];resume={'checkpoint':saved,'expected_checkpoint_root':root,'goal_type':'C','actions':full['actions'][saved['steps_used']:]}
    assert call('checkpoint-resume',resume,[root,model.digest(resume)])['verified']['occurrence']==occ
    if os.name=='posix':
        with tempfile.TemporaryDirectory() as store:
            call('store-put',saved,[root],store=store);assert call('store-get',pins=[root],store=store)==saved;assert call('store-resume',resume,[root,model.digest(resume)],store=store)['verified']['occurrence']==occ
    z=subprocess.run([sys.executable,'-B','-m','mosaic_cgre','native','plan',s['expected_root'],model.digest(q),'--binary',str(engine),'--binary-sha256',ep,'--input','-'],input=model.canonical(q),capture_output=True,check=True);assert json.loads(z.stdout)==plan
    print(json.dumps({'standing':'PASS_LOCAL_DEMO','occurrence_root':occ['occurrence_root'],'termination':occ['termination'],'events':len(occ['events']),'repeated_search_schema':repeated['schema'],'authority_effect':'NONE'},sort_keys=True))
if __name__=='__main__':main()
