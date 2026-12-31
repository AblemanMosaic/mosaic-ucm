#!/usr/bin/env python3
"""Turn 4 R005 source-diverse bootstrap and passive evidence receiver."""
import argparse,json,sys,shutil
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))

def new(p):
    p=p.resolve()
    if p.exists() or p==ROOT or ROOT in p.parents:raise ValueError('NEW_OUTPUT_OUTSIDE_SOURCE_REQUIRED')
    return p

def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='op',required=True);s.add_parser('discover')
    b=s.add_parser('build-source-seed');b.add_argument('--out',type=Path,required=True);b.add_argument('--compiler',choices=['gcc','clang'],required=True)
    q=s.add_parser('qualify');q.add_argument('--out',type=Path,required=True);q.add_argument('--supplementary',type=Path);q.add_argument('--authorize-fixture-execution',action='store_true',required=True)
    v=s.add_parser('verify');v.add_argument('--evidence',type=Path,required=True);v.add_argument('--supplementary',type=Path)
    a=p.parse_args()
    try:
        if a.op=='discover':result=json.loads((ROOT/'spec/maturity4r5-abi.json').read_text())
        elif a.op=='build-source-seed':
            from mcct_boot4r5 import seed
            d=new(a.out);d.mkdir(parents=True)
            for stage in seed.STAGES:
                raw,cfg=seed.source_set(stage);f=seed.build(raw,cfg,d/stage,a.compiler);shutil.copy2(f,d/(stage+'.elf'))
            # Report project modules loaded in this fresh isolated process.
            modules=sorted(n for n in sys.modules if n.startswith(('mcct','mosaic_mcct')))
            allowed=['mcct_boot4r5','mcct_boot4r5.seed','mcct_general2','mcct_general2.source_oracle']
            if modules!=allowed:raise ValueError('UNEXPECTED_SOURCE_SEED_IMPORTS:'+str(modules))
            result={'project_imports':modules,'compiler':a.compiler,'executed':False,'standing':'INFORMATION_ONLY','authority_effect':'NONE'}
            (d/'seed-imports.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
        else:
            from mcct_boot4r5 import campaign
            result=campaign.qualify(new(a.out),a.supplementary,a.authorize_fixture_execution) if a.op=='qualify' else campaign.verify(a.evidence.resolve(),a.supplementary)
        print(json.dumps(result,indent=2,sort_keys=True));return 0
    except (ValueError,OSError,RuntimeError) as e:
        print(json.dumps({'status':'HELD','reason':str(e),'standing':'INFORMATION_ONLY','authority_effect':'NONE'}));return 2
if __name__=='__main__':raise SystemExit(main())
