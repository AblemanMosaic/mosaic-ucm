"""Pure reference transition model for future bounded stream provider.
No file descriptors, system calls, external authority or live effect grants.
This is not the existing native runtime implementation.
"""
from dataclasses import dataclass, replace

@dataclass(frozen=True)
class State:
    read_max:int
    write_max:int
    phase:str='READ'
    received:bytes=b''
    staged:bytes=b''
    written:int=0
    reason:str|None=None

def begin(read_max,write_max):
    if any(type(n) is not int or not 0<=n<=524288 for n in (read_max,write_max)):raise ValueError('BOUND')
    return State(read_max,write_max)

def step(s,event,**data):
    """Deterministic transition. Invalid transition raises; state remains unchanged."""
    def require(ok):
        if not ok:raise ValueError('TRANSITION')
    def exact(*ks):require(set(data)==set(ks))
    if event=='read':
        exact('chunk');c=data['chunk'];require(s.phase=='READ' and type(c) is bytes and bool(c))
        if len(s.received)+len(c)>s.read_max:return replace(s,phase='REFUSED',reason='INPUT_LIMIT')
        return replace(s,received=s.received+c)
    if event=='eof':
        exact();require(s.phase=='READ');return replace(s,phase='COMPUTE')
    if event=='stage':
        exact('output');o=data['output'];require(s.phase=='COMPUTE' and type(o) is bytes)
        if len(o)>s.write_max:return replace(s,phase='REFUSED',reason='OUTPUT_LIMIT')
        return replace(s,phase='STAGED',staged=o)
    if event=='refuse':
        exact('reason');r=data['reason'];require(s.phase=='COMPUTE' and type(r) is str and bool(r));return replace(s,phase='REFUSED',reason=r)
    if event=='publish':
        # A proposed provider acknowledgement, not an actual authorization grant.
        exact();require(s.phase=='STAGED');return replace(s,phase='WRITE' if s.staged else 'COMPLETE')
    if event=='write_ack':
        exact('count');n=data['count'];require(s.phase=='WRITE' and type(n) is int and 0<n<=len(s.staged)-s.written)
        total=s.written+n;return replace(s,written=total,phase='COMPLETE' if total==len(s.staged) else 'WRITE')
    if event=='io_fail':
        exact('reason');r=data['reason'];require(s.phase in ('READ','WRITE') and type(r) is str and bool(r));return replace(s,phase='ENVIRONMENT_FAILURE',reason=r)
    raise ValueError('EVENT')
