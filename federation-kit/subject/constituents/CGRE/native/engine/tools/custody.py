#!/usr/bin/env python3
"""Observed Linux build/runtime custody; not a hermetic toolchain attestation."""
import argparse,hashlib,json,os,re,shlex,shutil,subprocess
from pathlib import Path

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def capture(p,records):
 p=Path(p)
 if p.is_absolute() and p.is_file():
  q=p.resolve();records[str(p)]={'resolved':str(q),'sha256':sha(q),'size':q.stat().st_size}
def output(cmd):return subprocess.check_output(cmd,text=True,stderr=subprocess.STDOUT)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--gcc-build',type=Path,required=True);p.add_argument('--clang-build',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();records={};tools={};builds={}
 for name in ('gcc','clang','cmake','pkg-config','ld','as','ar','ranlib','make','python3','nm','readelf','ldd'):
  path=Path(shutil.which(name)).resolve();capture(path,records);tools[name]={'path':str(path),'version':output([str(path),'--version']).splitlines()[0]}
 for compiler in ('gcc','clang'):
  for sub in ('cc1','cc1plus','collect2','ld','as','ar','ranlib'):
   try:
    x=output([compiler,'-print-prog-name='+sub]).strip();path=Path(x) if x.startswith('/') else Path(shutil.which(x) or x);capture(path,records)
   except subprocess.CalledProcessError:pass
 for name,build in [('gcc',a.gcc_build),('clang',a.clang_build)]:
  build=build.resolve();inputs={};binaries={}
  for f in sorted(build.rglob('*')):
   if f.name in ('link.txt','flags.make','CMakeCache.txt') or f.suffix=='.d':
    if not f.is_file():continue
    inputs[f.relative_to(build).as_posix()]=sha(f)
    if f.suffix=='.d':
     # CMake/GCC/Clang Make dependencies use escaped spaces and backslash-newline.
     for t in shlex.split(f.read_text().replace('\\\n',' ').split(':',1)[-1]):capture(t,records)
    elif f.name=='link.txt':
     for t in shlex.split(f.read_text()):capture(t,records)
  for n in ('cg4','cg5_numeric_check','cg2_test'):
   b=build/n;capture(b,records);libs={};ldd=output(['ldd',str(b)])
   for line in ldd.splitlines():
    match=re.search(r'(?:=>\s*)?(/\S+)',line)
    if match:capture(match.group(1),libs);capture(match.group(1),records)
   binaries[n]={'sha256':sha(b),'libraries':libs,'undefined_symbols':output(['nm','-u',str(b)]).splitlines()}
  builds[name]={'build_inputs':inputs,'binaries':binaries}
 body={'schema':'mosaic.cgre.r5.observed-toolchain-custody.v1','tools':tools,'observed_files':records,'builds':builds,'standing':'OBSERVED_HOST_CUSTODY_NOT_HERMETIC_NOT_REGISTERED','authority_effect':'NONE','limitations':['not a trace of every opened build input','no immutable compiler sysroot, package signature or reproducible build attestation','undefined symbol inventory is not effect closure','not registered MCRM custody']};a.out.write_text(json.dumps(body,indent=2,sort_keys=True)+'\n');print('observed files:',len(records))
if __name__=='__main__':main()
