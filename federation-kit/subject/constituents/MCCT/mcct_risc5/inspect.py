"""Read ELF structures independently of the direct writer, extract exact function bytes."""
import struct
from .model import need

def function(data,machine,kind):
    need(len(data)>=64 and data[:7]==b'\x7fELF\x02\x01\x01','ELF_HEADER')
    typ,m,ver,entry,ph,sh,flags,hs,ps,pn,ss,sn,st=struct.unpack_from('<HHIQQQIHHHHHH',data,16)
    need(typ==kind and m==machine and ver==1 and hs==64 and ss==64 and 0<sn<=128 and 0<st<sn and sh+64*sn<=len(data),'ELF_LAYOUT')
    need(flags==0,'ABI_FLAGS') # AAPCS64 and RV64IM LP64 soft-float
    secs=[struct.unpack_from('<IIQQQQIIQQ',data,sh+64*i) for i in range(sn)]
    def contents(s):
        need(s[4]+s[5]<=len(data),'SECTION_RANGE');return data[s[4]:s[4]+s[5]]
    def string(s,off):
        need(0<=off<len(s),'STRING_RANGE');end=s.find(b'\0',off);need(end>=off,'STRING_END');return s[off:end]
    names=contents(secs[st]);found=[];relocs=0
    for s in secs:
        if s[1] in (4,9):relocs+=s[5]//s[9] if s[9] else 1
        if s[1]!=2:continue
        need(s[9]==24 and s[5]%24==0 and 0<s[6]<sn,'SYMBOL_TABLE');strings=contents(secs[s[6]])
        for off in range(0,s[5],24):
            nm,info,other,si,val,size=struct.unpack_from('<IBBHQQ',contents(s),off)
            if string(strings,nm)!=b'mcct_eval':continue
            need(info==0x12 and 0<si<sn and size>0 and other&3==0,'FUNCTION_SYMBOL');sec=secs[si];need(sec[2]&6==6 and not sec[2]&1 and string(names,sec[0])==b'.text','FUNCTION_SECTION');start=val-sec[3];need(start>=0 and start+size<=sec[5],'FUNCTION_BOUND');found.append((contents(sec)[start:start+size],val,size))
    need(len(found)==1,'FUNCTION_COUNT');code,addr,size=found[0];loads=0;entry_in_rx=False
    if kind==1:need(ph==pn==entry==0 and relocs==0,'REL_OBJECT_CLOSURE')
    else:
        need(ps==56 and 0<pn<=128 and ph+pn*ps<=len(data),'PROGRAM_HEADERS')
        for i in range(pn):
            k,f,o,va,pa,fs,ms,al=struct.unpack_from('<IIQQQQQQ',data,ph+i*ps)
            need(o+fs<=len(data) and fs<=ms,'SEGMENT_RANGE');need(k not in (2,3),'DYNAMIC_DEPENDENCY')
            if k==1:
                loads+=1;need(f&3!=3,'WRITABLE_EXECUTABLE');entry_in_rx|=bool(f&1 and va<=entry<va+fs)
            if k==0x6474e551:need(not f&1,'EXECUTABLE_STACK')
        need(loads and entry_in_rx,'ENTRYPOINT')
    return code,{'machine':m,'kind':kind,'abi_flags':flags,'function_address':addr,'function_bytes':size,'relocations':relocs,'load_segments':loads,'entry':entry}
