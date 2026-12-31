"""Local standing witness service; compiler imports are confined to worker adapters.
Reference authority is a candidate specification, not its own admission.
"""
from pathlib import Path
import json, hashlib, subprocess, sys, platform, shutil, os, time
from .reference import parse, run, PROFILES, SCALAR, STRUCTURED, SourceError, InputError, Held
from .evidence import compare, commitment, digest, canonical, BOUNDARY
ROOT=Path(__file__).resolve().parents[1]
SPEC=ROOT/'docs/HLIR-SEMANTICS.md'


def write(path,value):Path(path).write_bytes(json.dumps(value,sort_keys=True,indent=2,ensure_ascii=True,allow_nan=False).encode('ascii')+b'\n')
def filehash(p):return digest(Path(p).read_bytes())
def implementation(paths):return {str(Path(p).relative_to(ROOT)):filehash(p) for p in paths}
def normalize(p,result):
    if p.profile in (SCALAR,STRUCTURED):return result
    return {'status':result['status'],'output_hex':result['output'].hex()}
def load_json(raw):
    def pairs(xs):
        d={}
        for k,v in xs:
            if k in d:raise ValueError('DUPLICATE_JSON_KEY')
            d[k]=v
        return d
    def bad(x):raise ValueError('NONFINITE_JSON')
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=bad)
def input_value(p,c):
    if p.profile in (SCALAR,STRUCTURED):return c['inputs']
    return bytes.fromhex(c['input_hex'])

def ref_evaluate(raw,c,profile=None):
    p=parse(raw,profile);return normalize(p,run(p,input_value(p,c)))

def identity(p):
    return {'profile':p.profile,'source_sha256':digest(p.source),'syntax_root':p.identity(),'specification_sha256':filehash(SPEC),
            'reference_implementation':implementation([ROOT/'mcct_semantics/reference.py']),**BOUNDARY}

def discover():
    return {'schema':'mcct.witness.service.v1','operations':['discover','parse','evaluate','qualify','verify','compare','sh3-identities'],
        'profiles':list(PROFILES),'available_lanes':{'scalar':['inherited-reference','gcc-gimple','clang-llvm','riscv-model'],
        'structured':['inherited-reference','x86-64-native','aarch64-model'],'arena':['inherited-reference','baseline-native','compact-native','gcc-c-projection','clang-c-projection']},
        'native_host':'linux x86-64 only','scope':'AUTHORIZED_FRESH_SCRATCH_ARTIFACTS_ONLY','no_live_ugk':True,**BOUNDARY}


def prepare_compilers(work):
    # Bootstrap from checked HLIR source, never an archived executable.
    from mosaic_mcct.selfhost3.api import seed
    from mosaic_mcct.selfhost.campaign import native_run
    work=Path(work);work.mkdir(parents=True,exist_ok=False);out={}
    for kind in ('baseline','compact'):
        r=seed(kind);s=work/(kind+'-seed.elf');s.write_bytes(r['elf']);s.chmod(0o700)
        st,b=native_run(s,r['source'])
        if st!=0:raise RuntimeError('SEED_REFUSAL')
        p=work/(kind+'.elf');p.write_bytes(b);p.chmod(0o700)
        if native_run(p,r['source'])!=(0,b):raise RuntimeError('FIXED_POINT')
        out[kind]={'path':str(p.resolve()),'sha256':digest(b),'bytes':len(b),'seed_sha256':digest(r['elf']),'source_sha256':digest(r['source'])}
    return out

