"""Design-only line-count specimen: in-memory oracle, no capability grants or I/O."""
from mcct_common import need

def count_lines(data,byte_limit):
    need(type(data) is bytes and type(byte_limit) is int and 0<=byte_limit<=1048576,'BYTE_FIXTURE_PROFILE')
    if len(data)>byte_limit:return {'status':'REFUSED_BUDGET'}
    return {'status':'OK','lines':data.count(b'\n')+int(bool(data) and not data.endswith(b'\n'))}
