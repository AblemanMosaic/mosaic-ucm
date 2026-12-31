"""Fixed ordinary bootstrap qualification; passive verifier never executes artifacts."""
import hashlib, json, platform, shutil, subprocess, sys
from pathlib import Path
from mcct_boot4 import parser, declarations
from mcct_general2 import frontend as f, native, reference as ir, source_oracle as oracle
from mcct_general3 import direct

ROOT=parser.ROOT
BOUND=parser.BOUND
LANES={'scan':parser,'declarations':declarations}
WITNESSES=('regex_or_tree_reference','independent_hlir_source','checked_ir','direct_elf','gcc','clang')

def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,msg):
    if not ok:raise ValueError(msg)
def save(p,x):Path(p).write_bytes(f.canonical(x)+b'\n')
def load(p):return f.read_json(p)
def outcome(x):
    if x.get('status')=='COMPUTED':
        b=bytes.fromhex(x['output_hex']);return {'status':'COMPUTED','bytes':len(b),'sha256':sha(b),'records':int.from_bytes(b[:8],'little')}
    return x

def seal(d):
    (d/'SHA256SUMS').write_bytes(''.join(sha(p.read_bytes())+'  '+p.relative_to(d).as_posix()+'\n' for p in sorted(d.rglob('*')) if p.is_file() and p.name!='SHA256SUMS').encode('ascii'))
def check_manifest(d):
    actual={p.relative_to(d).as_posix():sha(p.read_bytes()) for p in d.rglob('*') if p.is_file() and p!=d/'SHA256SUMS'}
    need(not any(p.is_symlink() for p in d.rglob('*')),'SYMLINK');expected={}
    for line in (d/'SHA256SUMS').read_text('ascii').splitlines():
        h,n=line.split('  ',1);need(n not in expected,'DUPLICATE_MANIFEST');expected[n]=h
    need(actual==expected,'MANIFEST');return len(actual)

def build(lane,d):
    im,_=LANES[lane].make();d.mkdir(parents=True,exist_ok=False);save(d/'image.json',im);p=direct.write(im,d/'direct');return p

def metadata():
    versions={}
    for c in ('gcc','clang'):
        exe=shutil.which(c);need(exe is not None,'MISSING_'+c);p=Path(exe).resolve();versions[c]={'version':subprocess.check_output([exe,'--version'],text=True).splitlines()[0],'sha256':sha(p.read_bytes())}
    return {'system':platform.platform(),'machine':platform.machine(),'python':sys.version,'tools':versions}

def expected_row(lane,c):
    r=c['raw'];x=LANES[lane].reference(r);tree_match=None
    if lane=='scan' and x['status']=='COMPUTED':
        tree=parser.decode(r,bytes.fromhex(x['output_hex']));tree_match=(tree==f.parse(r)==oracle.read_module(r));need(tree_match,'TREE_CORRESPONDENCE')
    return {'id':c['id'],'source_file':c['file'],'input_bytes':len(r),'input_sha256':sha(r),'expected':outcome(x),'tree_correspondence':tree_match},x

def summary(rows):
    return {'schema':'mcct.bootstrap4.qualification.v1','status':'PASS' if all(r['match'] for r in rows) else 'HELD_WITNESS_DISAGREEMENT','cases':len(rows),'matches':sum(r['match'] for r in rows),'native_observations':len(rows)*3,'hlir_interpreter_observations':len(rows)*2,'tree_correspondence':sum(r['tree_correspondence'] is True for r in rows),'by_lane':{k:{'cases':sum(r['lane']==k for r in rows),'computed':sum(r['lane']==k and r['expected']['status']=='COMPUTED' for r in rows)} for k in LANES},'live_effect_grants':0,**BOUND}

