"""Fresh r049 source witness; loaded only inside the exact pinned source subprocess."""
import json,sys
from mcct_substrate6r2 import model as s
from ucm.native_core import validate_native_program,lower_native_program,execute_native_reference,native_core_profile
from uclop.canonical import Refusal

def run(cases):
    s.need(native_core_profile()['profile_root']==s.PROFILE,'PROFILE_PIN');rows={}
    for c in cases:
        if c['lane']!='source':continue
        raw=bytes.fromhex(c['raw_hex']);document=json.loads(raw[32:]);expected=c['expected']
        if expected['status']!='COMPUTED':
            try:validate_native_program(document)
            except Refusal as exc:rows[c['id']]={'status':'REFUSED','reason':exc.code}
            else:raise ValueError('DONOR_EXPECTED_REFUSAL')
            continue
        p,start,count,policy=s.decode(raw);q=s.candidate(p,start,count);v=s.unpack_output(bytes.fromhex(expected['output_hex']));observations=[]
        for label,a in [('baseline',p),('candidate',q)]:
            if a is None:continue
            s.need(validate_native_program(a)==a,'SOURCE');projection=lower_native_program(a);s.need(projection==v[label+'_projection'],'PROJECTION');code=v[label+'_checked'];outcome=v[label]
            try:
                out=execute_native_reference(a);s.need(code==0 and (out['result_i64'],out['steps'])==(outcome[1],outcome[2]),'REFERENCE_VM')
            except Refusal as exc:
                s.need(s.vm.CODES[exc.code]==code,'REFERENCE_VM_REFUSAL');out={'status':'REFUSED','reason':exc.code}
            observations.append({'lane':label,'program_root':a['program_root'],'projection':s.sha(projection),'checked':out})
        rows[c['id']]={'status':'COMPUTED','programs':observations}
    return rows
if __name__=='__main__':print(json.dumps(run(json.load(sys.stdin)),sort_keys=True,separators=(',',':')))
