"""Read-only, pinned research runtime. No execution admission or external dispatch."""
from __future__ import annotations
import hashlib, importlib.util, json, sys, tempfile, subprocess, zipfile, time
from pathlib import Path, PurePosixPath
ROOT=Path(__file__).resolve().parents[1]
D_NAME='Mosaic_Semantic_Computational_Optimization_Atlas_D_R001.zip'
D_SHA='f2c910c2173501d835ed57888a573cb938851aac9abf0a7e19c6474e3bcb69fb'

def need(ok,code):
    if not ok: raise ValueError(code)
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode('utf8')
def digest(x):return hashlib.sha256(canonical(x)).hexdigest()
def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()
def read(p):return json.loads(Path(p).read_bytes())
def write(p,x):Path(p).write_bytes(canonical(x)+b'\n')
def now():return time.perf_counter_ns()
def envelope(x):return {'standing':'INFORMATION_ONLY','authority_effect':'NONE','execution_authorized':False,'result':x}
def load_module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def extract_d(dest):
    p=ROOT/'predecessor'/D_NAME;need(sha(p)==D_SHA,'D_ARCHIVE_PIN')
    with zipfile.ZipFile(p) as z:
        seen=set()
        for x in z.infolist():
            q=PurePosixPath(x.filename);need(not q.is_absolute() and '..' not in q.parts and '\\' not in x.filename and ':' not in x.filename and q not in seen and (x.external_attr>>16)&0o170000!=0o120000,'ZIP_PATH');seen.add(q)
        z.extractall(dest)
    need((Path(dest)/'VERIFY.py').is_file(),'ARCHIVE_ROOT');return Path(dest)

class Session:
    """Single trusted pinned family per process. All runtime preparation is disposable."""
    active=False
    def __init__(self,inputs,full=False):self.inputs=Path(inputs);self.full=full
    def __enter__(self):
        need(not Session.active,'ACTIVE_SESSION');
        reserved=('ultra','atlas_b','transfer','mosaic_cgre','ucm','uclop','semcrys','semcrys_core','semcrys_lite','streaming_legend','cgre_m5')
        need(not any(k.split('.')[0] in reserved for k in sys.modules),'FRESH_PROCESS_REQUIRED');Session.active=True;self.oldpath=sys.path[:];self.oldmodules=set(sys.modules);self.tmp=tempfile.TemporaryDirectory(prefix='atlas-e-');self.paths={};self.checks={};start=now()
        try:
            w=Path(self.tmp.name);d=extract_d(w/'D');self.paths['D']=d
            self.checks['D']=subprocess.check_output([sys.executable,'-B',str(d/'VERIFY.py')],cwd=d,text=True).strip()
            self.d=load_module('atlas_d_run',d/'tools/run.py');self.t=self.d.t
            for k in ['C','B','SemCrys']+(['CGRE','UCM','M5'] if self.full else []):
                p=self.paths['D' if k=='C' else 'C']/'predecessor'/self.d.PIN[k][0] if k in ('C','B') else self.inputs/self.d.PIN[k][0]
                v=self.d.extract(p,k,w/k);self.paths[k]=v
                if k in ('C','B','CGRE','M5') and (v/'VERIFY.py').exists():self.checks[k]=self.d.verify(v)
            # Import only through exact source paths, not independently invented equivalents.
            sys.path[:0]=[str(p/'src') for p in self.paths.values()]
            import ultra,atlas_b
            self.u=ultra;self.b=atlas_b;self.extension=read(d/'data/extension.json');self.b.CONTRACTS['O054']=self.extension
            if self.full:
                from uclop.canonical import root
                v=self.paths['UCM'];m=read(v/'MANIFEST.json');need(root({k:x for k,x in m.items() if k!='root'})==m['root'],'UCM_MANIFEST_ROOT')
                for x in m['members']:
                    p=v/x['path'];need(p.stat().st_size==x['bytes'] and sha(p)==x['sha256'],'UCM_MEMBER')
                self.checks['UCM_members']=len(m['members'])
            self.setup_ns=now()-start;return self
        except BaseException:self.__exit__(*sys.exc_info());raise
    def __exit__(self,*args):
        sys.path[:]=self.oldpath;prefix=str(Path(self.tmp.name).resolve())
        for k,m in list(sys.modules.items()):
            if k not in self.oldmodules and str(getattr(m,'__file__','')).startswith(prefix):sys.modules.pop(k,None)
        self.tmp.cleanup();Session.active=False
    def store(self,version='v4'):
        need(version in ('v3','v4'),'VERSION');return self.u.Store(self.paths['D']/'legend/v3' if version=='v3' else ROOT/'legend/v4','seekable')
    def screen(self,store,key,ctx,scope='whole',record=None):
        r=store.by_id('MOTIF',key) if record is None else record;contract=self.b.CONTRACTS[key]
        need(r['kind']=='MOTIF' and r['key']==key,'RECORD_SCOPE')
        if key=='O054':
            # O054's typed contract was added by D and is not embedded in C's motif payload.
            need(contract==self.extension,'EXTENSION_PIN')
        else:need(r['payload']['contract']==contract,'SCREEN_CONTRACT_BINDING')
        return self.b.screen(key,ctx,scope)
    def compose(self,store,key,ctx):
        r=store.by_id('RECIPE',key);recipe=r['payload'].get('recipe',r['payload']);need(recipe.get('id')==key,'RECIPE_ID')
        # Bind each motif once; the original B engine performs the stage evaluations.
        for key in dict.fromkeys(stage['motif'] for stage in recipe['stages']):
            r=store.by_id('MOTIF',key)
            need(key=='O054' and self.b.CONTRACTS[key]==self.extension or key!='O054' and r['payload']['contract']==self.b.CONTRACTS[key],'COMPOSITION_CONTRACT_BINDING')
        return self.b.compose_record(recipe,ctx)
    def builder(self):return load_module('atlas_c_builder',self.paths['C']/'tools/build.py')
    def recheck(self):
        for k in ('SemCrys','CGRE','UCM','M5'):
            if k in self.paths:need(sha(self.inputs/self.d.PIN[k][0])==self.d.PIN[k][1],'INPUT_CHANGED:'+k)
