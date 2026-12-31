"""Explicit local operator qualification, not an agent-authorized library loader.
Run only against an operator-built, trusted, hash-pinned library."""
import argparse,ctypes as C,hashlib,json,platform,sys
from pathlib import Path
from mosaic_cgre import runtime as rt
from mosaic_cgre.native_rel import NativeRewriter,Graph,Rule,Match,Fresh,Node,Edge
from mosaic_cgre.model import digest
from mosaic_cgre.verification import replay
ROOT=Path(__file__).resolve().parents[1]
def need(x,msg):
    if not x:raise RuntimeError(msg)
def verify_request(q,o):return {'request':q,'occurrence':o,'expected_root':q['expected_root'],'expected_request_root':digest(q),'expected_head':o['head'],'expected_occurrence_root':o['occurrence_root']}
def qualify(lib,pin):
    native=NativeRewriter(lib,pin);cases=[];events=0
    for row in json.loads((ROOT/'tests/fixtures/reference/occurrences.json').read_text()):
        q=row['request'];ref=rt.execute(q);got=rt.execute(q,rewriter=native);need(ref==row['occurrence'],'historical correspondence '+row['case']);need(ref==got,'native correspondence '+row['case']);v=replay(verify_request(q,got));events+=v['events'];cases.append({'case':row['case'],'events':v['events'],'termination':got['termination'],'occurrence_root':got['occurrence_root']})
    # Additional fixed direct ABI cases: successful union/allocation and held dangling deletion.
    g=Graph();g.nn=2;g.ne=1;g.nodes[0]=Node(0,1);g.nodes[1]=Node(0x80000000,1);g.edges[0]=Edge(0,1,0x80000000)
    r=Rule();r.nv=1;r.na=1;r.types[0]=1;r.add_types[0]=1;r.nb=1;r.add[0]=Edge(0,1,1);m=Match();m.n=1;m.ids[0]=0;o=Graph();f=Fresh();
    def call():return native.fn(C.byref(g),C.byref(r),C.byref(m),C.byref(o),C.byref(f))
    need(call()==0 and o.nn==3 and o.ne==2 and f.n==1 and f.ids[0]==1,'direct allocation')
    r.nd=1;r.del_[0]=0;r.na=0;r.nb=0;before=(bytes(o),bytes(f));need(call()==5 and before==(bytes(o),bytes(f)),'direct dangling atomicity')
    # Capacity limit has no partial output. No out-of-bounds pointer inputs tested.
    g.nn=4097;need(call()==6 and before==(bytes(o),bytes(f)),'direct capacity atomicity')
    return {'schema':'mosaic.cgre.native-qualification.v0.1','library_sha256':pin,'host':platform.platform(),'python':platform.python_version(),'abi':1,'cases':cases,'events_replayed':events,'bridge_calls':native.calls,'direct_abi_checks':3,'standing':'BOUNDED_HOST_CORRESPONDENCE','authority_effect':'NONE','nonclaims':['NOT_FULL_NATIVE_CGRE','NO_NATIVE_UCM_ADMISSION','NO_SECURITY_SANDBOX','NO_INDEPENDENT_RATIFICATION']}
def main():
    p=argparse.ArgumentParser();p.add_argument('--library',required=True,type=Path);p.add_argument('--sha256',required=True);p.add_argument('--output',type=Path);a=p.parse_args();r=qualify(a.library,a.sha256);s=json.dumps(r,indent=2,sort_keys=True)+'\n';print(s,end='');
    if a.output:a.output.write_text(s,encoding='utf-8')
if __name__=='__main__':main()
