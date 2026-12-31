"""UCM rc2 public replay and optional interactive Windows desktop court."""
import os, sys, subprocess, hashlib, json, tempfile, time, uuid, ctypes
from pathlib import Path
B = Path(__file__).resolve().parent
R = B.parent
A = R / 'examples/calculator'
sys.path[:0] = [str(B), str(A), str(R/'ucm-r085/src')]
def sha(b): return hashlib.sha256(b).hexdigest()
def read(path): return json.loads(path.read_bytes())
def need(ok, code):
    if not ok: raise ValueError(code)

def verify():
    pins = (R/'SHA256SUMS').read_text(encoding='utf8').splitlines()
    actual = {p.relative_to(R).as_posix() for p in R.rglob('*') if p.is_file()}
    need(len(pins)+1 == len(actual) and actual == {'SHA256SUMS'} | {s[66:] for s in pins}, 'TREE')
    for step,row in enumerate(pins,1):
        if step%500==0: print('Checking files',step,'of',len(pins),flush=True)
        need(sha((R/row[66:]).read_bytes()) == row[:64], 'DIGEST')
    return len(pins)

def run(folder,*args):
    p = subprocess.run([sys.executable,'-B',*args],cwd=folder,capture_output=True,
        timeout=180,env={k:v for k,v in os.environ.items() if not k.upper().startswith('PYTHON')}|{'PYTHONNOUSERSITE':'1'})
    if p.returncode:
        print(p.stderr[-600:].decode(errors='replace'))
        raise ValueError('SUBPROCESS_'+args[-1])
    return p.stdout

def emit(case, **fields):
    row=dict(case='rc2.'+case, **fields)
    body=json.dumps(row,sort_keys=True,separators=(',',':')).encode()
    with log.open('ab') as stream:
        stream.write(json.dumps(dict(row,record_sha256=sha(body)),sort_keys=True).encode()+b'\n')
        stream.flush()
        os.fsync(stream.fileno())
    print(case,fields.get('status',fields.get('projection','')),flush=True)

def portable():
    count=verify()
    from ucm.program_graph import validate_program_graph
    from ucm.pippi_constitution import build_constitutional_standards_atlas
    from uclop.canonical import root
    graph=validate_program_graph(read(B/'PROGRAM-GRAPH.json'))
    ic=graph['instance_configuration']
    need(graph['graph_root']=='0e5c9cd9b74866f2094db0c9656eec3f00a7867a09ccec7a462da906070476b5' and
         ic['journal_head_root']==root(read(B/'OPEN.json')) and
         ic['standards_root']==build_constitutional_standards_atlas()['atlas_root'],'GRAPH')
    orient=json.loads(run(R/'ucm-r085/src','-m','ucm.cli','orient'))
    need(orient['authority_effect']=='NONE','ORIENT')
    emit('identity',status='PASS',files=count,graph=graph['graph_root'],version='0.3.0-rc2')
    result=run(R/'federation-kit/subject/federation','provider_cli.py','--provider','CCO','--distribution','..','discover')
    import check, payload, ccp_vector as c
    offer=read(A/'offer.json')
    model=read(A/'model/AMCAS-CONTRACT.json')
    cco=read(A/'coverage/CCO.json')
    need(b'CCO' in result and model['application']['id']==offer['application']=='MOSAIC.CALCULATOR'
        and cco['product']==payload.HASH and cco['target']=='MOSAICOS_HOSTED_WIN64'
        and cco['authority_effect']=='NONE' and cco['admitted'] is False,'CCO')
    import bindings
    emit('classification',status='PASS',**bindings.verify(A))
    emit('cco',status='PASS',discovery=sha(result),edges=len(cco['edges']))
    verdict=check.test()
    need(verdict['receipt']=='BYTES_MATCH' and verdict['roles']==14 and offer['edition']=='r030-fix1'
        and offer['artifacts']['archive']==c.SUBJECT_ROOT,'RECEIVE')
    emit('receive',status='PASS',archive=c.SUBJECT_ROOT,roles=14,simulation=verdict)
    v=c.fixture()
    need(v['decision']['decision']=='ADMIT','READ_ONLY_VECTOR')
    swapped=c.evaluate_current_admissibility(current_use_snapshot=v['use'],evidence_snapshot=v['evidence'],
        jurisdiction_profile=v['profile'],enforcement_perimeter=v['perimeter'],correspondence=v['correspondence'],
        **dict(v['anchors'],expected_subject_root='0'*64))
    need(swapped['decision']!='ADMIT' and 'SUBJECT_ANCHOR_MISMATCH' in str(swapped),'SWAP')
    emit('policy',status='PASS',scope='OFFLINE_READ_ONLY_VECTOR',swap=swapped['decision'],reason='SUBJECT_ANCHOR_MISMATCH')
    return offer

