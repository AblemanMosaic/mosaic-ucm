"""Bounded ordinary qualification; private input never copied to evidence.
Replay records bind source, linked images, observations and host artifacts.
"""
import hashlib, json, platform, shutil, struct, subprocess, sys, zipfile
from pathlib import Path
from .frontend import compile_module,link,read_json,canonical,root,validate_image,BOUNDARY
from .reference import evaluate
from .native import build,run,emit
from mcct_semantics.evidence import compare,digest
from mcct_semantics.receipt_shadow import linkage_wire,root_body,reference_bytes,PROFILES
from mcct_semantics.reference import parse as old_parse,run as old_run
ROOT=Path(__file__).resolve().parents[1];FIX=ROOT/'fixtures/maturity3'
PIN='2381a515e1e8c9e82f2157e2eefece8dd8d7da6b6e1ab664f127642ac4003690'
FIXED='2d293af420c5c153a46b0c653f9fa7b4addb94e565aa95fa510abdf09072037f'
BOUNDARY={**BOUNDARY,'g0':'CLOSED','live_effect_grants':0}
def need(ok,reason):
    if not ok:raise ValueError(reason)
def write(p,v):p.write_bytes(canonical(v)+b'\n')
def good(n):return {'status':'COMPUTED','value':n}
def no(status,reason):return {'status':status,'reason':reason}
def image(names,config):return link([compile_module((FIX/(n+'.hlir')).read_bytes()) for n in names],config)
def make_images():
    j=read_json(FIX/'journal-config.json');r=read_json(FIX/'recursion-config.json')
    result={'journal':image(('bytes','journal'),j),'recursion':image(('recursion',),r),'control':image(('control',),read_json(FIX/'control-config.json'))}
    for k,v in [('fuel',1),('call_depth',3),('heap_cells',1),('allocations',0)]:
        result['recursion_'+k]=image(('recursion',),{'entry':r['entry'],'limits':{**r['limits'],k:v}})
    result['journal_loop']=image(('bytes','journal'),{'entry':j['entry'],'limits':{**j['limits'],'loop_limit':7}})
    return result

def private_wire(p):
    need(digest(Path(p).read_bytes())==PIN,'SUPPLEMENTARY_PIN')
    with zipfile.ZipFile(p) as z:ev=[json.loads(b) for b in z.read('supplementary-r001/receipts/state/ucm/journal/EVENTS.jsonl').splitlines()]
    roots=[hashlib.sha256(reference_bytes(root_body(e,'event_root'),PROFILES[0])).digest() for e in ev]
    need(len(ev)==138 and all(r.hex()==e['event_root'] for r,e in zip(roots,ev)),'RECORDED_ROOTS')
    return linkage_wire(ev,roots),len(ev)

def cases(supp=None):
    rows=[]
    def add(id,program,raw,expected,private=False):rows.append({'id':id,'program':program,'raw':raw,'expected':expected,'private':private})
    def wire(n):
        rs=[hashlib.sha256(('synthetic-%d'%i).encode()).digest() for i in range(n)];ev=[{'sequence':i+1,'event_root':r.hex(),'predecessor':(rs[i-1] if i else bytes(32)).hex()} for i,r in enumerate(rs)];return linkage_wire(ev,rs)
    for n in (0,1,2,32,1024):add('journal_'+str(n),'journal',wire(n),good(n))
    add('journal_short','journal',bytes(7),no('REFUSED','REQUIRE'))
    add('journal_length','journal',wire(2)[:-1],no('REFUSED','REQUIRE'))
    w=bytearray(wire(2));w[8]=2;add('journal_sequence','journal',bytes(w),no('REFUSED','REQUIRE'))
    w=bytearray(wire(2));w[16]^=1;add('journal_root','journal',bytes(w),no('REFUSED','REQUIRE'))
    w=bytearray(wire(2));w[8+104+72]^=1;add('journal_predecessor','journal',bytes(w),no('REFUSED','REQUIRE'))
    add('journal_input_limit','journal',bytes(131073),no('INPUT_REFUSED','INPUT_LIMIT'))
    add('recursion_alias','recursion',b'',good(57))
    for k,reason in [('fuel','FUEL'),('call_depth','CALL_DEPTH'),('heap_cells','HEAP_CELLS'),('allocations','ALLOCATIONS')]:add('recursion_'+k,'recursion_'+k,b'',no('RESOURCE_HELD',reason))
    add('journal_loop','journal_loop',wire(1),no('RESOURCE_HELD','LOOP_LIMIT'))
    for n,expected in enumerate([good(0),good(9),no('REFUSED','SHIFT_RANGE'),no('REFUSED','BOUNDS'),good(0),no('REFUSED','INPUT_BOUNDS'),good(1)]):add('control_'+str(n),'control',bytes([n]),expected)
    if supp:
        w,n=private_wire(supp);add('recorded_journal','journal',w,good(n),True)
    return rows

