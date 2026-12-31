"""R002 ordinary qualification. Only fresh scratch execution, private input in memory.
The portable result stores commitments rather than raw private JSON or output bytes.
"""
import hashlib,json,platform,shutil,subprocess,sys,zipfile
from pathlib import Path
from . import frontend as f,reference as ir,native,source_oracle as oracle
from mcct_semantics.evidence import compare,digest,commitment
from mcct_semantics.receipt_shadow import PROFILES,reference_bytes,project
from mcct_general import campaign as v1
ROOT=Path(__file__).resolve().parents[1];FIX=ROOT/'fixtures/maturity3r2'
PIN=v1.PIN;FIXED=v1.FIXED
BOUND={'standing':'INFORMATION_ONLY','authority_effect':'NONE','g0':'CLOSED','live_effect_grants':0}
TOOLS=('gcc','clang')
NAMES=('jsonscan','jsontree','jsonemit','jsonapp')

def need(ok,reason):
    if not ok:raise ValueError(reason)
def save(p,o):Path(p).write_bytes(f.canonical(o)+b'\n')
def good(b):return {'status':'COMPUTED','output_hex':b.hex()}
def refusal():return {'status':'REFUSED','reason':'REQUIRE'}
def held(reason):return {'status':'RESOURCE_HELD','reason':reason}
def plain(v):return {'status':'COMPUTED','value':v}

def independent_json(raw):
    """Separate codec witness. Does not predict language fuel/call-depth holds."""
    if len(raw)>8193:return {'status':'INPUT_REFUSED','reason':'INPUT_LIMIT'}
    try:
        if not raw or raw[0] not in (0,1,2):raise ValueError('mode')
        mode=raw[0]
        def bad(s):raise ValueError('unsupported numeric/constant')
        def pairs(rows):
            d={}
            for k,v in rows:
                if not k or k in d:raise ValueError('key')
                d[k]=v
            return d
        def number(s):
            v=int(s)
            if not -(1<<63)<=v<(1<<63):raise ValueError('i64')
            return v
        value=json.loads(raw[1:].decode('ascii'),object_pairs_hook=pairs,parse_int=number,parse_float=bad,parse_constant=bad)
        def ascii_only(v):
            if isinstance(v,str):
                if any(ord(c)>127 for c in v):raise ValueError('ascii scope')
            elif isinstance(v,list):
                for x in v:ascii_only(x)
            elif isinstance(v,dict):
                for k,x in v.items():ascii_only(k);ascii_only(x)
        ascii_only(value)
        if mode==2:
            if not isinstance(value,dict) or type(value.get('event_root')) is not str or len(value['event_root'])!=64:raise ValueError('event root shape')
            value={k:v for k,v in value.items() if k!='event_root'}
        b=json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode('ascii')+(b'\n' if mode==1 else b'')
        return good(b)
    except (ValueError,UnicodeError,RecursionError):return refusal()

def source_program(body,returns='u64',effect='none'):
    return f'(module control (effects {effect}) (imports) (exports main) (fn main (params) (returns {returns}) (body {body})))\n'.encode('ascii')

