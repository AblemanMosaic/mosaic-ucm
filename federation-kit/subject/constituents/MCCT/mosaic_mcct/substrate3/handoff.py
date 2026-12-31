"""Non-activating local integration plan and read-only host readiness probe."""
import importlib.util,platform,shutil,sys
from mcct_common import ROOT,read,sha

def inventory():return read(ROOT/'spec/substrate3-abi.json')
def receiver_plan():return read(ROOT/'spec/substrate3-local-receiver.json')
def host_preflight():
    checks={'linux_x86_64':sys.platform=='linux' and platform.machine()=='x86_64','python_3_10_or_later':sys.version_info>=(3,10),'objdump':bool(shutil.which('objdump')),'jsonschema':importlib.util.find_spec('jsonschema') is not None}
    return {'schema':'mosaic.mcct.ss3.preflight.v1','host':platform.system()+' '+platform.machine(),'python':platform.python_version(),'checks':checks,'status':'READY_FOR_EXPLICIT_FIXTURE_REPLAY' if all(checks.values()) else 'HELD_HOST_PREREQUISITES','standing':'INFORMATION_ONLY','authority_effect':'NONE','not_checked':['ACTUAL_MOSAICOS_TREE','EXTERNAL_AUTHORITY','DEPENDENCY_RECONSTRUCTION','UGK_FIXTURE_EXECUTION'],'installations':0}
