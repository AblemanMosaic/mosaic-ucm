"""Host execution of freshly generated x86 code; no arbitrary binary loader API.
Run this lane in a separate process for crash/timeout isolation, not a sandbox.
"""
import ctypes as C,mmap,platform,sys
from mcct.model import need
from .lower import compile_portable
from ..native.machine import SENTINEL

class Host:
    def __init__(self,raw):
        need(sys.platform=='linux' and platform.machine()=='x86_64','HOST_X86_LINUX_REQUIRED');self.artifact=compile_portable(raw,'x86_64_sysv');code=self.artifact['code'];self.map=mmap.mmap(-1,len(code),prot=mmap.PROT_READ|mmap.PROT_WRITE);self.map.write(code);addr=C.addressof(C.c_char.from_buffer(self.map));libc=C.CDLL(None,use_errno=True);libc.mprotect.argtypes=[C.c_void_p,C.c_size_t,C.c_int];libc.mprotect.restype=C.c_int;need(libc.mprotect(addr,len(code),mmap.PROT_READ|mmap.PROT_EXEC)==0,'RX_MEMORY');ptr=C.POINTER(C.c_uint32);self.fn=C.CFUNCTYPE(C.c_uint32,ptr,C.c_uint32,ptr,C.c_uint32)(addr)
    def run(self,words,ni,no,*,input_length=None,output_length=None):
        need(len(words)==ni and all(type(v) is int and 0<=v<2**32 for v in words) and 0<=ni<=256 and 1<=no<=32,'WORD_ABI');guard=0x1b2c3d4e;I=(C.c_uint32*(ni+2))(guard,*words,guard);O=(C.c_uint32*(no+2))(guard,*([SENTINEL]*no),guard);p=lambda a:C.cast(C.byref(a,4),C.POINTER(C.c_uint32));status=self.fn(p(I),ni if input_length is None else input_length,p(O),no if output_length is None else output_length);need(list(I)==[guard,*words,guard] and O[0]==O[-1]==guard,'HOST_BUFFER_CANARY');v=list(O)[1:-1];need(not status or v==[SENTINEL]*no,'HOST_REFUSAL_PUBLICATION');return {'status_code':status,'words':v,'input_unchanged':True,'buffer_canaries_intact':True}
    def close(self):self.fn=None;self.map.close()


def range_checks(abi,words,machine):
    from ..model import vector,UINT
    obs=[];offset=0
    for p in abi['params']:
        t=p['type'];v=vector(t);base=v[0] if v else t
        if base!='u32':
            w=words.copy();w[offset]=2 if base=='bool' else 1<<UINT[base];obs.append(machine.run(w,len(w),abi['output_words']))
        offset+=v[1] if v else 1
    return obs
