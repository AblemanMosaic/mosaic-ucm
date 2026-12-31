"""Bounded fixture stream protocol. No real file, network or stream grants.
UGK test-only decisions are issued by the actual pinned kernel in an isolated
public-conformance-fixture deployment. The broker never authorizes live I/O.
"""
import json
from mcct_common import ROOT,digest,need
from mcct.model import root
from .lower import compile_hlir2
from .machine import Machine,flatten,outcome

PROFILE='mcct.effect.line_count_fixture.v1'

def request_plan(data,byte_limit,output_limit,capabilities):
    need(type(data) is bytes and len(data)<=65536,'FIXTURE_DATA_LIMIT')
    need(type(byte_limit) is int and 0<=byte_limit<=8 and type(output_limit) is int and 0<=output_limit<=64,'FIXTURE_LIMIT')
    need(type(capabilities) is list and all(type(c) is str for c in capabilities) and len(set(capabilities))==len(capabilities),'FIXTURE_CAPABILITIES')
    return {'profile':PROFILE,'input_sha256':digest(data),'input_bytes':len(data),'byte_limit':byte_limit,'output_limit':output_limit,'capabilities':sorted(capabilities),'scope':{'read':'supplied_immutable_bytes','write':'returned_immutable_json'},'effect_requirements':['read','write'],'authority_effect':'NONE','real_effects':'HELD_NO_DEPLOYMENT_AUTHORITY'}

def compute_fixture(data,target='rv32i_ilp32'):
    need(len(data)<=8,'FIXTURE_DATA_LIMIT');raw=(ROOT/'fixtures/hlir2/line_count.hlir').read_bytes();o=compile_hlir2(raw,target);abi=o['abi'];vals={'buf':list(data)+[0]*(8-len(data)),'size':len(data)};r=Machine(o['code'],target,stack_bytes=o['receipt']['stack_bytes']).run(flatten(abi,vals),abi['input_words'],abi['output_words']);v=outcome(abi,r['status_code'],r['words']);need(v['status']=='OK','LINE_COUNT_FAILED');b=json.dumps({'lines':v['value']},sort_keys=True,separators=(',',':')).encode()+b'\n';return b,{'source_root':abi['ir_root'],'code_sha256':o['receipt']['code_sha256'],'execution':r,'result':v,'output_sha256':digest(b)}

def run_fixture(data,byte_limit,output_limit,capabilities,*,kernel,store):
    from ugk.kernel import EffectAtomicity,GateRefusal
    from ugk.authority.capabilities import attenuates
    plan=request_plan(data,byte_limit,output_limit,capabilities);cap_ok=attenuates(('read','write'),capabilities);events=[];observed=[]
    # The public UGK fixture op is a test_checkpoint, never a production I/O op.
    def step(label,gate,action,params):
        def cb():
            rows=store.all_receipts();need(rows and rows[-1].op=='gate_admit','UGK_RECEIPT_BEFORE_CALLBACK');observed.append({'stage':label,'decision_receipt':rows[-1].h_r,'decision_op':rows[-1].op});return action()
        try:return True,kernel.execute(op='test_checkpoint',authority='mcct-fixture',parameters={'profile':PROFILE,'stage':label,'plan_root':root(plan),**params},gate=lambda:gate,effect=cb,layer='I',effect_atomicity=EffectAtomicity.PURE)
        except GateRefusal:return False,None
    readok=cap_ok and 'read' in capabilities and len(data)<=byte_limit
    ok,staged=step('READ_FIXTURE',readok,lambda:data,{'input_sha256':plan['input_sha256']})
    if not ok:return {'plan':plan,'status':'REFUSED_READ_SCOPE_OR_BUDGET','output_hex':None,'events':events,'native_decisions':observed}
    events.append({'stage':'READ_FIXTURE','bytes':len(staged),'sha256':digest(staged)})
    b,w=compute_fixture(staged);writeok=cap_ok and 'write' in capabilities and len(b)<=output_limit
    ok,result=step('PUBLISH_FIXTURE',writeok,lambda:b,{'output_sha256':digest(b),'output_bytes':len(b)})
    if ok:events.append({'stage':'PUBLISH_FIXTURE','bytes':len(result),'sha256':digest(result)})
    return {'plan':plan,'status':'OK' if ok else 'REFUSED_WRITE_SCOPE_OR_BUDGET','output_hex':result.hex() if ok else None,'events':events,'native_decisions':observed,'computation':w,'real_effects':'NONE','authority_effect':'NONE'}

def live_effect_plan():
    return {'profile':PROFILE,'status':'HELD_NO_EXTERNAL_DEPLOYMENT_GRANT','real_effects':False,'authority_effect':'NONE','required':['REGISTERED_STREAM_OPERATIONS','ACTIVE_EXTERNAL_UGK_AUTHORITY','EXACT_CAPABILITY_AND_RESOURCE_BINDINGS','HOST_CUSTODY','ATOMICITY_AND_PARTIAL_WRITE_CONTRACT']}