def programs():
    cfg=f.read_json(FIX/'json-config.json');sources=[(FIX/(n+'.hlir')).read_bytes() for n in NAMES]
    p={'json':(sources,cfg)}
    control_cfg={'entry':['control','main'],'limits':{'fuel':1000,'heap_cells':16,'allocations':8,'call_depth':8,'loop_limit':4,'input_max':16}}
    p['control']=([source_program('(let r (alloc (u64 1)) (let s (record rec_rub r (u64 7) true) (let q (store (field 0 s) (u64 0) (field 1 s)) (if (field 2 s) (load r (u64 0)) (u64 0)))))')],control_cfg)
    p['while']=([source_program('(while n (u64 0) (lt n (u64 4)) (add n (u64 1)))')],control_cfg)
    p['while_hold']=([source_program('(while n (u64 0) true (add n (u64 1)))')],control_cfg)
    p['record_heap']=([source_program('(field 0 (record rec_uu (u64 1) (u64 2)))')],{'entry':control_cfg['entry'],'limits':{**control_cfg['limits'],'heap_cells':1}})
    p['record_alloc']=([source_program('(field 0 (record rec_uu (u64 1) (u64 2)))')],{'entry':control_cfg['entry'],'limits':{**control_cfg['limits'],'allocations':0}})
    p['record_order']=([source_program('(field 0 (record rec_uu (u64 1) (shl (u64 1) (u64 64))))')],{'entry':control_cfg['entry'],'limits':{**control_cfg['limits'],'heap_cells':0}})
    p['output_bounds']=([source_program('(record rec_ru (alloc (u64 0)) (u64 1))','rec_ru','input_output')],control_cfg)
    p['output_byte']=([source_program('(let r (alloc (u64 1)) (let s (store r (u64 0) (u64 256)) (record rec_ru r (u64 1))))','rec_ru','input_output')],control_cfg)
    p['output_empty']=([source_program('(record rec_ru (alloc (u64 0)) (u64 0))','rec_ru','input_output')],control_cfg)
    return p

def make_programs():
    src=programs();images={k:f.link([f.compile_module(x) for x in v[0]],v[1]) for k,v in src.items()};sources={k:oracle.check_sources(*v) for k,v in src.items()};return src,images,sources

def cases():
    # Fixed ordinary domain/contract fixtures, no generated adversarial campaign.
    rows=[]
    def add(id,raw,expected,program='json',codec=True):rows.append({'id':id,'program':program,'raw':raw,'expected':expected,'codec':codec,'private':False,'legacy':False,'recorded_root':None})
    for name,raw,expected in [
      ('null',b'null',b'null'),('true',b'true',b'true'),('false',b'false',b'false'),('zero',b'-0',b'0'),('max',b'9223372036854775807',b'9223372036854775807'),('min',b'-9223372036854775808',b'-9223372036854775808'),
      ('array',b' [ 1 , false , null , [] , {} ] ',b'[1,false,null,[],{}]'),('object',b'{"z":2,"a":{"y":3,"x":4},"ab":0}',b'{"a":{"x":4,"y":3},"ab":0,"z":2}'),
      ('escapes',b'"\\u0041\\/\\\\\\\"\\b\\f\\n\\r\\t\\u0001\\u007f"',b'"A/\\\\\\\"\\b\\f\\n\\r\\t\\u0001\x7f"'),('escaped_key',b'{"\\u007a":1,"a":2}',b'{"a":2,"z":1}'),
      ('prefix_order',b'{"ab":2,"a":1,"aa":3}',b'{"a":1,"aa":3,"ab":2}'),('decoded_control_key',b'{"z":1,"\\u0001":2}',b'{"\\u0001":2,"z":1}'),('empty_string',b'""',b'""')]:add(name,b'\0'+raw,good(expected))
    add('lf',b'\1 {"z": 2, "a": 1} ',good(b'{"a":1,"z":2}\n'))
    add('event_body',b'\2{"event_root":"'+b'0'*64+b'","payload":{"event_root":"retained"}}',good(b'{"payload":{"event_root":"retained"}}'))
    for name,raw in [('duplicate',b'{"a":1,"\\u0061":2}'),('empty_key',b'{"":1}'),('float',b'1.2'),('exponent',b'1e3'),('leading_zero',b'01'),('too_large',b'9223372036854775808'),('too_small',b'-9223372036854775809'),('unicode',b'"\\u00e9"'),('utf8',b'"\xc3\xa9"'),('invalid_escape',b'"\\x"'),('unclosed_string',b'"a'),('trailing_comma',b'[1,]'),('extra_value',b'true false'),('missing_colon',b'{"a" 1}'),('raw_control',b'"\x01"'),('empty',b'')]:add(name,b'\0'+raw,refusal())
    add('mode',b'\3null',refusal());add('projection_missing',b'\2{}',refusal());add('projection_shape',b'\2{"event_root":1}',refusal());add('input_limit',b'\0'+b' '*8193,{'status':'INPUT_REFUSED','reason':'INPUT_LIMIT'})
    for name,expected in [('control',plain(7)),('while',plain(4)),('while_hold',held('LOOP_LIMIT')),('record_heap',held('HEAP_CELLS')),('record_alloc',held('ALLOCATIONS')),('record_order',{'status':'REFUSED','reason':'SHIFT_RANGE'}),('output_bounds',{'status':'REFUSED','reason':'OUTPUT_BOUNDS'}),('output_byte',{'status':'REFUSED','reason':'OUTPUT_BYTE'}),('output_empty',good(b''))]:add(name,b'',expected,name,False)
    return rows

