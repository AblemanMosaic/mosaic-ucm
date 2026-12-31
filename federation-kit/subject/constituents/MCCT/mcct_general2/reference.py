"""Tree-execution witness for the checked IR. Independent of C lowering/runtime.
Checked IR witness, distinct from independent source oracle.
"""
MASK=(1<<64)-1
class Stop(Exception):
    def __init__(self,status,reason):self.outcome={'status':status,'reason':reason}
def refused(reason):raise Stop('REFUSED',reason)
def held(reason):raise Stop('RESOURCE_HELD',reason)

def evaluate(image,raw):
    limits=image['config']['limits'];mods={o['module']:o for o in image['objects']};fuel=limits['fuel'];depth=0;cells=0;heap=[]
    if type(raw) is not bytes or len(raw)>limits['input_max']:return {'status':'INPUT_REFUSED','reason':'INPUT_LIMIT'}
    def invoke(m,f,args):
        nonlocal depth
        if depth>=limits['call_depth']:held('CALL_DEPTH')
        depth+=1;fn=mods[m]['functions'][f]
        try:return ev(fn['body'],dict(zip((n for n,t in fn['params']),args)))
        finally:depth-=1
    def array(r):return heap[r-1]
    def allocate(n):
        nonlocal cells
        if n>limits['heap_cells']-cells:held('HEAP_CELLS')
        if len(heap)>=limits['allocations']:held('ALLOCATIONS')
        heap.append([0]*n);cells+=n;return len(heap)
    def ev(e,env):
        nonlocal fuel,cells
        if fuel==0:held('FUEL')
        fuel-=1;op=e['op']
        def sub(k):return ev(e[k],env)
        if op=='const':return e['value']
        if op=='var':return env[e['name']]
        if op=='let':return ev(e['body'],{**env,e['name']:sub('value')})
        if op=='if':return sub('yes') if sub('condition') else sub('no')
        if op=='require':
            if not sub('condition'):refused('REQUIRE')
            return sub('body')
        if op=='fold':
            n=sub('count')
            if n>limits['loop_limit']:held('LOOP_LIMIT')
            a=sub('initial')
            for i in range(n):a=ev(e['body'],{**env,e['index']:i,e['acc']:a})
            return a
        if op=='while':
            a=sub('initial');i=0
            while ev(e['condition'],{**env,e['name']:a}):
                if i>=limits['loop_limit']:held('LOOP_LIMIT')
                a=ev(e['body'],{**env,e['name']:a});i+=1
            return a
        if op=='and':return int(bool(ev(e['args'][0],env)) and bool(ev(e['args'][1],env)))
        if op=='or':return int(bool(ev(e['args'][0],env)) or bool(ev(e['args'][1],env)))
        a=[ev(x,env) for x in e['args']]
        if op=='call':return invoke(e['module'],e['function'],a)
        if op=='alloc':return allocate(a[0])
        if op=='record':
            r=allocate(len(a));array(r)[:]=a;return r
        if op=='field':return array(a[0])[e['index']]
        if op=='length':return len(array(a[0]))
        if op in ('load','store'):
            buf=array(a[0]);i=a[1]
            if i>=len(buf):refused('BOUNDS')
            if op=='load':return buf[i]
            buf[i]=a[2];return a[2]
        if op=='input_len':return len(raw)
        if op=='input_byte':
            if a[0]>=len(raw):refused('INPUT_BOUNDS')
            return raw[a[0]]
        if op=='not':return int(not a[0])
        x,y=a
        if op=='add':return (x+y)&MASK
        if op=='sub':return (x-y)&MASK
        if op=='mul':return (x*y)&MASK
        if op=='band':return x&y
        if op=='bor':return x|y
        if op=='bxor':return x^y
        if op=='lt':return int(x<y)
        if op=='eq':return int(x==y)
        if op in ('shl','lshr'):
            if y>=64:refused('SHIFT_RANGE')
            return (x<<y)&MASK if op=='shl' else x>>y
        raise AssertionError(op)
    try:
        m,f=image['config']['entry'];v=invoke(m,f,[])
        if mods[m]['functions'][f]['returns']=='u64':return {'status':'COMPUTED','value':v}
        r,n=array(v);buf=array(r)
        if n>len(buf):refused('OUTPUT_BOUNDS')
        if any(x>255 for x in buf[:n]):refused('OUTPUT_BYTE')
        return {'status':'COMPUTED','output_hex':bytes(buf[:n]).hex()}
    except Stop as e:return e.outcome
    except (RecursionError,MemoryError):return {'status':'ENVIRONMENT_FAILURE','reason':'HOST_RESOURCE'}
