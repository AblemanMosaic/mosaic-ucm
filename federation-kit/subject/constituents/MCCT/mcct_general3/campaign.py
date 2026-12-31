"""R003 qualification: ordinary fixture execution, no private preimages retained.
Full native comparison, explicit independent semantic coverage roster.
"""
import hashlib,json,platform,shutil,subprocess,sys
from pathlib import Path
from mcct_general2 import frontend as f,source_oracle as oracle,reference as ir,native as c_native,campaign as parent
from mcct_general import campaign as v1
from mcct_semantics.evidence import compare
from . import direct
ROOT=Path(__file__).resolve().parents[1];FIX=ROOT/'fixtures/maturity3r3';PIN=parent.PIN
BOUND={**direct.BOUND,'live_effect_grants':0};TOOLS=('gcc','clang')
PARENT_PIN='321f71af43f6e789e5f5d4bbd3f04f2f15e1c272d37046f9bb12d61cc3ad783d'

def need(x,msg):direct.need(x,msg)
def save(p,x):Path(p).write_bytes(f.canonical(x)+b'\n')
def sha(b):return hashlib.sha256(b).hexdigest()
def good(b):return {'status':'COMPUTED','output_hex':b.hex()}

def programs():
    p=parent.programs();json_src,cfg=p['json'];s=(FIX/'sha256.hlir').read_bytes()
    p['receipt']=(json_src+[s,(FIX/'receiptapp.hlir').read_bytes()],{**cfg,'entry':['receiptapp','main']})
    p['hash']=([s,(FIX/'hashapp.hlir').read_bytes()],{**cfg,'entry':['hashapp','main']})
    for n,image in v1.make_images().items():p['v1_'+n]=([o['source'].encode('ascii') for o in image['objects']],image['config'])
    # Additional ordinary ABI coverage: maximum declared 16 parameters, plus
    # recursive aliasing and exact resource behavior covered by v1 fixtures.
    params=' '.join(f'(p{i} u64)' for i in range(16));args=' '.join(f'(u64 {i+1})' for i in range(16));body='p0'
    for i in range(1,16):body=f'(add {body} p{i})'
    s=f'(module abi (effects none) (imports) (exports main) (fn addall (params {params}) (returns u64) (body {body})) (fn main (params) (returns u64) (body (call abi addall {args}))))'.encode()
    p['abi']=([s],parent.programs()['control'][1]|{'entry':['abi','main']})
    return p

def make():
    p=programs();images={n:f.link([f.compile_module(x) for x in s],cfg) for n,(s,cfg) in p.items()};oracles={n:oracle.check_sources(s,cfg) for n,(s,cfg) in p.items()};return images,oracles

def roster(supp):
    private,journal=parent.private_cases(supp);rows=[]
    # All original canonical cases, including every private input. Source/IR
    # rerun for synthetic plus deterministic private sample; predecessor R002
    # full source coverage remains separately reproduced and sealed.
    sample=set()
    if private:
        largest=max(range(0,len(private),2),key=lambda i:len(private[i]['raw']))
        for i in (0,136,274,largest):sample.update((private[i]['id'],private[i+1]['id']))
    for c in parent.cases()+private:
        q={k:c[k] for k in ('id','program','raw','expected','private')};q.update({'semantics':not c['private'] or c['id'] in sample,'legacy_sha':False,'legacy_receipt':None,'recorded_root':c['recorded_root']});rows.append(q)
        if c['program']=='json':
            expected=c['expected']
            if expected['status']=='COMPUTED':
                b=bytes.fromhex(expected['output_hex']);expected=good(b+hashlib.sha256(b).digest())
            rows.append({**q,'id':'fused-'+q['id'],'program':'receipt','expected':expected,'legacy_sha':expected['status']=='COMPUTED','legacy_receipt':c.get('legacy_projection')})
    for c in v1.cases(supp):rows.append({**c,'id':'v1-'+c['id'],'program':'v1_'+c['program'],'semantics':True,'legacy_sha':False,'legacy_receipt':None,'recorded_root':None})
    for name,raw in [('empty',b''),('abc',b'abc'),('binary',bytes(range(256))),*[(f'len-{n}',b'a'*n) for n in (55,56,63,64,65,127,128,1024,8193)]]:
        rows.append({'id':'sha-'+name,'program':'hash','raw':raw,'expected':good(hashlib.sha256(raw).digest()),'private':False,'semantics':True,'legacy_sha':True,'legacy_receipt':None,'recorded_root':None})
    rows.append({'id':'abi-16','program':'abi','raw':b'','expected':{'status':'COMPUTED','value':136},'private':False,'semantics':True,'legacy_sha':False,'legacy_receipt':None,'recorded_root':None})
    return rows,journal

def obs(name,o):return parent.obs(name,o)

