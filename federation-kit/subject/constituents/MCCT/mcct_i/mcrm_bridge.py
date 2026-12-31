"""Actual Jnana comparator. behavior_match is never equivalence."""
import json

def text(outcome):return json.dumps(outcome,sort_keys=True,separators=(',',':'))+'\n'
def actual_stdout(expected,stdout,returncode,projection):
    from mcrm import compare as native
    from mcrm.receipts import observation_receipt
    e={'effect_class':'stdout','expected_exit':0,'expected_stdout':text(expected)}
    o={'compile_ok':True,'execute_ok':returncode==0,**observation_receipt(returncode,stdout,None,False,False)}
    return {'projection':projection,'expectation':e,'observation':o,'verdict':native(e,o)}
def compare(expected,observed):
    return actual_stdout(expected,text(observed),0,'LOCAL_INTERPRETER_RESULT_SERIALIZED_AS_ADAPTER_STDOUT_NOT_TARGET_STDOUT')