def private_cases(supp):
    if not supp:return [],None
    need(digest(Path(supp).read_bytes())==PIN,'SUPPLEMENTARY_PIN')
    with zipfile.ZipFile(supp) as z:raw=z.read('supplementary-r001/receipts/state/ucm/journal/EVENTS.jsonl')
    lines=raw.splitlines(keepends=True);need(len(lines)==138 and all(x.endswith(b'\n') for x in lines),'JOURNAL_ROSTER');out=[]
    for i,line in enumerate(lines,1):
        # The JSON parser is used only for independently expected results and the old witness projection.
        value=json.loads(line);event_root=value['event_root'];body={k:v for k,v in value.items() if k!='event_root'}
        full=reference_bytes(value,PROFILES[0]);pre=reference_bytes(body,PROFILES[0]);need(full+b'\n'==line and digest(pre)==event_root,'RECORDED_BINDING')
        for mode,expect,v,r in ((0,full,value,None),(2,pre,body,event_root)):
            out.append({'id':f'event-{i:03d}-'+('wire' if mode==0 else 'body'),'program':'json','raw':bytes([mode])+line,'expected':good(expect),'codec':True,'private':True,'legacy':True,'recorded_root':r,'legacy_projection':project(v,PROFILES[0])})
    return out,raw

def normalize(o):
    if o.get('status')=='COMPUTED' and 'output_hex' in o:
        b=bytes.fromhex(o['output_hex']);return {'status':'COMPUTED','output_sha256':digest(b),'output_bytes':len(b)}
    return o

def obs(name,o):
    return {'id':name,'state':'ENVIRONMENT_FAILURE' if o['status']=='ENVIRONMENT_FAILURE' else 'OBSERVED','outcome':None if o['status']=='ENVIRONMENT_FAILURE' else normalize(o)}

def legacy_build(d):
    from mosaic_mcct.selfhost.campaign import native_run
    from mosaic_mcct.selfhost2.campaign import putexe
    v1.legacy_app(d);paths={}
    for name,rel in [('receipt_commit','fixtures/maturity2/receipt_commit.hlir'),('sha256','fixtures/substrate1/sha256.hlir')]:
        source=(ROOT/rel).read_bytes();st,b=native_run(d/'stage2.elf',source);need(st==0 and (st,b)==native_run(d/'stage3.elf',source),'LEGACY_BUILD_'+name);paths[name]=putexe(d/(name+'.elf'),b)
    return paths