def legacy_outcome(st,output):
    if st==0 and len(output)==8:return good(struct.unpack('<Q',output)[0])
    if st==10 and output==b'':return no('REFUSED','REQUIRE')
    return no('ENVIRONMENT_FAILURE','LEGACY_OUTCOME')

def legacy_app(out):
    from mosaic_mcct.selfhost3.api import seed
    from mosaic_mcct.selfhost.campaign import native_run
    from mosaic_mcct.selfhost2.campaign import putexe
    out.mkdir();s=seed('compact');p=putexe(out/'seed.elf',s['elf']);st,b=native_run(p,s['source']);need(st==0 and digest(b)==FIXED,'FIXED_POINT');g=putexe(out/'stage2.elf',b);st,b2=native_run(g,s['source']);need(st==0 and b==b2,'FIXED_POINT_2');g3=putexe(out/'stage3.elf',b2);raw=(ROOT/'fixtures/maturity2/linkage.hlir').read_bytes();st,app=native_run(g,raw);need(st==0 and (st,app)==native_run(g3,raw),'LEGACY_LINKAGE_BUILD');return putexe(out/'linkage.elf',app)

def artifacts(d):return {p.relative_to(d).as_posix():digest(p.read_bytes()) for p in sorted(d.rglob('*')) if p.is_file() and p.name not in ('occurrence.json','summary.json')}
def observation(id,outcome):return {'id':id,'state':'ENVIRONMENT_FAILURE' if outcome['status']=='ENVIRONMENT_FAILURE' else 'OBSERVED','outcome':None if outcome['status']=='ENVIRONMENT_FAILURE' else outcome}
def manifest_hash():return digest((ROOT/'SHA256SUMS').read_bytes())
def summary(subject,rows):
    counts={}
    for r in rows:
        k=r['comparison']['disposition'];counts[k]=counts.get(k,0)+1
    matched=all(r['comparison']['disposition']=='MATCH_BOUNDED' and r['comparison']['reference']==r['expected'] and r['expected']['status']!='ENVIRONMENT_FAILURE' for r in rows)
    return {'schema':'mcct.maturity3.summary.v1','status':'PASS_BOUNDED' if matched else 'HELD_OR_DISAGREEMENT','cases':len(rows),'counts':counts,'native_observations':sum(w['id'] in ('gcc','clang','inherited_native') and w['state']=='OBSERVED' for r in rows for w in r['comparison']['witnesses']),'recorded_rows':138 if any(r['private'] for r in rows) else 0,'subject_root':root('MCCT.T3.SUBJECT.V1',subject),'correspondence_root':root('MCCT.T3.CORRESPONDENCE.V1',rows),**BOUNDARY}
def qualify(out,supp,authorized):
    need(authorized,'EXPLICIT_SCRATCH_EXECUTION_OPT_IN_REQUIRED');need(sys.platform=='linux' and platform.machine()=='x86_64','NATIVE_HOST');need(all(shutil.which(x) for x in ('gcc','clang')),'TOOLCHAIN_UNAVAILABLE');out=Path(out);out.mkdir();(out/'images').mkdir();(out/'native').mkdir();images=make_images();executables={}
    for n,img in images.items():
        write(out/'images'/(n+'.json'),img)
        for tool in ('gcc','clang'):executables[n,tool]=build(img,out/'native'/(n+'-'+tool),tool)
    old=legacy_app(out/'legacy');from mosaic_mcct.selfhost.campaign import native_run
    oldtree=old_parse((ROOT/'fixtures/maturity2/linkage.hlir').read_bytes());rows=[]
    for c in cases(supp):
        raw=c['raw'];n=c['program'];ref=evaluate(images[n],raw);w=[observation(tool,run(executables[n,tool],raw)) for tool in ('gcc','clang')];legacy=None
        # Only compare the inherited receiver on its common defined wire domain.
        if n=='journal' and len(raw)<=131072:
            v=old_run(oldtree,raw);st,b=native_run(old,raw);legacy={'reference':{'status':v['status'],'output_hex':v['output'].hex()},'native':{'status':st,'output_hex':b.hex()}};w.append(observation('inherited_reference',legacy_outcome(v['status'],v['output'])));w.append(observation('inherited_native',legacy_outcome(st,b)))
        w.append(observation('declared_expected',c['expected']));row={'id':c['id'],'program':n,'input_sha256':digest(raw),'input_bytes':len(raw),'private':c['private'],'expected':c['expected'],'legacy_raw':legacy,'comparison':compare(ref,w)};rows.append(row)
    subject={'schema':'mcct.maturity3.subject.v1','profile':'mcct.hlir.general.region.v1','images':{n:v['image_root'] for n,v in images.items()},'legacy_source_sha256':digest((ROOT/'fixtures/maturity2/linkage.hlir').read_bytes()),'supplementary_sha256':PIN if supp else None,'source_manifest_sha256':manifest_hash(),**BOUNDARY};write(out/'subject.json',subject);write(out/'comparisons.json',rows);s=summary(subject,rows)
    occurrence={'schema':'mcct.maturity3.occurrence.v1','subject_root':s['subject_root'],'correspondence_root':s['correspondence_root'],'host':{'system':platform.system(),'arch':platform.machine(),'python':sys.version.split()[0]},'compilers':{t:{'version':subprocess.check_output([t,'--version']).decode().splitlines()[0],'sha256':digest(Path(shutil.which(t)).read_bytes())} for t in ('gcc','clang')},'artifacts':artifacts(out),**BOUNDARY};write(out/'occurrence.json',occurrence);write(out/'summary.json',{**s,'occurrence_root':root('MCCT.T3.OCCURRENCE.V1',occurrence)});return read_json(out/'summary.json')

