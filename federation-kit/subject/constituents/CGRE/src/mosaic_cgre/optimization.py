"""Installed research orchestration with exact sealed components and CEIR lowering.
No ambient authority; trusted operator paths; subprocess isolation is not a sandbox.
"""
import argparse,hashlib,io,json,os,subprocess,sys,tempfile,zipfile
from pathlib import Path,PurePosixPath
from .model import canonical,strict_json
DATA=Path(__file__).resolve().parent/'optimization_data'
PINS=json.loads((DATA/'pins.json').read_bytes())
VECTOR=('authority','capabilities','resources','dependencies','preconditions','effects','refusals','nondeterminism','recovery','observation','receipts','remainder')
DISPOSITIONS=('PRESERVED','REFINED','DEFERRED','REFUSED','GAP')

def sha(b): return hashlib.sha256(b).hexdigest()
def root(v): return sha(canonical(v))
def need(ok,code):
    if not ok: raise ValueError(code)
def verified_bytes(p,pin):
    b=p.read_bytes();need(sha(b)==pin,'EXACT_INPUT_PIN');return b

def stage_dir():
    # Explicit opt-in to the original mixed research/evidence archives.
    location=os.environ.get('CGRE_STAGE_DIR')
    if not location: raise FileNotFoundError('CGRE_STAGE_DIR_REQUIRED: supply the separate pinned research-stages directory')
    return Path(location).expanduser().resolve()

def unpack(stage,d):
    need(stage in [f'm{i}' for i in range(1,7)],'STAGE');name=f'Mosaic_CGRE_{stage.upper()}_R001.zip';top=f'CGRE_{stage.upper()}_R001'
    raw=verified_bytes(stage_dir()/name,PINS['stages'][name]);seen=set()
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        for i in z.infolist():
            p=PurePosixPath(i.filename);need(p.parts and p.parts[0]==top and not p.is_absolute() and '..' not in p.parts and '\\' not in i.filename and ':' not in i.filename and str(p) not in seen and (i.external_attr>>16)&0o170000!=0o120000,'ARCHIVE_PATH');seen.add(str(p))
        z.extractall(d)
    r=d/top;lines=(r/'SHA256SUMS').read_text().splitlines();expected={s.split('  ',1)[1]:s.split('  ',1)[0] for s in lines};actual={p.relative_to(r).as_posix():sha(p.read_bytes()) for p in r.rglob('*') if p.is_file() and p.name!='SHA256SUMS'};need(len(lines)==len(expected) and actual==expected,'STAGE_MANIFEST');return r

def stage_json(b):
    # Preserve child protocols (benchmark measurements may contain finite floats).
    def pairs(seq):
        d={}
        for k,v in seq:need(k not in d,'DUPLICATE_STAGE_KEY');d[k]=v
        return d
    def reject(_):raise ValueError('NONFINITE_STAGE_NUMBER')
    import math
    def number(x):
        v=float(x);need(math.isfinite(v),'NONFINITE_STAGE_NUMBER');return v
    return json.loads(b.decode('utf-8'),object_pairs_hook=pairs,parse_float=number,parse_constant=reject)

def delegate(stage,args,inputs=None):
    need(isinstance(args,list) and args and all(isinstance(x,str) for x in args),'STAGE_ARGS');need(not any(x=='--inputs' or x.startswith('--inputs=') for x in args),'DUPLICATE_INPUT_ROOT')
    with tempfile.TemporaryDirectory(prefix='cgre-installed-') as td:
        d=Path(td);r=unpack(stage,d);argv=[sys.executable,'-B',str(r/'tools'/f'{stage}.py'),*args]
        if inputs is not None:
            inbox=d/'inputs';inbox.mkdir()
            for name,pin in PINS['stages'].items(): (inbox/name).write_bytes(verified_bytes(stage_dir()/name,pin))
            for name,pin in PINS['external'].items():
                p=Path(inputs)/name
                if p.is_file(): (inbox/name).write_bytes(verified_bytes(p,pin))
            argv+=['--inputs',str(inbox)]
        # No untrusted execution profile or production authority.
        p=subprocess.run(argv,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=240,check=False)
        try: result=stage_json(p.stdout)
        except Exception: raise ValueError('STAGE_RESPONSE_NOT_JSON')
        return {'stage':stage,'exit_code':p.returncode,'response':result,'authority_effect':'NONE'}

def request(q):
    need(type(q) is dict and set(q)=={'domain','mode','frame','target'},'REQUEST_FIELDS')
    need(q['domain']=='render' and q['mode'] in ('all_distinct','cull_distinct','cull_alias','cull_alias_cache') and type(q['frame']) is int and 0<=q['frame']<5,'RENDER_PROFILE')
    need(q['target'] in ('CPU_REFERENCE','MOSAIC_NATIVE_GPU'),'TARGET');return q

