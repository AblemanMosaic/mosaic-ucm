"""Independent workload expectations and frozen test inputs."""
import random,itertools
M=2**32
ok=lambda x:{'status':'OK','value':x}
refuse=lambda x:{'status':'REFUSED','reason':x}
def oracle(n,v):
    if n=='line_count':
        k=v['size'];b=bytes(v['buf'][:k]);return refuse('PRECONDITION_main') if k>8 else ok(b.count(b'\n')+int(bool(b) and not b.endswith(b'\n')))
    if n=='vector_map':return ok([(x*v['factor'])&255 for x in v['buf']])
    if n=='lookup':
        i=v['index'];a=v['data'];return refuse('INDEX_RANGE') if i>=4 else ok(a[:i]+[v['replacement']]+a[i+1:])
    if n=='dot_product':return ok(sum(a*b for a,b in zip(v['left'],v['right']))%M)
    if n=='division_contract':
        if not v['enabled']:return ok(0)
        if not v['y']:return refuse('PRECONDITION_quotient')
        r=v['x']//v['y'];return ok(r) if r<1000 else refuse('POSTCONDITION_quotient')
    if n=='bitmix':
        if v['n']>=32:return refuse('SHIFT_RANGE')
        x=v['x']^((v['x']<<v['n'])%M);return ok(x^(x>>13))
    if n=='independent_values':return ok(True) if v['index']<4 else refuse('PRECONDITION_main')
    if n=='ordered_refusal':
        if not v['divisor']:return refuse('DIVISION_BY_ZERO')
        if v['index']>=2:return refuse('INDEX_RANGE')
        return ok((v['x']//v['divisor']+[v['x'],1][v['index']])%M)
    if n=='boolean_mask':
        x=v['x'];y=v['y'];a=0
        for q in v['mask']:a=(a|(x&(255-y))) if q else ((a+x%7)%256)
        return ok(a)
    if n=='zero_fold':return ok(v['x'])
    raise ValueError(n)
def cases(n):
    r=random.Random('mcct-structured-t1-v1:'+n);u=lambda k:r.randrange(1<<k);vec=lambda k,w:[u(w) for _ in range(k)]
    if n=='line_count':return [{'buf':list(p)+[10]*(8-k),'size':k} for k in range(9) for p in itertools.product([10,65],repeat=k)]+[{'buf':vec(8,8),'size':k} for k in (9,10,M-1)]
    if n=='vector_map':return [{'buf':[0,1,2,127,128,253,254,255],'factor':k} for k in (0,1,2,31,33,255,256,65535)]+[{'buf':vec(8,8),'factor':u(16)} for _ in range(64)]
    if n=='lookup':return [{'data':vec(4,16),'index':i,'replacement':x} for i in (0,1,2,3,4,M-1) for x in (0,1,65535)]
    if n=='dot_product':return [{'left':a,'right':b} for a,b in (([0]*4,[65535]*4),([65535]*4,[65535]*4),([1,2,3,4],[5,6,7,8]))]+[{'left':vec(4,16),'right':vec(4,16)} for _ in range(64)]
    if n=='division_contract':return [{'x':x,'y':y,'enabled':v} for x in (0,1,999,1000,M-1) for y in (0,1,2,M-1) for v in (False,True)]
    if n=='bitmix':return [{'x':x,'n':k} for x in (0,1,0x80000000,M-1) for k in (0,1,8,31,32,M-1)]+[{'x':u(32),'n':r.randrange(36)} for _ in range(64)]
    if n=='independent_values':return [{'buf':vec(4,8),'index':i,'replacement':x} for i in (0,1,2,3,4,M-1) for x in (0,1,255)]
    if n=='ordered_refusal':return [{'x':x,'divisor':y,'index':i} for x in (0,1,999,M-1) for y in (0,1,2,M-1) for i in (0,1,2,M-1)]
    if n=='boolean_mask':return [{'mask':list(m),'x':x,'y':y} for m in itertools.product((False,True),repeat=4) for x,y in ((0,0),(255,0),(255,255),(123,24))]
    if n=='zero_fold':return [{'x':x} for x in (0,1,255,256,65535)]
    raise ValueError(n)
