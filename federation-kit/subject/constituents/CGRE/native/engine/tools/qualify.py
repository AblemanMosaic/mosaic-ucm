#!/usr/bin/env python3
"""Fixed ordinary correspondence court. Exact immutable CGRE and embedded M2.
No fuzz/adversarial campaigns. Build/evidence dirs must be outside source root.
"""
import argparse,copy,hashlib,json,os,platform,statistics,subprocess,sys,tempfile,time,zipfile
from pathlib import Path
from lineage_input import frozen_reference
ROOT=Path(__file__).resolve().parents[1]
REF='c828669858a6b3b3e08f1ba9e14de877558d9b5df089b6c57ea424798190e1de'
M2='ed85d64d954b510bbccd26d2eb19c45301b47b70ebe88774d65789f36d758cf4'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def need(x,msg):
    if not x:raise AssertionError(msg)
def read(p):return json.loads(p.read_bytes())
def walk(x):
    if isinstance(x,dict):
        if 'request' in x and 'occurrence' in x and 'executable' in x['request']:yield x;return
        for v in x.values():yield from walk(v)
    elif isinstance(x,list):
        for v in x:yield from walk(v)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--binary',required=True);p.add_argument('--out',required=True);p.add_argument('--benchmark',action='store_true');p.add_argument('--numeric-checker',type=Path);p.add_argument('--durable-checkpoints',action='store_true');a=p.parse_args();binary=Path(a.binary).resolve();out=Path(a.out).resolve();need(ROOT not in out.parents and out!=ROOT,'write evidence outside source');os.environ['PYTHONDONTWRITEBYTECODE']='1';sys.dont_write_bytecode=True
    with tempfile.TemporaryDirectory(prefix='cg3-qualify-') as td:
        t=Path(td);archive=frozen_reference();need(sha(archive)==REF,'reference archive pin');zipfile.ZipFile(archive).extractall(t);r=t/'mosaic-cgre';msg=subprocess.check_output([sys.executable,'-B',str(r/'VERIFY.py')],text=True).strip();m2=r/'src/mosaic_cgre/optimization_data/Mosaic_CGRE_M2_R001.zip';need(sha(m2)==M2,'M2 pin');zipfile.ZipFile(m2).extractall(t);m=t/'CGRE_M2_R001';m2msg=subprocess.check_output([sys.executable,'-B',str(m/'VERIFY.py')],text=True).strip();sys.path[:0]=[str(r/'src'),str(r/'tests')]
        from mosaic_cgre import model,runtime as rt,verification as verify,checkpoint as cp
        from mosaic_cgre._reference import realize,check_precision
        from mosaic_cgre._reference.precision import Builder
        from test_runtime import model as fixture_model,subject,explicit,plan_req,guards,pins
        from test_checkpoint import fixture,rr
        def call(op,pins_,q):
            c=subprocess.run([str(binary),op,*pins_],input=model.canonical(q),capture_output=True,timeout=60)
            need(c.returncode==0,(op,c.stderr.decode()));v=json.loads(c.stdout);need(c.stdout==model.canonical(v)+b'\n','native output canonical bytes');return v
        check_rows=[];store_rows=[]
        def check_native(doc,receipt,label):
            if not a.numeric_checker:return
            checker=a.numeric_checker.resolve();z=subprocess.run([str(checker),model.digest(doc),model.digest(receipt['request']),receipt['receipt']],input=model.canonical({'document':doc,'receipt':receipt}),capture_output=True,timeout=60)
            need(z.returncode==0,(label,z.stderr.decode()));got=json.loads(z.stdout);need(z.stdout==model.canonical(got)+b'\n','checker canonical output');need(got['receipt']==receipt['receipt'] and got['authority_effect']=='NONE' and got['claim']==receipt['result']['standing'] and got['standing']==('HELD_NO_NUMERICAL_CLAIM' if got['claim']=='HELD' else 'POSITIVE_CLAIM_CHECKED'),(label,got));check_rows.append({'case':label,**got})
        def verify_args(v):return [v[k] for k in ('expected_root','expected_request_root','expected_head','expected_occurrence_root')]
        def compare(name,q,o,group):
            v=pins(q,o);expected=verify.replay(v);need(rt.execute(q)==o,(name,'frozen occurrence'))
            for op in ('execute','execute-specialized'):need(call(op,verify_args(v)[:2],q)==o,(name,op))
            need(call('replay',verify_args(v),v)==expected,(name,'symbolic replay'));
            for rule,receipt in o['guard_records'].items():
                g=q['executable']['guards'][rule];check_native(q['executable']['projection']['model']['expressions'][g['expression']],receipt,group+':'+name+':'+rule)
            return {'case':name,'group':group,'events':len(o['events']),'termination':o['termination'],'occurrence_root':o['occurrence_root'],'request_root':v['expected_request_root'],'replay':'PASS','native':'PASS','specialized':'PASS','frozen_independent':'PASS'}
        cases=[];d=m/'evidence/lab'
        for f in sorted(d.glob('*.composition.json')):cases.extend(x['verification_request'] for x in read(f)['graph']['paths'])
        w=read(d/'joint-witness.json');cases.extend(x['verification_request'] for x in w['composition']['paths']);cases.append(w['source_occurrence']);g=read(d/'digest-only-control.json');g=g.get('graph',g);cases.extend(x['verification_request'] for x in g['paths']);s=read(d/'specimens.json');cases.extend(x['verification_request'] for x in s['specimens']);cases.append(s['comparison']['actual_refusal']);cases.extend(read(r/'tests/fixtures/reference/occurrences.json'))
        need(len(cases)==43,'inherited R2 count');occ=[compare(str(i),v['request'],v['occurrence'],'R2_HISTORICAL') for i,v in enumerate(cases)];need(sum(x['events'] for x in occ)==306,'R2 historical events')
        for i,v in enumerate(walk(read(r/'tests/fixtures/applications/occurrences.json'))):occ.append(compare(str(i),v['request'],v['occurrence'],'APPLICATION'))
        # Authored ordinary boundary fixtures, distinct from historical denominator.
        extra=[];s=subject();extra.extend([('inactive',explicit(s,'C',[{'rule':'finish','match':{'x':'start'}}])),('missing',explicit(s,'B',[{'rule':'adapt','match':{'x':'missing'}}])),('bad-domain',explicit(s,'B',[{'rule':'adapt','match':{'other':'start'}}])),('guard-excluded',explicit(subject(guards=guards(8,8,-1,'field')),'B',[{'rule':'adapt','match':{'x':'start'}}]))]);m=fixture_model();m['relations']={'link':[['A','A']]};m['initial']['nodes']['other']='A';m['initial']['edges']=[['start','link','other']];extra.append(('dangling',explicit(subject(m),'B',[{'rule':'adapt','match':{'x':'start'}}])));m=fixture_model('counter');m['rules']['loop|dec+']['rhs']['nodes']['orphan']='cell:A';extra.append(('counter-orphan',explicit(subject(m),'pc:add1',[{'rule':'loop|dec+','match':{'p':'pc','r':'rootA','t':'A3','u':'A2'}}])));m=fixture_model();m['limits']['match_candidates']=1;extra.append(('budget',explicit(subject(m),'B',[{'rule':'adapt','match':{'x':'start'}}])));m=fixture_model();m['limits']['steps']=0;extra.append(('empty',plan_req(subject(m),'A')));m=fixture_model('counter');m['initial']['nodes']['pc']='pc:halt';extra.append(('terminal',explicit(subject(m),'pc:halt',[{'rule':'loop|dec+','match':{'p':'pc','r':'rootA','t':'A3','u':'A2'}}])))
        for name,q in extra:occ.append(compare(name,q,rt.execute(q),'BOUNDARY'))
        # Numerical strategies include rational, quadratic, transcendental enclosures and typed holds.
        b=Builder();zero=b.rat(0);one=b.rat(1);minus=b.rat(-1);a2=b.root('2');a3=b.root('3');a4=b.root('9/4');pi=b.pi();e0=b.exp(0);e1=b.exp('1/2');e2=b.exp('-1/2');near=b.op('sub',a2,b.rat('282842712474619/200000000000000')); # reduce the fraction to canonical below if needed
        exprs={'zero':zero,'rational-negative':b.rat('-7/9'),'sqrt2':a2,'sqrt3':a3,'rational-root':a4,'pi':pi,'exp0':e0,'exp-half':e1,'exp-minus-half':e2,'quadratic-product':b.op('mul',b.op('add',one,a2),b.op('sub',one,a2)),'quadratic-division':b.op('div',one,b.op('sub',one,a2)),'quadratic-negative':b.op('sub',b.rat('7/5'),a2),'division-zero':b.op('div',one,zero),'interval-zero':b.op('sub',a2,a2),'denominator-refinement':b.op('div',minus,near),'near-zero':near,'transcendental-composite':b.op('div',b.op('mul',pi,e1),e2)}
        numbers=[]
        for name,key in exprs.items():
            doc=b.document(key)
            for strategy,kind,bits,budget in [('field','exact',8,8),('field','sign',8,8),('interval','sign',8,8),('interval','sign',8,128),('interval','enclose',8,64)]:
                req={'kind':kind,'strategy':strategy,'bits':bits,'budget':budget};q={'document':doc,'request':req};ref=realize.execute(doc,req);got=call('numeric',[model.digest(q)],q);need(got==ref,(name,req,'numeric'));standing=check_precision.verify(doc,got,model.digest(realize.policy()),model.digest(doc),model.digest(req));check_native(doc,got,'numeric:'+name+':'+strategy+':'+kind+':'+str(budget));numbers.append({'case':name,'strategy':strategy,'kind':kind,'bits':bits,'budget':budget,'standing':standing,'receipt':got['receipt'],'reason':got['result'].get('reason')})
        # Real checkpoints, verified prefix and suffix plus budget exhaustion; not incremental physical resume.
        cqs=[]
        for name,s0 in [('reflection',None),('guarded',subject(guards=guards(8,128)))]:
            c,f=fixture(s0);cqs.append((name,c,rr(c,f)))
        c,f=fixture();cqs.append(('empty-suffix',c,{'checkpoint':c,'expected_checkpoint_root':c['checkpoint_root'],'goal_type':'B','actions':[]}))
        m=fixture_model();m['limits']['match_candidates']=3;s=subject(m);q=explicit(s,'B',[{'rule':'adapt','match':{'x':'start'}}]);c=cp.prepare(pins(q,rt.execute(q)));f=explicit(s,'C',q['actions']+[{'rule':'back','match':{'x':'n0'}}]);cqs.append(('work-budget',c,rr(c,f)))
        s=subject(fixture_model('counter'));f=plan_req(s,'pc:halt')
        for cut in (0,1,4,8,12,13):
            q=explicit(s,'pc:halt',f['actions'][:cut]);c=cp.prepare(pins(q,rt.execute(q)));cqs.append((f'counter-{cut}',c,rr(c,f)))
        checkpoints=[]
        for name,c,q in cqs:
            v=c['verified'];need(call('checkpoint-prepare',verify_args(v),v)==c,(name,'prepare'));cr={'checkpoint':c,'expected_checkpoint_root':c['checkpoint_root']};need(call('checkpoint-check',[c['checkpoint_root']],cr)==cp.check(cr),(name,'check'));ref=cp.resume(q);need(call('checkpoint-resume',[c['checkpoint_root'],model.digest(q)],q)==ref,(name,'resume'));checkpoints.append({'case':name,'prefix':ref['prefix_events'],'suffix':ref['suffix_events'],'root':ref['verified']['occurrence']['occurrence_root']})
            if a.durable_checkpoints:
                store=t/'checkpoint-store';store.mkdir(exist_ok=True);(store/'.pending-abandoned').write_bytes(b'ordinary unfinished staging file')
                args=[sys.executable,'-B',str(ROOT/'tools/checkpoint_store.py')];opts=['--store',str(store),'--binary',str(binary),'--binary-sha256',sha(binary),'--checkpoint-root',c['checkpoint_root']]
                def disk(op,raw=b'',extra=()):
                    z=subprocess.run([*args,op,*opts,*extra],input=raw,capture_output=True,timeout=120);need(z.returncode==0,(name,op,z.stderr.decode()));return json.loads(z.stdout)
                commit=disk('put',model.canonical(c));need(commit['standing']=='LOCAL_DURABLE_COMMIT','durable commit');need(disk('put',model.canonical(c))==commit,'idempotent commit');need(disk('get')==c,'reopen');need(disk('resume',model.canonical(q),['--resume-request-root',model.digest(q)])==ref,'durable resume');store_rows.append({'case':name,'checkpoint_root':c['checkpoint_root'],'occurrence_root':ref['verified']['occurrence']['occurrence_root'],'operations':4,'standing':'LOCAL_POSIX_ROUNDTRIP'})
        # Dense fixed identity rule: native full vs identity-specialized, both complete receipts.
        m=fixture_model();m.update(model_id='r3_identity_dense',types=['A'],relations={'x':[['A','A']]},expressions={},edits={},active=['r'],ceiling=['r']);ns={f'v{i:02}':'A' for i in range(24)};m['initial']={'nodes':ns,'edges':[[x,'x',y] for x in ns for y in ns]};g={'nodes':{'a':'A','b':'A'},'edges':[['a','x','b']]};m['rules']={'r':{'lhs':g,'rhs':copy.deepcopy(g)}};m['limits'].update(steps=64,states=64,match_candidates=100000);q=explicit(subject(m),'A',[{'rule':'r','match':{'a':'v00','b':'v01'}}]*64);o=rt.execute(q);occ.append(compare('dense-identity-64',q,o,'SPECIALIZATION'));v=pins(q,o)
        local=call('lower-local',verify_args(v)[:2],q);need(local['local_root']==model.digest({k:x for k,x in local.items() if k!='local_root'}),'local CEIR root');need(local['rules'][0]['identity_candidate']==1 and local['ordinals']['rule']==['r'] and local['rules'][0]['lhs_count']==2,'local CEIR operand correspondence');need(local['actions']==q['actions'] and local['obligations']==q['executable']['projection']['obligations'],'local CEIR carriage')
        benchmark=None
        if a.benchmark:
            e,m=rt.bind(q);certs=rt.guard_records(e,m)
            def prepared():
                s=rt.initial(m);head=rt.GENESIS;events=[];budget=rt.Budget(m['limits']['match_candidates']);start=model.digest(s);before=start
                for act in q['actions']:
                    budget.spend(1+len(act['match']));state,standing,reason,fresh=rt.step(e,m,s,act,certs);after=model.digest(state);body={'seq':len(events),'prev':head,'executable_root':e['executable_root'],'before':before,'after':after,'action':act,'standing':standing,'reason':reason,'fresh':fresh,'guard_root':None};head=model.digest(body);events.append(dict(body,receipt=head));s=state;before=after
                body={'schema':'mosaic.cgre.occurrence.v0.1','executable_root':e['executable_root'],'request_root':model.digest(q),'initial_root':start,'events':events,'guard_records':certs,'final':s,'final_root':before,'head':head,'match_work':budget.used,'termination':'GOAL_REACHED','authority_effect':'NONE'};return dict(body,occurrence_root=model.digest(body))
            arms={'frozen_python':lambda:rt.execute(q),'prepared_python':prepared,'native_full':lambda:call('execute',verify_args(v)[:2],q),'native_specialized':lambda:call('execute-specialized',verify_args(v)[:2],q)};trials={k:[] for k in arms}
            for i in range(5):
                ks=list(arms);ks=ks[i%4:]+ks[:i%4]
                for k in ks:
                    t0=time.perf_counter_ns();got=arms[k]();dt=time.perf_counter_ns()-t0;need(got==o,'timed correspondence');trials[k].append(dt)
            benchmark={'scope':'single 24-node 576-edge 64-action identity workload; full receipt readback; native cold subprocess; Python prepared excludes bind; not general speedup','trials_ns':trials,'median_ns':{k:int(statistics.median(v)) for k,v in trials.items()},'request_root':model.digest(q),'occurrence_root':o['occurrence_root'],'events':64}
        result={'independent_native_numeric':check_rows,'checker_binary_sha256':sha(a.numeric_checker.resolve()) if a.numeric_checker else None,'durable_checkpoints':store_rows,'authority_effect':'NONE','standing':'HOST_BOUNDED_INFORMATION_ONLY','reference_verifier':msg,'m2_verifier':m2msg,'binary_sha256':sha(binary),'host':platform.platform(),'occurrences':occ,'numerical':numbers,'checkpoints':checkpoints,'local_ceir':local,'benchmark':benchmark,'counts':{'historical':43,'historical_events':306,'applications':sum(x['group']=='APPLICATION' for x in occ),'boundary':len(extra),'specialization':1,'occurrences':len(occ),'events':sum(x['events'] for x in occ),'numeric':len(numbers),'checkpoint_cases':len(checkpoints),'checkpoint_operations':3*len(checkpoints)}}
        out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(json.dumps(result['counts'],sort_keys=True));print('PASS: native full + specialized + symbolic replay + independent frozen verification; no authority effect')
if __name__=='__main__':main()