def make_plan(q):
    q=request(q);source={'schema':'cgre.local-operation.v1','operation':'RENDER_M6_INTEGER_FRAME','request':q,'scope':'FIXED_LOCAL_FIXTURE','nonclaims':['NO_EFFECT_AUTHORITY','NO_GENERAL_GPU_EQUIVALENCE','NO_CANONICAL_GSOL_ADMISSION']};admission={'source_root':root(source),'standing':'LOCAL_FIXTURE_ONLY','purpose':'CORRESPONDENCE_EXPERIMENT','authority_effect':'NONE','capabilities':['PURE_COMPUTE']}
    graph=[{'id':'prepare','requires':[]},{'id':'render','requires':['prepare']},{'id':'witness','requires':['render']}]
    obligations=[]
    for k in VECTOR:
        row={'obligation':k,'disposition':'PRESERVED','mechanism':'FIXED_PROFILE','contract_root':root([source,k])}
        if k=='resources':row.update(disposition='REFINED',mechanism='FIXED_64x48_FRAME')
        if k in ('observation','receipts'):row.update(disposition='DEFERRED',mechanism='M6_PIXEL_REFERENCE_WITNESS')
        if k=='observation' and q['target']!='CPU_REFERENCE':row.update(disposition='GAP',mechanism='UNAVAILABLE_NATIVE_GPU_OBSERVER',contract_root=None)
        obligations.append(row)
    p={'schema':'cgre.gcml-derived.procedure.v2','paper_sha256':PINS['external']['Governed Controlled Machine Language (GCML) -- EFFB24262658.md'],'source':source,'admission':admission,'graph':graph,'capabilities':['PURE_COMPUTE'],'effects':[],'refusals':['HELD_TARGET','HELD_SCOPE','HELD_CORRESPONDENCE'],'resources':{'width':64,'height':48},'nondeterminism':'NONE_DECLARED_FOR_PIXEL_VALUES','obligations':obligations,'remainder':['CANONICAL_GSOL_MCIR_LAW_BINDING_HELD','NO_RUNTIME_EFFECT_CLOSURE'],'authority_effect':'NONE'};return dict(p,plan_root=root(p))

def lower(p):
    q=p['source']['request'];need(p==make_plan(q),'EXACT_PROFILE');blocked=[r['obligation'] for r in p['obligations'] if r['disposition'] in ('GAP','REFUSED')]
    if blocked:return {'standing':'HELD','gap':blocked,'target_species':'CEIR','artifact':None,'authority_effect':'NONE'}
    a={'schema':'cgre.ceir.local.v1','umbrella':'PEIR','execution_species':'CEIR','source_root':root(p['source']),'admission_root':root(p['admission']),'request':q,'procedural_graph':p['graph'],'obligations':p['obligations'],'capabilities':p['capabilities'],'effects':p['effects'],'refusals':p['refusals'],'resources':p['resources'],'nondeterminism':p['nondeterminism'],'remainder':p['remainder'],'implementation_archive':PINS['stages']['Mosaic_CGRE_M6_R001.zip'],'authority_effect':'NONE'}
    return {'standing':'PASS_LOCAL_PROFILE','artifact':dict(a,ceir_root=root(a)),'authority_effect':'NONE'}

def direct(q):
    # A separate direct CEIR construction, not a call to GCML plan/lower.
    q=request(q)
    if q['target']!='CPU_REFERENCE':return {'standing':'HELD','gap':['observation'],'target_species':'CEIR','artifact':None,'authority_effect':'NONE'}
    source={'schema':'cgre.local-operation.v1','operation':'RENDER_M6_INTEGER_FRAME','request':q,'scope':'FIXED_LOCAL_FIXTURE','nonclaims':['NO_EFFECT_AUTHORITY','NO_GENERAL_GPU_EQUIVALENCE','NO_CANONICAL_GSOL_ADMISSION']}
    admission={'source_root':root(source),'standing':'LOCAL_FIXTURE_ONLY','purpose':'CORRESPONDENCE_EXPERIMENT','authority_effect':'NONE','capabilities':['PURE_COMPUTE']}
    overrides={'resources':('REFINED','FIXED_64x48_FRAME'),'observation':('DEFERRED','M6_PIXEL_REFERENCE_WITNESS'),'receipts':('DEFERRED','M6_PIXEL_REFERENCE_WITNESS')}
    obligations=[{'obligation':k,'disposition':overrides.get(k,('PRESERVED','FIXED_PROFILE'))[0],'mechanism':overrides.get(k,('PRESERVED','FIXED_PROFILE'))[1],'contract_root':root([source,k])} for k in VECTOR]
    a={'schema':'cgre.ceir.local.v1','umbrella':'PEIR','execution_species':'CEIR','source_root':root(source),'admission_root':root(admission),'request':q,'procedural_graph':[{'id':'prepare','requires':[]},{'id':'render','requires':['prepare']},{'id':'witness','requires':['render']}],'obligations':obligations,'capabilities':['PURE_COMPUTE'],'effects':[],'refusals':['HELD_TARGET','HELD_SCOPE','HELD_CORRESPONDENCE'],'resources':{'width':64,'height':48},'nondeterminism':'NONE_DECLARED_FOR_PIXEL_VALUES','remainder':['CANONICAL_GSOL_MCIR_LAW_BINDING_HELD','NO_RUNTIME_EFFECT_CLOSURE'],'implementation_archive':PINS['stages']['Mosaic_CGRE_M6_R001.zip'],'authority_effect':'NONE'}
    return {'standing':'PASS_LOCAL_PROFILE','artifact':dict(a,ceir_root=root(a)),'authority_effect':'NONE'}

