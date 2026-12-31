"""Bounded linked Wasm v1 code-body witness. No Wasm interpreter here; Node validates/executes."""
from mcct_common import need,digest

def regions(raw,wanted):
    need(raw[:8]==b'\x00asm\x01\x00\x00\x00','WASM_HEADER');pos=8;sections={};
    def leb(buf,p):
        v=0
        for i in range(5):
            need(p<len(buf),'WASM_LEB');b=buf[p];p+=1;v|=(b&127)<<(7*i)
            if b<128:
                need(v<2**32,'WASM_LEB_RANGE');return v,p
        raise ValueError('WASM_LEB_BOUND')
    while pos<len(raw):
        k=raw[pos];n,p=leb(raw,pos+1);end=p+n;need(end<=len(raw),'WASM_SECTION');
        if k:need(k not in sections,'WASM_DUP_SECTION');sections[k]=(p,end)
        pos=end
    if 2 in sections:
        p,end=sections[2];n,p=leb(raw,p);need(n==0 and p==end,'WASM_IMPORTS_UNSUPPORTED')
    p,end=sections[3];n,p=leb(raw,p)
    for _ in range(n):_,p=leb(raw,p)
    need(p==end,'WASM_FUNCTION_SECTION');p,end=sections[10];count,p=leb(raw,p);need(count==n,'WASM_CODE_COUNT');bodies=[]
    for _ in range(count):
        size,p=leb(raw,p);need(size>0 and p+size<=end,'WASM_BODY');bodies.append({'file_offset':p,'size_bytes':size,'region_sha256':digest(raw[p:p+size]),'metric':'WASM_CODE_BODY_BYTES_INCLUDING_LOCALS_AND_END'});p+=size
    need(p==end,'WASM_CODE_END');p,end=sections[7];n,p=leb(raw,p);exports={}
    for _ in range(n):
        l,p=leb(raw,p);need(p+l<end,'WASM_EXPORT_NAME');name=raw[p:p+l].decode('utf8');p+=l;k=raw[p];i,p=leb(raw,p+1)
        if name in wanted:need(k==0 and i<len(bodies) and name not in exports,'WASM_EXPORT_FUNC');exports[name]={**bodies[i],'function_index':i}
    need(p==end and set(exports)==set(wanted),'WASM_EXPORT_COVERAGE');return exports
