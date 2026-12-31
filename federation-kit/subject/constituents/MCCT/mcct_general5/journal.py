"""Row-local scratch, incremental SHA-256, optional exact preimage observation.
The established v2 stdin/stdout ABI remains whole-buffer and staged.
"""
import json
from mcct_general4 import journal as old
from mcct_general2 import frontend as f,source_oracle as oracle
from mcct_general3 import direct
ROOT=old.ROOT
MODES=('plain','observe')
LIMITS={'plain':600000,'observe':1130000}
ALLOCATIONS=17

def config(mode):
    old.need(mode in MODES,'MODE')
    return {**old.CONFIG,'entry':['journalapp','main' if mode=='plain' else 'observe'],'limits':{**old.CONFIG['limits'],'heap_cells':LIMITS[mode],'allocations':ALLOCATIONS}}

def sources():return [(ROOT/'fixtures/maturity3r5'/f'{n}.hlir').read_bytes() for n in ('jsonscan','jsontree','jsonemit','sha256','journalapp')]

def make(mode):
    src=sources();cfg=config(mode);return f.link([f.compile_module(s) for s in src],cfg),oracle.check_sources(src,cfg)

def expected(raw,mode):
    x=old.reference(raw)
    if mode=='plain' or x['status']!='COMPUTED':return x
    out=bytearray(bytes.fromhex(x['output_hex']))
    for line in raw.splitlines():
        v=old.parse_line(line);b=old.codec({k:v for k,v in v.items() if k!='event_root'});out+=len(b).to_bytes(8,'little')+b
    return old.good(bytes(out))

def trace_info(raw,outcome):
    """Check staged observation framing, exact expected bodies and per-row roots.
    Evidence retains only digests/lengths, never the actual private bodies.
    """
    old.need(outcome['status']=='COMPUTED','TRACE_OUTCOME')
    b=bytes.fromhex(outcome['output_hex']);n=len(raw);base=bytes.fromhex(old.reference(raw)['output_hex']);old.need(b[:n+72]==base,'TRACE_PREFIX');p=n+72;rows=[]
    for i,line in enumerate(raw.splitlines(),1):
        old.need(p+8<=len(b),'TRACE_LENGTH');size=int.from_bytes(b[p:p+8],'little');p+=8;old.need(size<=old.MAX_ROW and p+size<=len(b),'TRACE_BOUNDS');body=b[p:p+size];p+=size;v=old.parse_line(line);exp=old.codec({k:v for k,v in v.items() if k!='event_root'});root=old.sha(body).hex();old.need(body==exp and root==v['event_root'],'TRACE_BODY_OR_ROOT');rows.append({'sequence':i,'body_bytes':size,'body_sha256':root})
    old.need(p==len(b),'TRACE_TRAILING');return {'rows':rows,'trace_bytes':len(b)-n-72,'trace_sha256':old.sha(b[n+72:]).hex()}

def split_observe(path,raw):
    """Separate historical R003 native per-event receipt route. No archived ELF run."""
    baseline=old.reference(raw)
    if baseline['status']!='COMPUTED':return baseline,0
    bodies=bytearray();wire=bytearray();prev=bytes(32);calls=0
    for i,line in enumerate(raw.splitlines(),1):
        full=direct.run(path,b'\0'+line,'rec_ru');body=direct.run(path,b'\2'+line,'rec_ru');calls+=2
        if full['status']!='COMPUTED':return full,calls
        if body['status']!='COMPUTED':return body,calls
        a=bytes.fromhex(full['output_hex']);b=bytes.fromhex(body['output_hex']);v=old.parse_line(line)
        old.need(a[:-32]==line and old.sha(a[:-32])==a[-32:],'SPLIT_WIRE');old.need(v['sequence']==i and v['predecessor']==prev.hex(),'SPLIT_LINK');old.need(b[:-32]==old.codec({k:v for k,v in v.items() if k!='event_root'}) and old.sha(b[:-32])==b[-32:] and b[-32:].hex()==v['event_root'],'SPLIT_BODY');prev=b[-32:];wire+=a[:-32]+b'\n';bodies+=len(b[:-32]).to_bytes(8,'little')+b[:-32]
    return old.good(bytes(wire)+raw.count(b'\n').to_bytes(8,'little')+old.sha(wire)+prev+bytes(bodies)),calls

def roster(supp=None):
    cases=old.roster(supp)
    # Actual whole-stream SHA padding boundaries and a mixed-length row sequence.
    overhead=len(old.chain(['']))
    for mod in (0,1,55,56,63):
        raw=old.chain(['x'*((mod-overhead)%64)]);assert len(raw)%64==mod
        cases.append({'id':f'padding_{mod}','raw':raw,'expected':old.reference(raw),'semantic':True,'split':True,'private':False})
    raw=old.chain([{'long':['abcdef']*20,'nested':{'x':'longer'}},None,{'x':'a'},[1,2,3],False])
    cases.append({'id':'row_reuse_mixed_shapes','raw':raw,'expected':old.reference(raw),'semantic':True,'split':True,'private':False})
    # Near the full buffered input envelope: deterministic 64 rows, each <=8192.
    raw=old.chain(['a'*7900]*64);assert 500000<len(raw)<=old.CONFIG['limits']['input_max']
    cases.append({'id':'near_input_envelope','raw':raw,'expected':old.reference(raw),'semantic':False,'split':False,'private':False})
    return cases
