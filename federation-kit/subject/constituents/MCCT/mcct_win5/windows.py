"""Windows x64 target replay. Not exercised on the Linux builder.
Each child builds and loads its own exact fixed-roster DLL; no archive DLL is executed.
"""
import ctypes as C
import json,os,platform,struct,subprocess,sys
from pathlib import Path
from mcct_general2 import source_oracle as oracle
from mcct_lift5 import lift,campaign as old
from . import campaign as c,emit,inspect

def host():
    c.need(sys.platform=='win32' and platform.machine().lower() in ('amd64','x86_64') and struct.calcsize('P')==8,'NATIVE_WINDOWS_X64_PYTHON_REQUIRED')

class RuntimeFunction(C.Structure):
    _fields_=[('begin',C.c_uint32),('end',C.c_uint32),('unwind',C.c_uint32)]

def worker(name,d):
    host();roster=c.load(c.FIX/'roster.json');c.need(name in roster,'FIXED_ROSTER');raw=(c.FIX/(name+'.c')).read_bytes();art,m=c.artifacts(raw,d);a=m['arity'];hl=art['lifted.hlir'];p=oracle.check_sources([hl],lift.config(a));code,un,meta=inspect.read_pe(art['kernel.dll']);lib=C.WinDLL(str((d/'kernel.dll').resolve()));fn=lib.mcct_eval
    ptr=C.POINTER(C.c_uint64);fn.argtypes=[ptr,C.c_uint64,ptr];fn.restype=C.c_uint32
    addr=C.cast(fn,C.c_void_p).value;base=int(lib._handle);c.need(addr==base+meta['export_rva'],'LOADER_EXPORT_RVA')
    c.need(C.string_at(addr,len(code))==code,'LOADED_CODE_BYTES');c.need(C.string_at(base+meta['unwind_rva'],8)==un,'LOADED_UNWIND_BYTES')
    lookup=C.WinDLL('ntdll').RtlLookupFunctionEntry;lookup.argtypes=[C.c_uint64,C.POINTER(C.c_uint64),C.c_void_p];lookup.restype=C.POINTER(RuntimeFunction);ib=C.c_uint64();rf=lookup(addr+7,C.byref(ib),None);c.need(bool(rf),'UNWIND_LOOKUP');rf=rf.contents;c.need(ib.value==base and (rf.begin,rf.end,rf.unwind)==(meta['export_rva'],meta['export_rva']+len(code),meta['unwind_rva']),'RUNTIME_FUNCTION_CORRESPONDENCE')
    cases=[]
    def add(i,args,count,nulls,expected):cases.append((i,args,count,nulls,expected))
    for i,inp in enumerate(roster[name]):add('kernel:'+str(i),inp,a,0,c.abi_expected(oracle.execute(p,struct.pack('<'+'Q'*a,*inp))))
    z=[0]*a
    add('arity-over',z,a+1,0,c.result(2,c.SENTINEL));add('arity-before-null',z,a+1,3,c.result(2,c.SENTINEL));add('null-output',z,a,2,c.result(3,c.SENTINEL))
    if a:add('arity-under',z,a-1,0,c.result(2,c.SENTINEL));add('null-input',z,a,1,c.result(3,c.SENTINEL))
    else:add('zero-arity-null-input',z,0,1,c.abi_expected(oracle.execute(p,b'')))
    rows=[]
    for i,args,count,nulls,expected in cases:
        av=(C.c_uint64*6)(0x2468ace02468ace0,*args,*([0]*(4-len(args))),0x13579bdf13579bdf);before=list(av);ov=(C.c_uint64*3)(0x9876543212345678,c.SENTINEL,0x123456789abcdef0)
        ap=None if nulls&1 else C.cast(C.byref(av,8),ptr);op=None if nulls&2 else C.cast(C.byref(ov,8),ptr);status=fn(ap,count,op);obs={'status':int(status),'output':ov[1],'guards_intact':list(av)==before and ov[0]==0x9876543212345678 and ov[2]==0x123456789abcdef0};e={k:v for k,v in expected.items() if k!='register_mask'};rows.append({'id':i,'args':args,'count':count,'nulls':nulls,'expected':e,'observed':obs,'match':obs==e})
    r={'program':name,'dll':c.blob(art['kernel.dll']),'loaded_base':base,'runtime_function_lookup':'PASS','cases':rows,'status':'PASS_BOUNDED' if all(r['match'] for r in rows) else 'HELD'};c.save(d/'windows-result.json',r);return r

def qualify(d,authorized):
    host();c.need(authorized,'FIXTURE_AUTHORIZATION_REQUIRED');d.mkdir(parents=True,exist_ok=False);c.save(d/'environment.json',{'system':platform.platform(),'machine':platform.machine(),'python':sys.version,'source_manifest':c.blob((c.ROOT/'SHA256SUMS').read_bytes()),**c.BOUND});rows=[]
    for n in sorted(c.load(c.FIX/'roster.json')):
        try:
            proc=subprocess.run([sys.executable,'-B','-m','mcct_win5.windows','--worker',n,str((d/n).resolve())],cwd=c.ROOT,capture_output=True,timeout=60);r={'program':n,'returncode':proc.returncode,'stdout_hex':proc.stdout.hex(),'stderr_hex':proc.stderr.hex()}
            if (d/n/'windows-result.json').exists():r['result']=c.load(d/n/'windows-result.json')
        except subprocess.TimeoutExpired:r={'program':n,'returncode':None,'error':'TIMEOUT'}
        rows.append(r);c.save(d/'occurrences.json',rows)
    passed=[r for r in rows if r['returncode']==0 and r.get('result',{}).get('status')=='PASS_BOUNDED'];s={'status':'PASS_BOUNDED' if len(passed)==len(rows) else 'HELD','native_windows_programs':len(passed),'requested_programs':len(rows),'native_windows_cases':sum(len(r['result']['cases']) for r in passed),'register_canaries':'NOT_RUN_ON_WINDOWS','unwind_lookup':'OBSERVED_FOR_PASSING_PROGRAMS','exception_unwind_execution':'NOT_RUN',**c.BOUND};c.save(d/'summary.json',s);old.seal(d);return s

if __name__=='__main__':
    try:
        c.need(len(sys.argv)==4 and sys.argv[1]=='--worker','WORKER_USAGE');r=worker(sys.argv[2],Path(sys.argv[3]));print(json.dumps({'status':r['status']}));raise SystemExit(0 if r['status']=='PASS_BOUNDED' else 2)
    except (ValueError,OSError,RuntimeError,KeyError) as e:print(json.dumps({'status':'HELD','reason':str(e)}));raise SystemExit(2)