def qualify(raw,cases,out,*,profile=None,lanes=None,compilers=None,authorized=False):
    if not authorized:raise ValueError('EXPLICIT_SCRATCH_EXECUTION_OPT_IN_REQUIRED')
    out=Path(out).resolve()
    if out==ROOT or ROOT in out.parents or out.exists():raise ValueError('NEW_OUTPUT_OUTSIDE_SOURCE_REQUIRED')
    if type(cases) is not list or not 1<=len(cases)<=2048 or any(type(c) is not dict or type(c.get('case')) is not str for c in cases) or len({c['case'] for c in cases})!=len(cases):raise ValueError('CASE_DENOMINATOR')
    p=parse(raw,profile);subject=identity(p);out.mkdir(parents=True);(out/'source.hlir').write_bytes(raw);write(out/'cases.json',cases)
    if lanes is None:lanes=discover()['available_lanes']['scalar' if p.profile==SCALAR else 'structured' if p.profile==STRUCTURED else 'arena']
    lanes=list(lanes)
    allowed=discover()['available_lanes']['scalar' if p.profile==SCALAR else 'structured' if p.profile==STRUCTURED else 'arena']
    if not lanes or len(set(lanes))!=len(lanes) or not set(lanes)<=set(allowed):raise ValueError('LANE_SELECTION')
    if any(n in lanes for n in ('baseline-native','compact-native')) and compilers is None:compilers=prepare_compilers(out/'bootstrap')
    # Parent constructs independent reference results before loading any compiler adapter.
    oracle=[]
    for c in cases:
        try:oracle.append({'state':'OBSERVED','outcome':normalize(p,run(p,input_value(p,c)))})
        except Held as e:oracle.append({'state':'RESOURCE_HELD','outcome':None,'reason':str(e)})
        except InputError as e:raise InputError('CASE_INPUT:'+c['case']+':'+str(e)) from e
    write(out/'reference.json',oracle)
    write(out/'config.json',{'profile':p.profile,'lanes':lanes,'compilers':compilers or {}})
    evidence=[];started=time.time_ns()
    for lane in lanes:
        d=out/lane;d.mkdir();cmd=[sys.executable,'-B',str(ROOT/'tools/witness-worker.py'),str(out),lane]
        # Fixed worker code; supplied source is parsed before this boundary.
        e={**os.environ,'LC_ALL':'C','LANG':'C','TZ':'UTC','PYTHONDONTWRITEBYTECODE':'1','PYTHONHASHSEED':'0','PYTHONNOUSERSITE':'1'}
        try:
            q=subprocess.run(cmd,env=e,cwd=d,capture_output=True,timeout=180)
            (d/'worker.stdout').write_bytes(q.stdout);(d/'worker.stderr').write_bytes(q.stderr)
            if q.returncode!=0:raise RuntimeError('WORKER_EXIT_'+str(q.returncode))
            rr=load_json((d/'lane.json').read_bytes())
            if len(rr['observations'])!=len(cases):raise RuntimeError('WORKER_DENOMINATOR')
        except subprocess.TimeoutExpired as ex:
            (d/'worker.stdout').write_bytes(ex.stdout or b'');(d/'worker.stderr').write_bytes(ex.stderr or b'');rr={'method':lane,'state':'RESOURCE_HELD','reason':'WORKER_TIMEOUT','observations':[{'state':'RESOURCE_HELD','outcome':None} for _ in cases]};write(d/'lane.json',rr)
        except (OSError,ValueError,RuntimeError,KeyError) as ex:
            rr={'method':lane,'state':'ENVIRONMENT_FAILURE','reason':str(ex),'observations':[{'state':'ENVIRONMENT_FAILURE','outcome':None} for _ in cases]};write(d/'lane.json',rr)
        rr['artifacts']={f.relative_to(d).as_posix():filehash(f) for f in sorted(d.rglob('*')) if f.is_file() and f.name!='lane.json'}
        write(d/'lane.json',rr)
        evidence.append(rr)
    rows=[]
    for i,c in enumerate(cases):
        inp=input_value(p,c);input_root=commitment('MCCT.WITNESS.INPUT.V1',inp.hex() if isinstance(inp,bytes) else inp)
        refs=oracle[i];w=[{'id':n,**r['observations'][i]} for n,r in zip(lanes,evidence)]
        if 'expected' in c:w.append({'id':'external-expected','state':'OBSERVED','outcome':c['expected']})
        if refs['state']=='OBSERVED':r=compare(refs['outcome'],w)
        else:r={'reference':refs,'witnesses':w,'disposition':'RESOURCE_HELD' if refs['state']=='RESOURCE_HELD' else 'UNSUPPORTED','selection_eligible':False,**BOUNDARY}
        rows.append({'case':c['case'],'input_root':input_root,'comparison':r})
    counts={}
    for r in rows:
        k=r['comparison']['disposition'];counts[k]=counts.get(k,0)+1
    stable={'schema':'mcct.witness.case-set.v1','subject':subject,'lanes':lanes,'cases':rows,'denominator':len(rows),**BOUNDARY}
    write(out/'correspondence.json',stable)
    occurrence={'schema':'mcct.witness.occurrence.v1','correspondence_root':commitment('MCCT.WITNESS.CASE_SET.V1',stable),'host':{'os':platform.system(),'arch':platform.machine(),'release':platform.release(),'python':sys.version.split()[0]},'started_ns':started,'ended_ns':time.time_ns(),'tools':{n:filehash(shutil.which(n)) for n in ('gcc','clang') if shutil.which(n)},'configuration_root':commitment('MCCT.WITNESS.CONFIG.V1',load_json((out/'config.json').read_bytes())),'implementation_manifest_sha256':filehash(ROOT/'SHA256SUMS'),'lane_roots':{n:commitment('MCCT.WITNESS.LANE.V1',r) for n,r in zip(lanes,evidence)},**BOUNDARY}
    write(out/'occurrence.json',occurrence)
    summary={'schema':'mcct.witness.summary.v1','status':'PASS_BOUNDED' if counts=={'MATCH_BOUNDED':len(rows)} else 'HELD_OR_DISAGREEMENT','counts':counts,'correspondence_root':occurrence['correspondence_root'],'occurrence_root':commitment('MCCT.WITNESS.OCCURRENCE.V1',occurrence),'actual_native_execution':any(r.get('method_details',{}).get('actual_native') is True and any(x['state']=='OBSERVED' for x in r['observations']) for r in evidence),**BOUNDARY}
    write(out/'summary.json',summary);return summary