def qualify(d,authorized):
    need(authorized,'EXPLICIT_FIXTURE_AUTHORIZATION_REQUIRED');need(sys.platform=='linux' and platform.machine()=='x86_64','NATIVE_HOST');d.mkdir(parents=True,exist_ok=False);save(d/'environment.json',metadata());rows=[]
    for lane,mod in LANES.items():
        p=build(lane,d/lane);im,src=mod.make();g=native.build(im,d/lane/'gcc','gcc');c=native.build(im,d/lane/'clang','clang')
        for case in mod.roster():
            r=case['raw'];row,x=expected_row(lane,case);obs={'regex_or_tree_reference':x,'independent_hlir_source':oracle.execute(src,r),'checked_ir':ir.evaluate(im,r),'direct_elf':direct.run(p,r,'rec_ru'),'gcc':native.run(g,r),'clang':native.run(c,r)}
            match=all(v==x for v in obs.values());row.update(lane=lane,observations={k:outcome(v) for k,v in obs.items()},match=match)
            if not match:save(d/f'disagreement-{len(rows)}.json',{'raw_hex':r.hex(),'observations':obs});rows.append(row);save(d/'cases.json',rows);save(d/'summary.json',summary(rows));seal(d);return summary(rows)
            rows.append(row)
        print(f'{lane}: {len(mod.roster())} cases',file=sys.stderr,flush=True)
    save(d/'cases.json',rows);s=summary(rows);save(d/'summary.json',s)
    subject={'schema':'mcct.bootstrap4.subject.v1','source_files':{p.relative_to(ROOT).as_posix():sha(p.read_bytes()) for p in sorted(parser.SOURCE.parent.glob('*.hlir'))},'images':{k:load(d/k/'image.json')['image_root'] for k in LANES},'direct_elf':{k:sha((d/k/'direct/entry.elf').read_bytes()) for k in LANES},'roster':[{k:r[k] for k in ('lane','id','input_sha256','input_bytes')} for r in rows],**BOUND}
    corr={'schema':'mcct.bootstrap4.correspondence.v1','subject_root':f.root('MCCT.BOOT4.SUBJECT.V1',subject),'cases':rows,'summary':s}
    occ={'schema':'mcct.bootstrap4.occurrence.v1','correspondence_root':f.root('MCCT.BOOT4.CORRESPONDENCE.V1',corr),'environment':load(d/'environment.json'),'artifacts':{p.relative_to(d).as_posix():sha(p.read_bytes()) for p in sorted(d.rglob('*')) if p.is_file()}}
    save(d/'identity.json',{'subject':subject,'subject_root':f.root('MCCT.BOOT4.SUBJECT.V1',subject),'correspondence':corr,'correspondence_root':f.root('MCCT.BOOT4.CORRESPONDENCE.V1',corr),'occurrence':occ,'occurrence_root':f.root('MCCT.BOOT4.OCCURRENCE.V1',occ)})
    seal(d);return s

def verify(d):
    count=check_manifest(d);rows=load(d/'cases.json');i=0
    for lane,mod in LANES.items():
        im,_=mod.make();need(load(d/lane/'image.json')==im,'IMAGE_REBUILD');elf,frags,receipt=direct.build(im);need((d/lane/'direct/entry.elf').read_bytes()==elf,'ELF_REBUILD');need(load(d/lane/'direct/build.json')==receipt,'BUILD_REBUILD')
        for frag in frags:need(load(d/lane/'direct'/(frag['name']+'.fragment.json'))==frag,'FRAGMENT_REBUILD')
        for compiler in ('gcc','clang'):
            for name,text in native.emit(im).items():need((d/lane/compiler/name).read_bytes()==text.encode('ascii'),'C_REBUILD')
        for case in mod.roster():
            r,x=expected_row(lane,case);r.update(lane=lane,observations={k:outcome(x) for k in WITNESSES},match=True);need(i<len(rows) and rows[i]==r,'CASE_CORRESPONDENCE');i+=1
    need(i==len(rows) and summary(rows)==load(d/'summary.json'),'SUMMARY');ident=load(d/'identity.json');sub=ident['subject'];corr=ident['correspondence'];occ=ident['occurrence']
    expected_sub={'schema':'mcct.bootstrap4.subject.v1','source_files':{p.relative_to(ROOT).as_posix():sha(p.read_bytes()) for p in sorted(parser.SOURCE.parent.glob('*.hlir'))},'images':{k:load(d/k/'image.json')['image_root'] for k in LANES},'direct_elf':{k:sha((d/k/'direct/entry.elf').read_bytes()) for k in LANES},'roster':[{k:r[k] for k in ('lane','id','input_sha256','input_bytes')} for r in rows],**BOUND}
    need(sub==expected_sub and ident['subject_root']==f.root('MCCT.BOOT4.SUBJECT.V1',sub),'SUBJECT');need(corr=={'schema':'mcct.bootstrap4.correspondence.v1','subject_root':ident['subject_root'],'cases':rows,'summary':summary(rows)} and ident['correspondence_root']==f.root('MCCT.BOOT4.CORRESPONDENCE.V1',corr),'CORRESPONDENCE');need(occ['correspondence_root']==ident['correspondence_root'] and occ['environment']==load(d/'environment.json') and ident['occurrence_root']==f.root('MCCT.BOOT4.OCCURRENCE.V1',occ),'OCCURRENCE')
    actual={p.relative_to(d).as_posix():sha(p.read_bytes()) for p in sorted(d.rglob('*')) if p.is_file() and p.name not in ('SHA256SUMS','identity.json','REVIEW-HANDOFF.md','unit-tests.log','parent-verification.json','verification.json')};need(actual==occ['artifacts'],'OCCURRENCE_ARTIFACTS')
    return {'status':'PASS','manifest_entries':count,'cases':i,'direct_elf_rebuilds':len(LANES),'archived_execution':False,**BOUND}