def permit(answer, expected, granted, used):
    if answer != 6 or granted != expected or used: raise ValueError('NO_GRANT')

def desktop(offer):
    import lifecycle as life, payload
    from ctypes import wintypes as w
    user=ctypes.WinDLL('user32',use_last_error=True)
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    callback=ctypes.WINFUNCTYPE(w.BOOL,w.HWND,w.LPARAM)
    user.GetWindowThreadProcessId.argtypes=[w.HWND,ctypes.POINTER(w.DWORD)]
    user.IsWindowVisible.argtypes=[w.HWND]
    user.EnumWindows.argtypes=[callback,w.LPARAM]
    user.MessageBoxW.argtypes=[w.HWND,w.LPCWSTR,w.LPCWSTR,w.UINT]
    rid=uuid.uuid4().hex
    ctx=dict(request_id=rid,actor='interactive-operator',workspace='disposable-win64',deployment='rc2-refresh1',
        session=rid,generation=rid,profile_id='temporary-'+rid,handler_sha256=sha(Path(__file__).read_bytes()),
        dependencies={k:'local-reference-only' for k in offer['dependencies']},rollback='discard-temporary-profile',
        jurisdiction='local-operator-only',limits=dict(processes=1,instances=1,memory_bytes=268435456,
        cpu_ms=120000,wall_ms=300000,disk_bytes=16777216))
    pin=sha((A/'offer.json').read_bytes())
    plan=life.plan(dict(offer=offer,receipt='BYTES_MATCH',offer_sha256=pin,revision=pin),ctx)
    events=[]
    def event(kind,**fields):
        events.append(dict(request_id=rid,intent=plan['intent'],event_id=str(len(events)),kind=kind,**fields))
        emit('event',event=events[-1],projection=life.project(plan,events)['status'])
    for args in [(7,'a','a',False),(6,'a','b',False),(6,'a','a',True)]:
        try: permit(*args)
        except ValueError as err: need(str(err)=='NO_GRANT','GRANT_REASON')
        else: raise ValueError('GRANT_CHECK')
    event('PENDING')
    answer=user.MessageBoxW(None,'Open Calculator r030-fix1 once in a temporary Windows folder? This runs a native app as you, without an OS sandbox. Try 2 + 3, then close it normally within five minutes. No installation or MosaiCOS registration.','UCM rc2 | Local operator consent',0x124)
    if answer!=6:
        event('DENIED')
        raise ValueError('DECLINED')
    grant=life.digest(plan)
    permit(answer,life.digest(plan),grant,False)
    event('ADMITTED',decision_ref=grant)
    with tempfile.TemporaryDirectory(prefix='UCM-Calc-') as td:
        folder=Path(td)
        for role,name in payload.NAMES.items():
            b=(A/role/name).read_bytes()
            need(sha(b)==plan['payload'][role],'STAGE')
            (folder/name).write_bytes(b)
        exe=folder/payload.NAMES['product']
        env={k:v for k,v in os.environ.items() if not k.upper().startswith(('MOSAIC','PYTHON'))}
        env.update(APPDATA=td,LOCALAPPDATA=td,USERPROFILE=td,TEMP=td,TMP=td)
        claim=log.with_suffix('.claim')
        with claim.open('xb') as fp:
            fp.write(json.dumps(plan,sort_keys=True).encode());fp.flush();os.fsync(fp.fileno())
        event('CLAIMED',decision_ref=grant,reservation_ref=rid)
        need(life.project(plan,events)['status']=='UNCERTAIN','NO_RETRY')
        emit('consent',status='PASS',request=rid,intent=plan['intent'])
        need(all(sha((folder/n).read_bytes())==plan['payload'][k] for k,n in payload.NAMES.items()),'USE_DRIFT')
        proc=subprocess.Popen([str(exe)],cwd=folder,env=env)
        try:
            handle=w.HANDLE(int(proc._handle))
            times=[w.FILETIME() for _ in range(4)]
            need(kernel.GetProcessTimes(handle,*map(ctypes.byref,times)),'BIRTH')
            created=(times[0].dwHighDateTime<<32)+times[0].dwLowDateTime
            path=ctypes.create_unicode_buffer(32768)
            need(kernel.QueryFullProcessImageNameW(handle,0,path,ctypes.byref(w.DWORD(len(path)))) and
                Path(path.value).samefile(exe) and sha(exe.read_bytes())==payload.HASH,'IMAGE')
            inst={k:plan[k] for k in ('session','workspace','generation','deployment','profile_id','application')}
            inst.update(pid=proc.pid,created=created,image=payload.HASH)
            event('STARTED',instance=inst)
            windows=[]
            @callback
            def visit(hwnd,_):
                pid=w.DWORD()
                user.GetWindowThreadProcessId(hwnd,ctypes.byref(pid))
                if pid.value==proc.pid and user.IsWindowVisible(hwnd): windows.append(hwnd)
                return True
            for _ in range(200):
                user.EnumWindows(visit,0)
                if windows or proc.poll() is not None: break
                time.sleep(.05)
            need(windows and proc.poll() is None,'NO_WINDOW')
            obs=dict(instance=inst,hwnd=windows[0],hwnd_owner_verified=True)
            need(life.project(plan,events,obs)['status']=='WINDOW_OBSERVED','OBSERVATION')
            emit('window',status='PASS',observation=obs,semantics='UNVERIFIED')
            code=proc.wait(timeout=300)
            print('Calculator exit',code,flush=True)
            emit('process_exit',status='OBSERVED',exit_code=code,hex_code='0x%08X'%(code&0xffffffff),instance=inst,request=rid)
            if code:
                event('FAILED',receipt=life.digest(dict(instance=inst,exit_code=code)),no_remaining_process=True)
                raise ValueError('NONZERO_EXIT')
            event('EXITED',instance=inst,receipt=life.digest(dict(instance=inst,exit_code=code)))
            need(life.project(plan,events)['status']=='EXITED' and life.project(plan,events[:-1])['status']=='UNCERTAIN','RECOVERY')
            emit('exit',status='PASS',exit_code=code,request=rid,dispatches=1)
        finally:
            if proc.poll() is None:
                proc.terminate();proc.wait(timeout=10)

if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=3 or sys.argv[1] not in ('--portable','--operator'): raise SystemExit(2)
    log=Path(sys.argv[2]).resolve()
    log.touch(exist_ok=False)
    try:
        offer=portable()
        if sys.argv[1]=='--operator':
            need(sys.platform=='win32','WINDOWS_REQUIRED')
            result=run(R,str(A/'build_windows.py'))
            need(b'OPT003_SELF_TEST_PASS 6/6' in result,'NATIVE')
            emit('native',status='PASS',scope='OPT003')
            desktop(offer)
        verify()
        emit('result',status='PASS',scope=sys.argv[1],independent_review=False,authority_effect='NONE')
    except Exception as e:
        emit('result',status='HOLD',error=type(e).__name__,detail_sha256=sha(str(e).encode()))
        raise
