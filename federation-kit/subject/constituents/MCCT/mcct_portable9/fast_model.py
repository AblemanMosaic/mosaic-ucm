"""Accelerated bounded execution of the inherited *byte-decoded* ISA subset.
Not an independent decoder, full ISA emulator, loader, or target execution.
"""
import ctypes as C
import struct, subprocess, sys, platform
from pathlib import Path
from mcct_portable5 import model
ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path(__file__).with_suffix('.c')
OPS='ret call jmp auipc jalr cmp cond branch imm shli movz movk load store bload bstore syscall add sub mul and or xor sll srl'.split()
class Ins(C.Structure):
    _fields_=[(n,C.c_int64) for n in ('op','a','b','c','d')]
class Result(C.Structure):
    _fields_=[(n,C.c_uint64) for n in ('steps','reads','writes','depth','stack','exit_code','size')]+[('trace',C.c_ubyte*32)]

def build(out,compiler='gcc'):
    if sys.byteorder!='little' or sys.platform!='linux':raise ValueError('MODEL_HOST_REQUIRED')
    if compiler not in ('gcc','clang'):raise ValueError('COMPILER')
    cmd=[compiler,'-std=c11','-O3','-Wall','-Wextra','-Werror','-fPIC','-shared',str(SOURCE),'-lcrypto','-o',str(out)]
    p=subprocess.run(cmd,capture_output=True,timeout=90)
    if p.returncode:raise ValueError('MODEL_BUILD:'+p.stderr.decode(errors='replace'))
    return {'argv':cmd,'compiler':subprocess.check_output([compiler,'--version'],text=True).splitlines()[0],'stderr':p.stderr.decode(),'returncode':p.returncode}

class Engine:
    def __init__(self,lib):
        self.lib=C.CDLL(str(Path(lib).resolve()));self.fn=self.lib.mcct_model
        self.fn.argtypes=[C.POINTER(Ins),C.c_uint64,C.c_int,*([C.c_uint64]*3),C.c_void_p,C.c_uint64,C.c_void_p,*([C.c_uint64]*3),C.POINTER(Result)]
        self.fn.restype=C.c_int
    def process(self,target,elf):return Process(self,target,elf)
class Process:
    def __init__(self,engine,target,elf):
        self.engine=engine;self.target=target;self.code,self.meta=model.inspect(elf,target)
        ins=model.decode(target,self.code)
        self.ins=(Ins*len(ins))(*(Ins(OPS.index(op),*args) for op,args in ins))
    def run(self,raw,returns,max_steps=500_000_000,chunk=4096):
        if type(raw) is not bytes or returns not in ('u64','rec_ru') or not 0<max_steps<=1_000_000_000 or not 0<chunk<=524288:raise ValueError('MODEL_REQUEST')
        m=self.meta;buf=C.create_string_buffer(m['data_bytes']);r=Result()
        rc=self.engine.fn(self.ins,len(self.ins),self.target=='aarch64',m['entry'],m['data_address'],m['data_bytes'],raw,len(raw),buf,len(buf),max_steps,chunk,C.byref(r))
        if rc<0:raise ValueError('ACCELERATED_MODEL_FAILURE:'+str(rc))
        if rc==1:out={'status':'MODEL_HELD','reason':'STEP_LIMIT'};ex=None
        elif rc==0:
            ex=r.exit_code
            if ex==0:
                b=C.string_at(buf,r.size)
                if returns=='u64' and len(b)!=8:raise ValueError('OUTPUT_SHAPE')
                out={'status':'COMPUTED',**({'value':int.from_bytes(b,'little')} if returns=='u64' else {'output_hex':b.hex()})}
            else:
                if ex not in model.STOPS or r.size:raise ValueError('REFUSAL_OUTPUT')
                s,k=model.STOPS[ex];out={'status':s,'reason':k}
        else:raise ValueError('MODEL_RETURN')
        return {'outcome':out,'steps':r.steps,'trace_sha256':bytes(r.trace).hex(),'read_calls':r.reads,'write_calls':r.writes,'max_call_nesting':r.depth,'stack_bytes':r.stack,'exit_code':ex}
