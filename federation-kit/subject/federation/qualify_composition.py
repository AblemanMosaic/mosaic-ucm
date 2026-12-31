#!/usr/bin/env python3
"""Fixed ordinary witness roster for the T8 composition kernel.
Use fresh compiler artifacts created by composition_federation.py run --kernel native.
"""
import argparse,json,sys
from pathlib import Path
import composition as c
import scheduler as s
import ucm02 as u
import bootstrap as b

def roster():
    out=[]
    def case(label,raw):out.append((label,raw))
    for name,r in sorted(c.ROUTES.items(),key=lambda p:p[1]['code']):
        masks=list(c.BITS.values()) if r['projection_mask'] is None else [r['projection_mask']]
        for m in masks:
            case(f'route/{name}/{m}',c.frame(0,r['code'],r['effect'],m,m if r['projection_mask'] is None else 0,r['criterion_code'],64,64,120,64))
        m=masks[0];target=m if r['projection_mask'] is None else 0
        for key,vals in [('effect',(r['effect']+1)%4),('projection',0),('criterion',0),('budget',63),('deadline',0)]:
            row=[r['code'],r['effect'],m,target,r['criterion_code'],64,64,120,64];row[{'effect':1,'projection':2,'criterion':4,'budget':5,'deadline':7}[key]]=vals;case(f'route/{name}/{key}',c.frame(0,*row))
    for il,ol,kind,amount in [(0,0,0,0),(0,0,1,1),(3,7,0,2),(3,7,0,3),(3,7,0,4),(3,7,1,6),(3,7,1,7),(3,7,1,8),(2**64-1,3,0,2**64-1),(0,2**64-1,1,2**64-1)]:case(f'charge/{il}/{ol}/{kind}/{amount}',c.frame(1,il,ol,kind,amount))
    for i,(a,z) in enumerate([(True,1),(False,0),(None,0),('1',1),({},{}),({'a':1,'b':2},{'b':2,'a':1}),([1,2],[2,1]),(1,1),('abc','abd'),(None,None)]):case(f'observation/{i}',c.match_request(a,z))
    for n,l in [(1413,1412),(1413,1413),(1413,1414),(0,0),(1,0),(2**64-1,2**64-1)]:case(f'ceiling/{n}/{l}',c.frame(3,n,l))
    for i,r in enumerate([b'',c.frame(4),c.frame(0),c.frame(1,3,3,2,1),c.frame(2,0),c.frame(3,1),b'WRONG123'+s.words(3,1,1),c.frame(3,1,1,0),c.frame(3,1,1)+b'X']):case(f'wire/{i}',r)
    return out

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--distribution',type=Path,default=Path(__file__).resolve().parent.parent);p.add_argument('--build',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--authorize-fixture-execution',action='store_true');a=p.parse_args();u.require(a.authorize_fixture_execution,'EXPLICIT_FIXTURE_AUTHORIZATION_REQUIRED');b.verify_sources(a.distribution);sys.path.insert(0,str(a.distribution/'constituents/MCCT'));sys.setrecursionlimit(max(sys.getrecursionlimit(),10000));from mcct_general3 import direct
    from mcct_general2 import native
    inter=c.Interpreted();paths={'reconstructed':a.build/'composition.elf','direct':a.build/'direct/entry.elf','gcc':a.build/'gcc/entry','clang':a.build/'clang/entry'};rows=[]
    for label,raw in roster():
        obs=inter.observations(raw);obs.update({k:(native.run(v,raw) if k in ('gcc','clang') else direct.run(v,raw,'rec_ru')) for k,v in paths.items()});u.require(all(x==obs['python_oracle'] for x in obs.values()),'WITNESS_DISAGREEMENT:'+label+':'+str(obs));rows.append({'id':label,'request_hex':raw.hex(),'observations':obs})
    result={'schema':'ucm02.t8.kernel.qualification.v1','source':u.identity(c.SOURCE.read_bytes()),'rows':rows,'cases':len(rows),'native_observations':4*len(rows),'interpreter_observations':2*len(rows),'images':{k:u.identity(v.read_bytes()) for k,v in paths.items()},'status':'PASS',**b.BOUND};a.out.write_bytes(u.canonical(result));print(json.dumps({k:v for k,v in result.items() if k!='rows'},indent=2))
if __name__=='__main__':main()