def verify(out):
    """Passive recomputation, no execution of retained artifacts."""
    d=Path(out);raw=(d/'source.hlir').read_bytes();cfg=load_json((d/'config.json').read_bytes());p=parse(raw,cfg['profile']);cs=load_json((d/'cases.json').read_bytes());ss=load_json((d/'correspondence.json').read_bytes());oc=load_json((d/'occurrence.json').read_bytes());su=load_json((d/'summary.json').read_bytes());ref=load_json((d/'reference.json').read_bytes())
    def need(b,r):
        if not b:raise ValueError(r)
    need(identity(p)==ss['subject'] and ss['denominator']==len(cs)==len(ref)==len(ss['cases']) and cfg['lanes']==ss['lanes'],'SUBJECT_OR_DENOMINATOR')
    need(commitment('MCCT.WITNESS.CONFIG.V1',cfg)==oc['configuration_root'] and filehash(ROOT/'SHA256SUMS')==oc['implementation_manifest_sha256'],'OCCURRENCE_CONFIGURATION')
    evidence=[load_json((d/n/'lane.json').read_bytes()) for n in cfg['lanes']]
    for n,r in zip(cfg['lanes'],evidence):
        need(len(r['observations'])==len(cs) and commitment('MCCT.WITNESS.LANE.V1',r)==oc['lane_roots'][n],'LANE_ROOT')
        need(set(r.get('artifacts',{}))=={f.relative_to(d/n).as_posix() for f in (d/n).rglob('*') if f.is_file() and f.name!='lane.json'},'ARTIFACT_INVENTORY')
        for f,h in r.get('artifacts',{}).items():
            q=(d/n/f).resolve();need((d/n).resolve() in q.parents and q.is_file() and filehash(q)==h,'ARTIFACT_ROOT')
    for i,c in enumerate(cs):
        rr=ref[i];inp=input_value(p,c);row=ss['cases'][i];need(row['case']==c['case'] and row['input_root']==commitment('MCCT.WITNESS.INPUT.V1',inp.hex() if isinstance(inp,bytes) else inp),'CASE_ID')
        try:new={'state':'OBSERVED','outcome':normalize(p,run(p,inp))}
        except Held as ex:new={'state':'RESOURCE_HELD','outcome':None,'reason':str(ex)}
        except InputError as ex:new={'state':'INPUT_REFUSED','outcome':{'status':'INPUT_REFUSED','reason':str(ex)}}
        need(new==rr,'REFERENCE_REPLAY')
        w=[{'id':n,**r['observations'][i]} for n,r in zip(cfg['lanes'],evidence)]
        if 'expected' in c:w.append({'id':'external-expected','state':'OBSERVED','outcome':c['expected']})
        if rr['state']=='OBSERVED':need(compare(rr['outcome'],w)==row['comparison'],'COMPARISON_REPLAY')
        else:need(row['comparison']['reference']==rr and row['comparison']['witnesses']==w,'HELD_REPLAY')
    need(commitment('MCCT.WITNESS.CASE_SET.V1',ss)==su['correspondence_root']==oc['correspondence_root'] and commitment('MCCT.WITNESS.OCCURRENCE.V1',oc)==su['occurrence_root'],'SUMMARY_ROOT')
    counts={}
    for row in ss['cases']:
        k=row['comparison']['disposition'];counts[k]=counts.get(k,0)+1
    need(counts==su['counts'] and su['status']==('PASS_BOUNDED' if counts=={'MATCH_BOUNDED':len(cs)} else 'HELD_OR_DISAGREEMENT'),'SUMMARY_COUNTS')
    need(su['actual_native_execution']==any(r.get('method_details',{}).get('actual_native') is True and any(x['state']=='OBSERVED' for x in r['observations']) for r in evidence),'NATIVE_EVIDENCE_LABEL')
    return {'status':'PASS_PASSIVE','cases':len(cs),'lanes':len(evidence),'archived_execution':False,**BOUNDARY}
