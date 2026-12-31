"""Unified native process SDK. Trusted authoring, explicit binary and subject pins.
No implicit native fallback, installation, or authority grant. Wire results unchanged.
"""
import hashlib, json, re, subprocess
from pathlib import Path
from . import model, runtime
from ._reference.precision import validate as validate_numeric

CONTRACTS=Path(__file__).resolve().parent/'native_contracts'

def contract(name):
    if name not in ('cli','architecture','r5-operations','receiver-target','realizations'):
        raise ValueError('UNKNOWN_NATIVE_CONTRACT')
    return json.loads((CONTRACTS/(name+'.json')).read_text(encoding='utf8'))

def verify_execute(q):
    model.shape('execute-request', q)
    e,m=runtime.bind(q); model.check_plan(q['plan'],m)
    model.need(q['plan']['candidate_rules']==[a['rule'] for a in q['actions']], 'PLAN_ACTIONS_MISMATCH')
    for g in e['guards'].values(): validate_numeric(m['expressions'][g['expression']])


def validate_request(op,q):
    if op in ('execute','execute-specialized','lower-local'):verify_execute(q)
    elif op in ('plan','search','topology','plan-specialized','search-specialized','topology-specialized'):
        model.shape('search-request',q); e,m=runtime.bind(q);model.need(q['goal_type'] in m['types'],'GOAL_TYPE')
        for g in e['guards'].values():validate_numeric(m['expressions'][g['expression']])
    elif op in ('search-repeat','search-repeat-specialized'):
        model.need(set(q)=={'request','repetitions'} and type(q['repetitions']) is int and 1<=q['repetitions']<=16,'REPEAT_SCHEMA');r=q['request'];model.shape('search-request',r);e,m=runtime.bind(r);model.need(r['goal_type'] in m['types'],'GOAL_TYPE')
        for g in e['guards'].values():validate_numeric(m['expressions'][g['expression']])
    elif op in ('replay','checkpoint-prepare'):
        model.shape('verify-request',q);verify_execute(q['request'])
    elif op in ('checkpoint-check','checkpoint-resume'):
        model.shape('checkpoint-check-request' if op=='checkpoint-check' else 'checkpoint-resume-request',q);verify_execute(q['checkpoint']['verified']['request'])
        if op=='checkpoint-resume':
            import copy
            extended=copy.deepcopy(q['checkpoint']['verified']['request']);extended['actions']+=q['actions'];extended['plan']['candidate_rules']=[x['rule'] for x in extended['actions']];extended['plan']['goal_type']=q['goal_type'];verify_execute(extended)
    else:
        model.need(set(q)=={'document','request'},'NUMERIC_SCHEMA');validate_numeric(q['document']);model.shape('numeric-request',q['request'])


def pinned_binary(binary, binary_sha256):
    p=Path(binary).resolve(strict=True)
    model.need(isinstance(binary_sha256,str) and re.fullmatch(r'[0-9a-f]{64}',binary_sha256) is not None,'BINARY_PIN_REQUIRED')
    model.need(p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()==binary_sha256,'BINARY_PIN_MISMATCH')
    return p

def run_process(binary,binary_sha256,args,payload=None,*,timeout=90):
    p=pinned_binary(binary,binary_sha256)
    z=subprocess.run([str(p),*args],input=None if payload is None else model.canonical(payload),capture_output=True,timeout=timeout)
    if z.returncode!=0:
        raise NativeRefusal(z.returncode,z.stderr.decode('utf8',errors='replace').strip()[:512])
    out=model.strict_json(z.stdout.decode('ascii'))
    model.need(z.stdout==model.canonical(out)+b'\n','NONCANONICAL_NATIVE_OUTPUT')
    return out

class NativeRefusal(ValueError):
    def __init__(self,returncode,detail):
        self.returncode=returncode;self.detail=detail
        super().__init__('NATIVE_PROCESS_REFUSAL' if returncode==2 else 'NATIVE_PROCESS_FAILED')

def invoke(operation,payload=None,*,binary=None,binary_sha256=None,pins=(),checker=None,checker_sha256=None,store=None):
    """Return a raw versioned native record; exception means no accepted result.
    External paths, root pins and trust are caller responsibilities.
    """
    if operation=='discover':return contract('realizations')
    if operation=='numeric-check':
        model.need(len(pins)==3 and all(isinstance(x,str) and re.fullmatch('[0-9a-f]{64}',x) for x in pins),'PIN_ARITY')
        model.need(type(payload) is dict and set(payload)=={'document','receipt'},'NUMERIC_CHECK_SCHEMA')
        validate_numeric(payload['document']); model.shape('numeric-request',payload['receipt']['request'])
        return run_process(binary,binary_sha256,list(pins),payload)
    if operation=='composite-verify':
        from .native_verify import verify
        model.need(len(pins)==4,'PIN_ARITY')
        return verify(payload,Path(binary),binary_sha256,Path(checker),checker_sha256,list(pins))
    if operation in ('store-put','store-get','store-resume'):
        from . import native_storage as ns
        import os
        model.need(os.name=='posix','POSIX_ONLY'); directory=Path(store).resolve();model.need(directory.is_dir(),'EXISTING_STORE_REQUIRED')
        p=pinned_binary(binary,binary_sha256)
        model.need(len(pins)==(2 if operation=='store-resume' else 1),'PIN_ARITY');root=ns.pin(pins[0])
        if operation=='store-put':
            validate_request('checkpoint-check',{'checkpoint':payload,'expected_checkpoint_root':root})
            return ns.put(directory,p,binary_sha256,root,model.canonical(payload))
        saved=ns.get(directory,p,binary_sha256,root)
        if operation=='store-get':return saved
        validate_request('checkpoint-resume',payload)
        model.need(payload['checkpoint']==saved and model.digest(payload)==ns.pin(pins[1]),'RESUME_PIN_MISMATCH')
        return ns.native(p,binary_sha256,'checkpoint-resume',list(pins),payload)
    operations=contract('cli')['operations'];model.need(operation in operations,'UNKNOWN_NATIVE_OPERATION')
    n=len(operations[operation]['arguments']);model.need(len(pins)==n and all(isinstance(x,str) and re.fullmatch('[0-9a-f]{64}',x) for x in pins),'PIN_ARITY')
    if operation=='version':model.need(payload is None,'VERSION_INPUT')
    else:validate_request(operation,payload)
    return run_process(binary,binary_sha256,[operation,*pins],payload)
