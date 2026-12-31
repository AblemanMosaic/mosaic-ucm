#!/usr/bin/env python3
"""Build only the exact pinned packed kernel; never download dependencies or reuse results."""
import argparse,json,os,platform,subprocess,sys,time,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from mosaic_aclab.core import sha,need,root
from mosaic_aclab.realizations import Packed
from mosaic_aclab.batch_b import exercise_b

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--cgre-zip',required=True,type=Path);p.add_argument('--atlas-zip',required=True,type=Path);p.add_argument('--work',required=True,type=Path);p.add_argument('--output',required=True,type=Path);p.add_argument('--cc',choices=('gcc','clang'),default='gcc');a=p.parse_args()
    pins=json.loads((ROOT/'src/mosaic_aclab/pins.json').read_text());a.work=a.work.resolve();a.output=a.output.resolve();need(ROOT not in a.work.parents and ROOT not in a.output.parents and a.work!=ROOT and a.output!=ROOT,'OUTPUT_INSIDE_SOURCE');need(a.work!=a.output and a.work not in a.output.parents and a.output not in a.work.parents,'OUTPUT_WORK_OVERLAP');a.work.mkdir(parents=True,exist_ok=False);need(not a.output.exists(),'OUTPUT_EXISTS');logs=[]
    def cmd(args):
        r=subprocess.run([str(x) for x in args],capture_output=True,text=True,check=True,timeout=120);logs.append({'argv':[str(x) for x in args],'stdout':r.stdout,'stderr':r.stderr});return r.stdout
    cmd([sys.executable,'-B',ROOT/'VERIFY.py']);t=time.perf_counter_ns()
    for kind,path in [('cgre',a.cgre_zip),('atlas',a.atlas_zip)]:
        v=pins[kind];need(sha(path)==v['sha256'],'ARCHIVE_PIN_MISMATCH_'+kind);z=zipfile.ZipFile(path);z.extractall(a.work);cmd([sys.executable,'-B',a.work/v['directory']/'VERIFY.py'])
    cg=a.work/pins['cgre']['directory'];atlas=a.work/pins['atlas']['directory'];snap=json.loads((atlas/'legend/v4/snapshot.json').read_text());need(snap['root']==pins['atlas']['snapshot_root'] and snap['registry_root']==pins['atlas']['registry_root'],'ATLAS_PIN');keys={'O022','O041','O048','O049','O035'};motifs=[{k:r[k] for k in ('key','title','record_root','local_integer','standing')} for r in snap['directory'] if r['key'] in keys];need(len(motifs)==len(keys),'MOTIF_ROSTER')
    dep_ns=time.perf_counter_ns()-t;sys.path.insert(0,str(cg/'src'));build=a.work/'build'
    ver=cmd([a.cc,'--version']).splitlines()[0];cmd(['cmake','-S',cg,'-B',build,'-DCMAKE_BUILD_TYPE=Release','-DCGRE_BUILD_ENGINE=OFF','-DCGRE_BUILD_REL=OFF','-DCMAKE_C_COMPILER='+a.cc]);cmd(['cmake','--build',build,'--parallel','2']);cmd(['ctest','--test-dir',build,'--output-on-failure']);libs=list(build.rglob('libcgrk_packed.so'));need(len(libs)==1,'LINUX_PACKED_LIBRARY_REQUIRED');lib=libs[0]
    t=time.perf_counter_ns();h=sha(lib);packed=Packed(lib,h);load_ns=time.perf_counter_ns()-t
    clang_ver=cmd(['clang','--version']).splitlines()[0];report=exercise_b(a.output,a.work,packed,motifs,{'python':sys.version,'platform':platform.platform(),'compiler':ver,'llvm_frontend':clang_ver,'cgre_archive_sha256':pins['cgre']['sha256'],'atlas_archive_sha256':pins['atlas']['sha256'],'atlas_snapshot_root':snap['root'],'atlas_registry_root':snap['registry_root'],'native_library_sha256':h,'archive_verify_extract_ns':dep_ns,'library_hash_and_load_ns':load_ns,'experiment_source_manifest_sha256':sha(ROOT/'SHA256SUMS')},'clang',cmd)
    (a.output/'build-log.json').write_text(json.dumps(logs,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
