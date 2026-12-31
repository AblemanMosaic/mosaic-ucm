#!/usr/bin/env python3
"""Machine-operable Turn 3 R002 profile; all output outside source."""
import argparse,json,sys
from pathlib import Path
sys.dont_write_bytecode=True;ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from mcct_general2.frontend import compile_module,link,validate_image,read_json,canonical,SourceError,BOUNDARY
from mcct_general2.reference import evaluate
from mcct_general2.native import emit,build

def new_path(p):
    p=p.resolve()
    if p==ROOT or ROOT in p.parents or p.exists():raise ValueError('NEW_OUTPUT_OUTSIDE_SOURCE_REQUIRED')
    return p

def main():
    p=argparse.ArgumentParser(description=__doc__);sp=p.add_subparsers(dest='op',required=True);sp.add_parser('discover')
    s=sp.add_parser('compile');s.add_argument('--source',type=Path,required=True);s.add_argument('--out',type=Path,required=True)
    s=sp.add_parser('link');s.add_argument('--object',type=Path,action='append',required=True);s.add_argument('--config',type=Path,required=True);s.add_argument('--out',type=Path,required=True)
    for op in ('evaluate','emit','build'):
        s=sp.add_parser(op);s.add_argument('--image',type=Path,required=True)
        if op=='evaluate':s.add_argument('--input',type=Path)
        else:s.add_argument('--out',type=Path,required=True)
        if op=='build':s.add_argument('--compiler',choices=('gcc','clang'),required=True)
    s=sp.add_parser('evaluate-source');s.add_argument('--source',type=Path,action='append',required=True);s.add_argument('--config',type=Path,required=True);s.add_argument('--input',type=Path)
    s=sp.add_parser('qualify');s.add_argument('--out',type=Path,required=True);s.add_argument('--supplementary',type=Path);s.add_argument('--authorize-fixture-execution',action='store_true',required=True)
    s=sp.add_parser('verify');s.add_argument('--evidence',type=Path,required=True);s.add_argument('--supplementary',type=Path)
    a=p.parse_args()
    try:
        if a.op=='discover':r=read_json(ROOT/'spec/maturity3r2-abi.json')
        elif a.op=='compile':
            r=compile_module(a.source.read_bytes());new_path(a.out).write_bytes(canonical(r)+b'\n')
            r={'object_root':r['object_root'],'module':r['module'],**BOUNDARY}
        elif a.op=='link':
            r=link([read_json(x) for x in a.object],read_json(a.config));new_path(a.out).write_bytes(canonical(r)+b'\n');r={'image_root':r['image_root'],**BOUNDARY}
        elif a.op=='evaluate-source':
            from mcct_general2.source_oracle import check_sources,execute
            config=read_json(a.config);program=check_sources([x.read_bytes() for x in a.source],config)
            if a.input:
                with a.input.open('rb') as stream:raw=stream.read(config['limits']['input_max']+1)
            else:raw=b''
            r={'outcome':execute(program,raw),**BOUNDARY}
        elif a.op in ('evaluate','emit','build'):
            image=validate_image(read_json(a.image))
            if a.op=='evaluate':
                if a.input:
                    with a.input.open('rb') as f:raw=f.read(image['config']['limits']['input_max']+1)
                else:raw=b''
                r={'image_root':image['image_root'],'outcome':evaluate(image,raw),**BOUNDARY}
            elif a.op=='emit':
                out=new_path(a.out);out.mkdir();units=emit(image)
                for n,v in units.items():(out/n).write_bytes(v.encode('ascii'))
                r={'files':sorted(units),'executed':False,**BOUNDARY}
            else:
                q=build(image,new_path(a.out),a.compiler);r={'artifact':str(q),'executed':False,**BOUNDARY}
        else:
            from mcct_general2.campaign import qualify,verify
            r=qualify(new_path(a.out),a.supplementary,a.authorize_fixture_execution) if a.op=='qualify' else verify(a.evidence,a.supplementary)
        print(json.dumps(r,sort_keys=True,indent=2));return 3 if r.get('status')=='HELD_OR_DISAGREEMENT' else 0
    except (ValueError,OSError,RuntimeError) as e:
        print(json.dumps({'status':'SOURCE_REFUSED' if isinstance(e,SourceError) else 'HELD','reason':str(e),**BOUNDARY},sort_keys=True));return 2
if __name__=='__main__':raise SystemExit(main())