def current_rows(supp,images,source_programs,executables=None,legacy=None):
    private,journal=private_cases(supp);roster=cases()+private;rows=[];reconstructed=[]
    if executables:
        from mosaic_mcct.selfhost.campaign import native_run
    for c in roster:
        n=c['program'];raw=c['raw'];ref=oracle.execute(source_programs[n],raw);checked=ir.evaluate(images[n],raw);expected=c['expected'];w=[obs('checked_ir',checked),obs('declared_expected',expected)]
        # Compare exact bytes in memory before reducing to commitments.
        exact=ref==checked==expected and ref['status']!='ENVIRONMENT_FAILURE'
        if c['codec']:
            codec=independent_json(raw);w.append(obs('independent_json',codec));exact=exact and codec==ref
        if executables:
            native_out={t:native.run(executables[n,t],raw) for t in TOOLS}
            for t,o in native_out.items():w.append(obs(t,o));exact=exact and o==ref
            if c['legacy']:
                st,b=native_run(legacy['receipt_commit'],c['legacy_projection']);old=good(b[:-32]) if st==0 and len(b)>=32 and digest(b[:-32])==b[-32:].hex() else {'status':'ENVIRONMENT_FAILURE','reason':'LEGACY_RECEIPT'}
                w.append(obs('inherited_receipt',old));exact=exact and old==ref
                # Feed the newly realized bytes (not the hosted projection) to the original direct-native SHA tool.
                for t,o in native_out.items():
                    if o['status']=='COMPUTED' and 'output_hex' in o:
                        b_new=bytes.fromhex(o['output_hex']);st,h=native_run(legacy['sha256'],b_new);hresult={'status':'COMPUTED','output_sha256':h.hex(),'output_bytes':len(b_new)} if st==0 and len(h)==32 else {'status':'ENVIRONMENT_FAILURE','reason':'LEGACY_SHA'}
                    else:hresult={'status':'ENVIRONMENT_FAILURE','reason':'MISSING_NEW_OUTPUT'}
                    w.append(obs(t+'_inherited_sha',hresult));exact=exact and hresult==normalize(ref)
                    if c['recorded_root']:exact=exact and hresult.get('output_sha256')==c['recorded_root']
                if c['id'].endswith('-wire') and native_out['gcc']['status']=='COMPUTED':reconstructed.append(bytes.fromhex(native_out['gcc']['output_hex'])+b'\n')
        row={'id':c['id'],'program':n,'private':c['private'],'input_sha256':digest(raw),'input_bytes':len(raw),'recorded_root':c['recorded_root'],'expected':normalize(expected),'reference':normalize(ref),'witnesses':w,'exact_bytes_and_outcomes_agree':exact}
        if executables:row['comparison']=compare(row['reference'],w)
        rows.append(row)
    journal_result=None
    if journal is not None and executables:
        b=b''.join(reconstructed);journal_result={'rows':len(reconstructed),'bytes':len(b),'sha256':digest(b),'expected_sha256':digest(journal),'exact_match':b==journal}
    return rows,journal_result

def v1_source_rows(supp):
    imgs=v1.make_images();programs={n:oracle.check_sources([o['source'].encode('ascii') for o in x['objects']],x['config'],1) for n,x in imgs.items()};out=[]
    for c in v1.cases(supp):
        res=oracle.execute(programs[c['program']],c['raw']);out.append({'id':c['id'],'input_sha256':digest(c['raw']),'expected':c['expected'],'source':res,'pass':res==c['expected']})
    return out

def source_refusals():
    config=programs()['control'][1];rows=[]
    for body in ['(field 1 (record rec_u (u64 0)))','(field 0 (u64 0))','(record rec_u true)','(record rec_u (u64 0) (u64 1))','(if (eq (record rec_u (u64 1)) (record rec_u (u64 1))) (u64 1) (u64 0))','(while i (u64 0) (u64 1) i)','(while i (u64 0) true false)','(let x (u64 1) (while x (u64 0) true x))','(load (record rec_u (u64 1)) (u64 0))','(input_len)']:
        raw=source_program(body);ds={}
        for n,func in [('compiler',lambda:f.link([f.compile_module(raw)],config)),('source',lambda:oracle.check_sources([raw],config))]:
            try:func();ds[n]='ACCEPTED'
            except (f.SourceError,oracle.Rejected) as e:ds[n]='REFUSED'
        rows.append({'source_sha256':digest(raw),'source':raw.decode('ascii'),'outcomes':ds,'pass':all(x=='REFUSED' for x in ds.values())})
    raw=source_program('(record rec_ru (alloc (u64 0)) (u64 0))','rec_ru','none');ds={}
    for n,func in [('compiler',lambda:f.link([f.compile_module(raw)],config)),('source',lambda:oracle.check_sources([raw],config))]:
        try:func();ds[n]='ACCEPTED'
        except (f.SourceError,oracle.Rejected):ds[n]='REFUSED'
    rows.append({'source_sha256':digest(raw),'source':raw.decode(),'outcomes':ds,'pass':all(x=='REFUSED' for x in ds.values())})
    return rows