def execute(a):
    q=a['request'];expected=direct(q);need(expected['standing']=='PASS_LOCAL_PROFILE' and expected['artifact']==a,'CEIR_PIN')
    with tempfile.TemporaryDirectory(prefix='cgre-ceir-') as td:
        p=Path(td)/'request.json';p.write_bytes(canonical({'mode':q['mode'],'frame':q['frame']}));out=delegate('m6',['render','--input',str(p)])
    r=out['response'];need(out['exit_code']==0 and r['standing']=='PASS' and r['result']['standing']=='CHECKED_BOUNDED_LOCAL','RUNTIME_CORRESPONDENCE');v=r['result'];raw=bytes.fromhex(v['image_hex']);gold=json.loads((DATA/'render-fixtures.json').read_bytes());need(len(raw)==64*48 and sha(raw)==gold['frames'][q['frame']]['pixel_sha256'],'PIXEL_GOLDEN');return {'ceir_root':a['ceir_root'],'artifact_conformance':'PASS_LOCAL_PROFILE','lowerer_conformance':'FIXED_DISPATCH_CORRESPONDENCE','runtime_conformance':'BOUNDED_CPU_PIXEL_CORRESPONDENCE','observed_effect_path':'NOT_ESTABLISHED','discharged':['observation','receipts'],'observation_root':root(v),'result':v,'authority_effect':'NONE'}

def invoke(op,payload=None,*,inputs=None):
    if op=='discover': return {'schema':'cgre.optimization.catalogue.v1','umbrella':'PEIR','execution_species':['CEIR','PhysEIR'],'operations':['discover','stage','plan','lower','direct','execute'],'stages':PINS['stages'],'external_inputs':PINS['external'],'authority_effect':'NONE'}
    if op=='stage':return delegate(payload['stage'],payload['args'],inputs)
    if op=='plan':return make_plan(payload)
    if op=='lower':return lower(payload)
    if op=='direct':return direct(payload)
    if op=='execute':return execute(payload)
    raise ValueError('OPERATION')

def main(argv=None):
    p=argparse.ArgumentParser(prog='cgre optimize');p.add_argument('--inputs',type=Path);p.add_argument('operation',choices=['discover','plan','lower','direct','execute','m1','m2','m3','m4','m5','m6']);p.add_argument('args',nargs=argparse.REMAINDER);a=p.parse_args(argv)
    try:
        if a.operation.startswith('m'):
            out=delegate(a.operation,a.args,a.inputs);print(json.dumps(out['response'],sort_keys=True));return out['exit_code']
        q=None
        if a.operation!='discover':
            need(len(a.args)==1,'INPUT_FILE');b=Path(a.args[0]).read_bytes();need(len(b)<=1024*1024,'INPUT_LIMIT');q=strict_json(b.decode('utf-8'))
        else:need(not a.args,'DISCOVERY_ARGS')
        out=invoke(a.operation,q);print(json.dumps(out,sort_keys=True,allow_nan=False));return 3 if out.get('standing')=='HELD' else 0
    except (ValueError,KeyError,TypeError,OSError,subprocess.TimeoutExpired) as e:
        print(json.dumps({'standing':'HELD' if isinstance(e,(FileNotFoundError,subprocess.TimeoutExpired)) else 'REFUSED','reason':str(e)[:200],'authority_effect':'NONE'}));return 3 if isinstance(e,(FileNotFoundError,subprocess.TimeoutExpired)) else 2
