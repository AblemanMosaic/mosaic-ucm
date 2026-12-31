"""Bounded read-only S4b receipt investigation. No key use, process launch or grant.
The typed projection adapter remains hosted. Witness results are computational
observations, never a new UCM receipt or authorization.
"""
import hashlib, json, struct
from .evidence import compare, commitment, digest, BOUNDARY
from mosaic_mcct.substrate2.api import pack_canonical

PROFILES=('UCM_UCL_OP_UTF8_I64','MOSAiCOS_DOCUMENT_UTF8_I64_LF')
IV=bytes.fromhex('6a09e667bb67ae853c6ef372a54ff53a510e527f9b05688c1f83d9ab5be0cd19')
ROOT_FIELDS=('contract_root','permit_root','revocation_registry_root','receipt_root','preparation_root')

def need(ok,code):
    if not ok:raise ValueError(code)

def reference_bytes(v,profile):
    """Simple recursive serializer, independent of the donor and native sorter.
    Restricted shared domain, not a replacement for the upstream validator.
    """
    need(profile in PROFILES,'PROFILE')
    def emit(x):
        if x is None:return 'null'
        if type(x) is bool:return 'true' if x else 'false'
        if type(x) is int:
            need(-(1<<63)<=x<(1<<63),'I64');return str(x)
        if type(x) is str:
            need(not any(0xd800<=ord(c)<=0xdfff for c in x),'UNICODE')
            # Escape controls and quotation marks without the donor JSON encoder.
            table={'"':'\\"','\\':'\\\\','\b':'\\b','\f':'\\f','\n':'\\n','\r':'\\r','\t':'\\t'}
            return '"'+''.join(table[c] if c in table else ('\\u%04x'%ord(c) if ord(c)<32 else c) for c in x)+'"'
        if type(x) is list:return '['+','.join(emit(y) for y in x)+']'
        if type(x) is dict:
            need(all(type(k) is str and k for k in x),'MAP_KEY');return '{'+','.join(emit(k)+':'+emit(x[k]) for k in sorted(x))+'}'
        raise ValueError('UNSUPPORTED_TYPE')
    return emit(v).encode('utf8')+(b'\n' if profile==PROFILES[1] else b'')

def project(value,profile):
    need(profile in PROFILES,'PROFILE');b=pack_canonical(value,'UCL_OP');return bytes([PROFILES.index(profile)])+b[1:]

def padded(raw):
    need(type(raw) is bytes and len(raw)<(1<<61),'SHA_LENGTH')
    return raw+b'\x80'+b'\0'*((55-len(raw))%64)+struct.pack('>Q',len(raw)*8)

def stream_hash(raw,invoke,chunk=65536):
    need(type(chunk) is int and 64<=chunk<=65536 and chunk%64==0,'SHA_CHUNK');state=IV;data=padded(raw)
    for i in range(0,len(data),chunk):
        state=invoke('sha_blocks',state+data[i:i+chunk]);need(len(state)==32,'SHA_STATE')
    return state

def linkage_wire(events,roots):
    need(len(events)==len(roots)<=1024,'LINK_DENOMINATOR')
    return struct.pack('<Q',len(events))+b''.join(struct.pack('<Q',e['sequence'])+bytes.fromhex(e['event_root'])+r+bytes.fromhex(e['predecessor']) for e,r in zip(events,roots))

def root_body(obj,field):
    need(type(obj) is dict and field in obj and type(obj[field]) is str and len(obj[field])==64,'ROOT_SHAPE')
    return {k:v for k,v in obj.items() if k!=field}

def objects(events,preparations,registry,head):
    """Enumerate exact explicit commitment roles; never guess a preimage from a
    field ending in _root. No result_root preimage is invented.
    """
    for i,e in enumerate(events,1):
        yield ('event_body',i,root_body(e,'event_root'),e['event_root'])
        yield ('event_wire',i,e,None)
        p=e['payload'];t=e['event_type']
        if t=='OPERATION_AUTHORIZED':
            c=p['contract']
            for role,v,f in [('contract',c,'contract_root'),('permit',c['permit'],'permit_root'),('contract_registry',c['revocation_registry'],'revocation_registry_root')]:
                yield role,i,root_body(v,f),v[f]
        for role in ('g1','dispatch_authorization','dispatch_receipt','g2','terminal_receipt','g3'):
            if role in p:
                v=p[role];yield role,i,root_body(v,'receipt_root'),v['receipt_root']
    for i,p in enumerate(preparations,1):yield 'preparation',i,root_body(p,'preparation_root'),p['preparation_root']
    yield 'registry',1,root_body(registry,'revocation_registry_root'),registry['revocation_registry_root']
    yield 'journal_head',1,root_body(head,'root'),head['root']

def observation(raw,root):return {'status':'COMPUTED','preimage_sha256':digest(raw),'preimage_bytes':len(raw),'root':root.hex()}

def compare_commitment(value,profile,upstream_bytes,invoke):
    ref=reference_bytes(value,profile);d=hashlib.sha256(ref).digest();wire=project(value,profile)
    split=invoke('canonical',bytes([0])+wire[1:])+(b'\n' if profile==PROFILES[1] else b'');sd=invoke('sha256',split)
    fused=invoke('receipt_commit',wire);need(len(fused)>=32,'FUSED_RESULT');b,fd=fused[:-32],fused[-32:]
    result=compare(observation(ref,d),[{'id':'upstream','state':'OBSERVED','outcome':observation(upstream_bytes,hashlib.sha256(upstream_bytes).digest())},{'id':'split-native','state':'OBSERVED','outcome':observation(split,sd)},{'id':'fused-native','state':'OBSERVED','outcome':observation(b,fd)}])
    # Raw exact bytes checked in addition to digest observations.
    need(ref==upstream_bytes==split==b and d==sd==fd and result['disposition']=='MATCH_BOUNDED','COMMITMENT_DISAGREEMENT')
    return b,fd,result

def dependency_graph(events):
    """Only the declared recorded dependency topology, no inferred host state.
    Edges run predecessor -> dependent; vertices are anonymized ordinals.
    """
    by={e['event_root']:i for i,e in enumerate(events)};edges=set();last={}
    for i,e in enumerate(events):
        if e['predecessor'] in by:edges.add((by[e['predecessor']],i))
        op=e['payload']['operation_id']
        if op in last:edges.add((last[op],i))
        last[op]=i
    return {'schema':'mosaic.aclab.graph-revisions.v1','id':'S4B-RECORDED-DEPENDENCY-TOPOLOGY','domain':'system-dependencies','vertices':['event-%03d'%(i+1) for i in range(len(events))],'revisions':[[list(x) for x in sorted(edges)]],'scope':'EXACT_DECLARED_FINITE_GRAPH'}