def verify(out,supp=None):
    out=Path(out);need(not any(p.is_symlink() for p in out.rglob('*')),'SYMLINK');subject=read_json(out/'subject.json');rows=read_json(out/'comparisons.json');occ=read_json(out/'occurrence.json');s=read_json(out/'summary.json');images=make_images()
    need(subject=={'schema':'mcct.maturity3.subject.v1','profile':'mcct.hlir.general.region.v1','images':{n:v['image_root'] for n,v in images.items()},'legacy_source_sha256':digest((ROOT/'fixtures/maturity2/linkage.hlir').read_bytes()),'supplementary_sha256':PIN if subject.get('supplementary_sha256') else None,'source_manifest_sha256':manifest_hash(),**BOUNDARY},'SUBJECT')
    need(not supp or subject['supplementary_sha256']==PIN,'UNRECORDED_PRIVATE_INPUT');need(occ['artifacts']==artifacts(out) and all(occ[k]==v for k,v in BOUNDARY.items()),'ARTIFACT_INVENTORY')
    need(digest((out/'legacy/stage2.elf').read_bytes())==digest((out/'legacy/stage3.elf').read_bytes())==FIXED,'FIXED_POINT_RECORD')
    for n,img in images.items():
        need(validate_image(read_json(out/'images'/(n+'.json')))==img,'IMAGE_BINDING')
        for t in ('gcc','clang'):
            d=out/'native'/(n+'-'+t)
            for f,text in emit(img).items():need((d/f).read_bytes()==text.encode('ascii'),'LOWERING_BINDING')
    expected=cases(supp);private_count=int(subject['supplementary_sha256'] is not None);need(len(rows)==len(cases())+private_count,'DENOMINATOR');need(len({r['id'] for r in rows})==len(rows),'CASE_ID')
    oldtree=old_parse((ROOT/'fixtures/maturity2/linkage.hlir').read_bytes())
    for c,r in zip(expected,rows):
        need({k:r[k] for k in ('id','program','private','expected')}=={k:c[k] for k in ('id','program','private','expected')} and r['input_sha256']==digest(c['raw']) and r['input_bytes']==len(c['raw']),'INPUT_BINDING');need(evaluate(images[c['program']],c['raw'])==r['comparison']['reference'],'REFERENCE_REPLAY')
        if r['legacy_raw'] is not None:
            q=old_run(oldtree,c['raw']);need(r['legacy_raw']['reference']=={'status':q['status'],'output_hex':q['output'].hex()},'LEGACY_REFERENCE_REPLAY')
    if private_count and not supp:need(rows[-1]['id']=='recorded_journal' and rows[-1]['program']=='journal' and rows[-1]['private'] is True and rows[-1]['expected']==good(138) and rows[-1]['input_bytes']==14360,'PRIVATE_ROSTER')
    for r in rows:
        cmp=r['comparison'];lanes=['gcc','clang']+(['inherited_reference','inherited_native'] if r['program']=='journal' and r['input_bytes']<=131072 else [])+['declared_expected'];need([w['id'] for w in cmp['witnesses']]==lanes and cmp['witnesses'][-1]==observation('declared_expected',r['expected']),'WITNESS_ROSTER');need(compare(cmp['reference'],cmp['witnesses'])==cmp,'COMPARISON_REPLAY')
        legacy=r['legacy_raw']
        if 'inherited_native' in lanes:
            need(type(legacy) is dict and set(legacy)=={'reference','native'},'LEGACY_ROSTER')
            for k in ('reference','native'):
                z=legacy[k];need(type(z['status']) is int and observation('inherited_'+k,legacy_outcome(z['status'],bytes.fromhex(z['output_hex']))) in cmp['witnesses'],'LEGACY_NORMALIZATION')
        else:need(legacy is None,'UNDECLARED_LEGACY_LANE')
    rebuilt=summary(subject,rows);need(occ['subject_root']==rebuilt['subject_root'] and occ['correspondence_root']==rebuilt['correspondence_root'] and s=={**rebuilt,'occurrence_root':root('MCCT.T3.OCCURRENCE.V1',occ)},'SUMMARY')
    return {'status':'PASS_PASSIVE_RECORD_REPLAY','qualification_status':s['status'],'cases':len(rows),'reference_cases_recomputed':len(expected),'private_input_recomputed':bool(supp),'archived_executables_run':False,**BOUNDARY}