def inventory(d):return {p.relative_to(d).as_posix():digest(p.read_bytes()) for p in sorted(d.rglob('*')) if p.is_file() and p.name not in ('occurrence.json','summary.json')}
def subject(images,supp):
    return {'schema':'mcct.t3r2.subject.v1','profile':f.PROFILE,'source_manifest_sha256':digest((ROOT/'SHA256SUMS').read_bytes()),'images':{k:v['image_root'] for k,v in images.items()},'supplementary_sha256':PIN if supp else None,'legacy_fixed_point_sha256':FIXED,'legacy_sources':{k:digest((ROOT/k).read_bytes()) for k in ('fixtures/maturity2/receipt_commit.hlir','fixtures/substrate1/sha256.hlir')},**BOUND}
def summary(s,rows,old,refusals,journal):
    ok=all(r['exact_bytes_and_outcomes_agree'] and r['comparison']['disposition']=='MATCH_BOUNDED' for r in rows) and all(r['pass'] for r in old+refusals) and (journal is None or journal['exact_match'])
    return {'schema':'mcct.t3r2.summary.v1','status':'PASS_BOUNDED' if ok else 'HELD_OR_DISAGREEMENT','cases':len(rows),'matching_cases':sum(r['exact_bytes_and_outcomes_agree'] and r['comparison']['disposition']=='MATCH_BOUNDED' for r in rows),'private_cases':sum(r['private'] for r in rows),'v1_source_cases':len(old),'v1_matches':sum(r['pass'] for r in old),'source_refusals':len(refusals),'source_refusal_matches':sum(r['pass'] for r in refusals),'new_native_observations':sum(w['id'] in TOOLS and w['state']=='OBSERVED' for r in rows for w in r['witnesses']),'legacy_native_observations':sum(w['id'] in ('inherited_receipt','gcc_inherited_sha','clang_inherited_sha') and w['state']=='OBSERVED' for r in rows for w in r['witnesses']),'journal':journal,'subject_root':commitment('MCCT.T3R2.SUBJECT.V1',s),'correspondence_root':commitment('MCCT.T3R2.CORRESPONDENCE.V1',{'rows':rows,'v1':old,'refusals':refusals,'journal':journal}),**BOUND}

def qualify(out,supp,authorized):
    need(authorized,'EXPLICIT_SCRATCH_EXECUTION_OPT_IN_REQUIRED');need(sys.platform=='linux' and platform.machine()=='x86_64','NATIVE_HOST');need(all(shutil.which(t) for t in TOOLS),'TOOLCHAIN');out=Path(out);out.mkdir();(out/'images').mkdir();(out/'native').mkdir()
    src,images,source_programs=make_programs();executables={}
    for n,image in images.items():
        save(out/'images'/(n+'.json'),image)
        for t in TOOLS:executables[n,t]=native.build(image,out/'native'/(n+'-'+t),t)
    legacy=legacy_build(out/'legacy');rows,journal=current_rows(supp,images,source_programs,executables,legacy);old=v1_source_rows(supp);refusals=source_refusals();s=subject(images,supp)
    for name,data in [('subject',s),('rows',rows),('v1-source',old),('source-refusals',refusals),('journal',journal)]:save(out/(name+'.json'),data)
    su=summary(s,rows,old,refusals,journal);occ={'schema':'mcct.t3r2.occurrence.v1','subject_root':su['subject_root'],'correspondence_root':su['correspondence_root'],'host':{'platform':platform.system(),'arch':platform.machine(),'python':sys.version.split()[0]},'tools':{t:{'version':subprocess.check_output([t,'--version']).decode().splitlines()[0],'sha256':digest(Path(shutil.which(t)).read_bytes())} for t in TOOLS},'artifacts':inventory(out),**BOUND};save(out/'occurrence.json',occ);save(out/'summary.json',{**su,'occurrence_root':commitment('MCCT.T3R2.OCCURRENCE.V1',occ)});return f.read_json(out/'summary.json')