def inventory(d):return {p.relative_to(d).as_posix():sha(p.read_bytes()) for p in sorted(d.rglob('*')) if p.is_file() and p.relative_to(d).as_posix() not in ('occurrence.json','summary.json')}
def subject(images,supp):return {'schema':'mcct.t3r3.subject.v1','source_manifest_sha256':sha((ROOT/'SHA256SUMS').read_bytes()),'parent_archive_sha256':PARENT_PIN,'images':{n:v['image_root'] for n,v in images.items()},'supplementary_sha256':PIN if supp else None,**BOUND}

def descriptor(c):return {'id':c['id'],'program':c['program'],'private':c['private'],'input_sha256':sha(c['raw']),'input_bytes':len(c['raw']),'expected':parent.normalize(c['expected']),'source_and_ir_required':c['semantics'],'legacy_sha_required':c['legacy_sha'],'legacy_receipt_required':c['legacy_receipt'] is not None,'recorded_root':c['recorded_root']}

def reference_lanes(c,im,ors):
    w=[]
    if c['semantics']:
        w=[('source_oracle',oracle.execute(ors[c['program']],c['raw'])),('checked_ir',ir.evaluate(im[c['program']],c['raw']))]
    return w

def calculate(out,supp,authorized):
    need(authorized,'EXPLICIT_SCRATCH_EXECUTION_OPT_IN_REQUIRED');need(sys.platform=='linux' and platform.machine()=='x86_64','NATIVE_HOST');need(all(shutil.which(t) for t in TOOLS),'TOOLCHAIN')
    d=Path(out);d.mkdir();(d/'images').mkdir();(d/'direct').mkdir();(d/'conventional').mkdir();im,ors=make();directs={};convs={}
    for n,image in im.items():
        save(d/'images'/(n+'.json'),image);directs[n]=direct.write(image,d/'direct'/n)
        for t in TOOLS:convs[n,t]=c_native.build(image,d/'conventional'/(n+'-'+t),t)
    legacy=parent.legacy_build(d/'legacy');from mosaic_mcct.selfhost.campaign import native_run
    cases,journal=roster(supp);rows=[];wire=[];fused_wire=[];root_matches=0
    for i,c in enumerate(cases):
        n=c['program'];raw=c['raw'];expected=c['expected'];o=direct.run(directs[n],raw,direct.returns(im[n]));lanes=[('direct',o),*((t,c_native.run(convs[n,t],raw)) for t in TOOLS),*reference_lanes(c,im,ors)]
        if c['legacy_sha']:
            # Independent old native hash of the new output's canonical bytes.
            if o['status']=='COMPUTED':
                b=bytes.fromhex(o['output_hex']);pre=raw if n=='hash' else b[:-32];st,h=native_run(legacy['sha256'],pre)
                z=good(h if n=='hash' else pre+h) if st==0 and len(h)==32 else {'status':'ENVIRONMENT_FAILURE','reason':'LEGACY_SHA'}
            else:z={'status':'ENVIRONMENT_FAILURE','reason':'MISSING_DIRECT_OUTPUT'}
            lanes.append(('legacy_sha',z))
        if c['legacy_receipt'] is not None:
            st,b=native_run(legacy['receipt_commit'],c['legacy_receipt']);z=good(b) if st==0 else {'status':'ENVIRONMENT_FAILURE','reason':'LEGACY_RECEIPT'};lanes.append(('legacy_receipt',z))
        exact=all(x==expected for _,x in lanes) and expected['status']!='ENVIRONMENT_FAILURE'
        if c['recorded_root'] and n=='receipt' and o['status']=='COMPUTED':
            match=bytes.fromhex(o['output_hex'])[-32:].hex()==c['recorded_root'];exact=exact and match;root_matches+=match
        if c['private'] and c['id'].endswith('-wire') and o['status']=='COMPUTED':
            b=bytes.fromhex(o['output_hex']);(fused_wire if n=='receipt' else wire).append((b[:-32] if n=='receipt' else b)+b'\n')
        w=[obs(k,x) for k,x in lanes];r={**descriptor(c),'witnesses':w,'exact_bytes_and_outcomes_agree':exact,'comparison':compare(parent.normalize(expected),w)};rows.append(r)
        if (i+1)%50==0:print(f'{i+1}/{len(cases)} observations complete',file=sys.stderr,flush=True)
    j=None if journal is None else {'rows':len(wire),'fused_rows':len(fused_wire),'bytes':len(journal),'expected_sha256':sha(journal),'direct_sha256':sha(b''.join(wire)),'fused_sha256':sha(b''.join(fused_wire)),'exact_match':b''.join(wire)==b''.join(fused_wire)==journal,'event_roots_matched':root_matches}
    s=subject(im,supp);save(d/'subject.json',s);save(d/'rows.json',rows);save(d/'journal.json',j);su=summary(s,rows,j);occ={'schema':'mcct.t3r3.occurrence.v1','subject_root':su['subject_root'],'correspondence_root':su['correspondence_root'],'host':{'system':platform.system(),'machine':platform.machine(),'python':sys.version.split()[0]},'tools':{t:{'version':subprocess.check_output([t,'--version']).decode().splitlines()[0],'sha256':sha(Path(shutil.which(t)).read_bytes())} for t in TOOLS},'artifacts':inventory(d),**BOUND};save(d/'occurrence.json',occ);save(d/'summary.json',{**su,'occurrence_root':f.root('MCCT.T3R3.OCCURRENCE.V1',occ)});return f.read_json(d/'summary.json')

