#!/usr/bin/env python3
"""Operator-only focused plugin build and test. No installation, release, or source qualification.
The plugin was not built in Batch F; loading it is an explicit separate action.
"""
import argparse,ctypes as c,json,random,shutil,subprocess,sys
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mcct_common import ROOT,sha,dump,need
from mosaic_mcct.conventional import run

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--gcc',default='gcc');ap.add_argument('--gxx',default='g++');ap.add_argument('--out',type=Path,required=True);ap.add_argument('--authorize-candidate-load',action='store_true');a=ap.parse_args();need(a.authorize_candidate_load,'EXPLICIT_PLUGIN_LOAD_REQUIRED');out=a.out.resolve();need(ROOT not in out.parents and ROOT!=out,'OUTSIDE_SOURCE');out.mkdir(parents=True,exist_ok=False)
    gcc=Path(shutil.which(a.gcc) or a.gcc).resolve(strict=True);gxx=Path(shutil.which(a.gxx) or a.gxx).resolve(strict=True)
    def text(tool,args,label):return run([tool,*args],out,out/label).decode().strip()
    ver=text(gcc,['-dumpfullversion','-dumpversion'],'gcc-version');target=text(gcc,['-dumpmachine'],'gcc-target');need(text(gxx,['-dumpfullversion','-dumpversion'],'gxx-version')==ver and text(gxx,['-dumpmachine'],'gxx-target')==target,'TOOLCHAIN_VERSION_OR_TARGET');include=Path(text(gcc,['-print-file-name=plugin'],'plugin-dir'))/'include'
    if not (include/'gcc-plugin.h').is_file():dump(out/'summary.json',{'status':'HELD_PLUGIN_HEADERS_UNAVAILABLE','authority_effect':'NONE'});return 2
    plugin=out/'mosaic_carry.so';run([gxx,'-std=c++17','-fPIC','-shared','-fno-rtti','-I'+str(include),ROOT/'proposals/F/mosaic_carry.cc','-o',plugin],out,out/'plugin-build')
    # Each fixture compiled separately to make the expected rewrite count observable.
    mask=2**32-1;mask64=2**64-1;prefix='typedef unsigned int u32; typedef unsigned long long u64;\n_Static_assert(sizeof(u32)==4 && sizeof(u64)==8,"widths");\n'
    specs=[('carry','u32 f(u32 x,u32 y){return (x^y)+((x&y)<<1);}',32,True,lambda x,y:x+y),('commuted','u32 f(u32 x,u32 y){return ((y&x)<<1)+(y^x);}',32,True,lambda x,y:x+y),('nonmatch','u32 f(u32 x,u32 y){return (x^y)+((x&y)<<2);}',32,False,lambda x,y:(x^y)+((x&y)<<2)),('wide','u64 f(u64 x,u64 y){return (x^y)+((x&y)<<1);}',64,False,lambda x,y:x+y)]
    rng=random.Random(0x4d434354);rows=[]
    for name,src,width,expected,fn in specs:
        d=out/name;d.mkdir();(d/'fixture.c').write_text(prefix+src+'\n');calls=[];counts=[]
        for mode in ('baseline','plugin'):
            m=d/mode;m.mkdir();shutil.copyfile(d/'fixture.c',m/'fixture.c');args=['-O2','-fPIC','-ffreestanding','-fdump-tree-optimized']+(['-fplugin='+str(plugin)] if mode=='plugin' else []);run([gcc,*args,'-c','fixture.c','-o','fixture.o'],m,m/'compile');log=(m/'compile.stderr').read_text();counts.append(log.count('MCCT_PLUGIN_CARRY count=1'));run([gcc,'-shared','-nostdlib','-Wl,--no-undefined','fixture.o','-o','fixture.so'],m,m/'link');f=c.CDLL(str(m/'fixture.so')).f;t=c.c_uint32 if width==32 else c.c_uint64;f.argtypes=[t,t];f.restype=t;calls.append((f,sha(m/'fixture.o')))
        need(counts==[0,int(expected)],'PLUGIN_OCCURRENCE_'+name);m=(1<<width)-1;cases=[(0,0),(m,m),(m,1),(1,m),(0xaaaaaaaa,0x55555555)]+[(rng.getrandbits(width),rng.getrandbits(width)) for _ in range(256)]
        for x,y in cases:need(all(f(x,y)==(fn(x,y)&m) for f,h in calls),'PLUGIN_RUNTIME_'+name)
        rows.append({'fixture':name,'rewrite_counts':counts,'native_calls':2*len(cases),'objects':[h for f,h in calls]})
    dump(out/'summary.json',{'status':'FOCUSED_HOST_OBSERVATION_ONLY','plugin_sha256':sha(plugin),'gcc_sha256':sha(gcc),'gxx_sha256':sha(gxx),'version':ver,'target':target,'rows':rows,'authority_effect':'NONE','nonclaims':['NO_BOOTSTRAP','NO_GENERAL_REGRESSION','NO_UPSTREAM_NOVELTY','NO_RELEASE']});return 0
if __name__=='__main__':raise SystemExit(main())