def verify(out,supp=None):
    out=Path(out);need(not any(p.is_symlink() for p in out.rglob('*')),'SYMLINK');read=lambda n:f.read_json(out/(n+'.json'));s,rows,old,refusals,journal,occ,su=map(read,('subject','rows','v1-source','source-refusals','journal','occurrence','summary'))
    src,images,source_programs=make_programs();private=s['supplementary_sha256'] is not None
    need(s==subject(images,private) and (not supp or private),'SUBJECT');need(occ['artifacts']==inventory(out) and all(occ[k]==v for k,v in BOUND.items()),'INVENTORY');need(all(digest((out/'legacy'/n).read_bytes())==FIXED for n in ('stage2.elf','stage3.elf')),'FIXED_POINT')
    for n,image in images.items():
        need(f.validate_image(f.read_json(out/'images'/(n+'.json')))==image,'IMAGE')
        for t in TOOLS:
            for name,text in native.emit(image).items():need((out/'native'/(n+'-'+t)/name).read_bytes()==text.encode('ascii'),'LOWERING')
    rebuilt,_=current_rows(supp,images,source_programs);need(len(rows)==len(cases())+(276 if private else 0),'CASE_ROSTER');need(len({r['id'] for r in rows})==len(rows),'CASE_ID')
    for a,b in zip(rebuilt,rows):
        need(all(a[k]==b[k] for k in a if k not in ('witnesses','exact_bytes_and_outcomes_agree')) and a['witnesses']==b['witnesses'][:len(a['witnesses'])],'REFERENCE_REPLAY')
    for i,r in enumerate(rows):
        ids=['checked_ir','declared_expected']+(['independent_json'] if r['program']=='json' else [])+list(TOOLS)+(['inherited_receipt','gcc_inherited_sha','clang_inherited_sha'] if r['private'] else [])
        need([w['id'] for w in r['witnesses']]==ids and compare(r['reference'],r['witnesses'])==r['comparison'],'WITNESS_REPLAY')
        if i>=len(cases()):
            j=i-len(cases());need(r['private'] and r['program']=='json' and r['id']==f'event-{j//2+1:03d}-'+('wire' if j%2==0 else 'body'),'PRIVATE_ROSTER')
            if j%2:need(r['recorded_root']==r['expected'].get('output_sha256'),'RECORDED_ROOT')
            else:need(r['recorded_root'] is None,'UNEXPECTED_ROOT')
        else:need(not r['private'],'PRIVATE_ROSTER')
    need(source_refusals()==refusals,'SOURCE_REFUSAL_REPLAY');ro=v1_source_rows(supp);need(old[:len(ro)]==ro and len(old)==24+int(private),'V1_REPLAY')
    if private:
        need(journal is not None and journal['rows']==138 and journal['bytes']==281270 and journal['sha256']==journal['expected_sha256'] and journal['exact_match'],'JOURNAL_RECORD')
        if supp:
            _,raw=private_cases(supp);need(journal['sha256']==digest(raw),'JOURNAL_BINDING')
    else:need(journal is None,'JOURNAL_UNDECLARED')
    result=summary(s,rows,old,refusals,journal);need(occ['subject_root']==result['subject_root'] and occ['correspondence_root']==result['correspondence_root'] and su=={**result,'occurrence_root':commitment('MCCT.T3R2.OCCURRENCE.V1',occ)},'SUMMARY')
    return {'status':'PASS_PASSIVE_RECORD_REPLAY','qualification_status':result['status'],'cases':len(rows),'source_and_ir_recomputed':len(rebuilt),'private_input_recomputed':bool(supp),'archived_executables_run':False,**BOUND}