def summary(s,rows,j):
    matches=sum(r['exact_bytes_and_outcomes_agree'] and r['comparison']['disposition']=='MATCH_BOUNDED' for r in rows);counts={}
    for r in rows:
        n=r['program'];counts[n]=counts.get(n,0)+1
    return {'schema':'mcct.t3r3.summary.v1','status':'PASS_BOUNDED' if matches==len(rows) and (j is None or j['exact_match'] and j['event_roots_matched']==138) else 'HELD_OR_DISAGREEMENT','cases':len(rows),'matching_cases':matches,'private_cases':sum(r['private'] for r in rows),'source_ir_cases':sum(r['source_and_ir_required'] for r in rows),'by_program':counts,'native_observations':sum(w['state']=='OBSERVED' and w['id'] in ('direct','gcc','clang','legacy_sha','legacy_receipt') for r in rows for w in r['witnesses']),'journal':j,'subject_root':f.root('MCCT.T3R3.SUBJECT.V1',s),'correspondence_root':f.root('MCCT.T3R3.CORRESPONDENCE.V1',{'rows':rows,'journal':j}),**BOUND}

def verify(out,supp):
    d=Path(out);need(not any(p.is_symlink() for p in d.rglob('*')),'SYMLINK');read=lambda n:f.read_json(d/(n+'.json'));s,rows,j,occ,su=map(read,('subject','rows','journal','occurrence','summary'));im,ors=make();private=s['supplementary_sha256'] is not None
    need(private==bool(supp),'EXACT_PRIVATE_INPUT_REQUIRED_FOR_REPLAY' if private else 'UNDECLARED_PRIVATE_INPUT');need(s==subject(im,supp),'SUBJECT');need(occ['artifacts']==inventory(d) and all(occ[k]==v for k,v in BOUND.items()),'INVENTORY');need(all(sha((d/'legacy'/n).read_bytes())==parent.FIXED for n in ('stage2.elf','stage3.elf')),'FIXED_POINT')
    for n,image in im.items():
        need(f.read_json(d/'images'/(n+'.json'))==image,'IMAGE');b,frags,receipt=direct.build(image);p=d/'direct'/n;need((p/'entry.elf').read_bytes()==b and f.read_json(p/'build.json')==receipt,'DIRECT_REBUILD')
        for frag in frags:need(f.read_json(p/(frag['name']+'.fragment.json'))==frag,'FRAGMENT_REBUILD')
        for t in TOOLS:
            for name,text in c_native.emit(image).items():need((d/'conventional'/(n+'-'+t)/name).read_bytes()==text.encode('ascii'),'CONVENTIONAL_LOWERING')
    cases,journal=roster(supp);need(len(rows)==len(cases),'ROSTER')
    for c,r in zip(cases,rows):
        need(all(r[k]==v for k,v in descriptor(c).items()),'INPUT_BINDING');ids=['direct','gcc','clang']+(['source_oracle','checked_ir'] if c['semantics'] else [])+(['legacy_sha'] if c['legacy_sha'] else [])+(['legacy_receipt'] if c['legacy_receipt'] is not None else []);need([w['id'] for w in r['witnesses']]==ids,'WITNESS_ROSTER');need(compare(r['expected'],r['witnesses'])==r['comparison'],'COMPARISON')
        if c['semantics']:need([obs(k,v) for k,v in reference_lanes(c,im,ors)]==r['witnesses'][3:5],'SEMANTIC_REPLAY')
        need(r['exact_bytes_and_outcomes_agree']==all(w['state']=='OBSERVED' and w['outcome']==r['expected'] for w in r['witnesses']),'DISPOSITION')
    if supp:need(j=={'rows':138,'fused_rows':138,'bytes':len(journal),'expected_sha256':sha(journal),'direct_sha256':sha(journal),'fused_sha256':sha(journal),'exact_match':True,'event_roots_matched':138},'JOURNAL')
    else:need(j is None,'JOURNAL_UNDECLARED')
    result=summary(s,rows,j);need(occ['subject_root']==result['subject_root'] and occ['correspondence_root']==result['correspondence_root'] and su=={**result,'occurrence_root':f.root('MCCT.T3R3.OCCURRENCE.V1',occ)},'SUMMARY')
    return {'status':'PASS_PASSIVE_RECORD_REPLAY','qualification_status':result['status'],'cases':len(rows),'source_ir_recomputed':result['source_ir_cases'],'direct_builds_regenerated':len(im),'archived_executables_run':False,**BOUND}
