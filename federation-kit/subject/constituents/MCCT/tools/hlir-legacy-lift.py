#!/usr/bin/env python3
"""Turn 5 R001: C subset lifting and solver-backed translation validation."""
import argparse,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from mcct_lift5 import lift,validate,campaign as c
from mcct_e.proof import Z3

def new(p):
    p=p.resolve()
    if p.exists() or p==ROOT or ROOT in p.parents:raise ValueError('NEW_OUTPUT_OUTSIDE_SOURCE_REQUIRED')
    return p

def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='op',required=True);s.add_parser('discover')
    a=s.add_parser('lift');a.add_argument('--source',type=Path,required=True);a.add_argument('--out',type=Path,required=True)
    a=s.add_parser('validate');a.add_argument('--source',type=Path,required=True);a.add_argument('--hlir',type=Path,required=True);a.add_argument('--z3-lib',type=Path,required=True);a.add_argument('--out',type=Path,required=True)
    a=s.add_parser('qualify');a.add_argument('--out',type=Path,required=True);a.add_argument('--z3-lib',type=Path,required=True);a.add_argument('--authorize-fixture-execution',action='store_true',required=True);a.add_argument('--with-portability',action='store_true')
    a=s.add_parser('verify');a.add_argument('--evidence',type=Path,required=True);a.add_argument('--z3-lib',type=Path,required=True)
    a=p.parse_args()
    try:
        if a.op=='discover':r=c.load(ROOT/'spec/maturity5r1-abi.json')
        elif a.op=='lift':
            raw=a.source.read_bytes();h,n=lift.lift(raw);validate.check_sources([h],lift.config(n));d=new(a.out);d.mkdir(parents=True);(d/'lifted.hlir').write_bytes(h);c.save(d/'config.json',lift.config(n));c.save(d/'decomposition.json',lift.decompose(raw));r={'status':'CANDIDATE_ONLY','source':c.blob(raw),'hlir':c.blob(h),'arity':n,**c.BOUND}
        elif a.op=='validate':
            raw=a.source.read_bytes();_,n=lift.lift(raw);h=a.hlir.read_bytes();d=new(a.out);d.mkdir(parents=True);src=d/'source.c';src.write_bytes(raw);(d/'candidate.hlir').write_bytes(h);ast=validate.clang_ast(src);q=validate.query(ast,h,n);(d/'divergence.smt2').write_text(q,encoding='ascii');c.save(d/'clang-ast.json',ast);z=Z3(a.z3_lib);raw_result=z.run(q);(d/'solver.txt').write_text(raw_result,encoding='ascii');r={'status':'UNSAT_NO_DIVERGENCE_IN_ENCODED_KERNEL' if raw_result.strip()=='unsat' else 'HELD','solver':raw_result.strip(),'solver_identity':z.identity,'source':c.blob(raw),'hlir':c.blob(h),'query':c.blob(q.encode('ascii')),**c.BOUND};
            if raw_result.strip()=='sat':r['counterexample']=validate.counterexample(z,q,ast,h,n)
            c.save(d/'result.json',r)
        elif a.op=='qualify':r=c.qualify(new(a.out),a.z3_lib,a.authorize_fixture_execution,a.with_portability)
        else:r=c.verify(a.evidence.resolve(),a.z3_lib)
        print(json.dumps(r,indent=2,sort_keys=True));return 2 if r.get('status')=='HELD' else 0
    except lift.Outside as e:print(json.dumps({'status':'OUTSIDE_SUPPORTED_C_PROFILE','reason':str(e),**c.BOUND}));return 2
    except (ValueError,OSError,RuntimeError,KeyError,RecursionError) as e:print(json.dumps({'status':'HELD','reason':str(e),**c.BOUND}));return 2
if __name__=='__main__':raise SystemExit(main())
