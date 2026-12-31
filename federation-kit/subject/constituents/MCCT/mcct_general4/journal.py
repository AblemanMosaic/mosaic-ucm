"""Whole-journal receiver. All input content stays in memory in qualification."""
import hashlib,json,zipfile
from pathlib import Path
from mcct_general2 import frontend as f,source_oracle as oracle,campaign as r2
ROOT=Path(__file__).resolve().parents[1]
PIN=r2.PIN
CONFIG={'entry':['journalapp','main'],'resource_envelope':'mcct.general.resources.journal.v1','limits':{'fuel':1000000000,'heap_cells':5000000,'allocations':131072,'call_depth':128,'loop_limit':524288,'input_max':524288}}
MAX_ROW=8192;MAX_ROWS=256

def sources():
    return [(ROOT/'fixtures/maturity3r2'/f'{n}.hlir').read_bytes() for n in ('jsonscan','jsontree','jsonemit')]+[(ROOT/'fixtures/maturity3r3/sha256.hlir').read_bytes(),(ROOT/'fixtures/maturity3r4/journalapp.hlir').read_bytes()]

def make():
    src=sources();return f.link([f.compile_module(s) for s in src],CONFIG),oracle.check_sources(src,CONFIG)

def sha(b):return hashlib.sha256(b).digest()
def good(b):return {'status':'COMPUTED','output_hex':b.hex()}
def refuse():return {'status':'REFUSED','reason':'REQUIRE'}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def pairs(items):
    d={}
    for k,v in items:
        need(k and k not in d,'KEY');d[k]=v
    return d

def integer(text):
    v=int(text);need(-(1<<63)<=v<(1<<63),'INTEGER');return v

def nofloat(s):raise ValueError('NUMERIC_DOMAIN')
def codec(value):return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode('ascii')
def parse_line(line):
    need(0<len(line)<=MAX_ROW,'ROW_LIMIT');v=json.loads(line.decode('ascii'),object_pairs_hook=pairs,parse_int=integer,parse_float=nofloat,parse_constant=nofloat)
    need(type(v) is dict and codec(v)==line,'CANONICAL_ROW');return v

def reference(raw):
    """Independent journal-level expectation, not a complete resource/refusal oracle."""
    if len(raw)>CONFIG['limits']['input_max']:return {'status':'INPUT_REFUSED','reason':'INPUT_LIMIT'}
    try:
        need(not raw or raw.endswith(b'\n'),'FINAL_LF');lines=raw[:-1].split(b'\n') if raw else [];need(len(lines)<=MAX_ROWS,'COUNT');prev=bytes(32)
        for i,line in enumerate(lines,1):
            v=parse_line(line);need(type(v.get('sequence')) is int and v['sequence']==i,'SEQUENCE');need(v.get('predecessor')==prev.hex(),'PREDECESSOR');body={k:x for k,x in v.items() if k!='event_root'};digest=sha(codec(body));need(v.get('event_root')==digest.hex(),'ROOT');prev=digest
        return good(raw+len(lines).to_bytes(8,'little')+sha(raw)+prev)
    except (ValueError,UnicodeError,RecursionError):return refuse()

def chain(payloads):
    rows=[];prev=bytes(32)
    for i,p in enumerate(payloads,1):
        body={'sequence':i,'predecessor':prev.hex(),'payload':p};prev=sha(codec(body));rows.append(codec({**body,'event_root':prev.hex()})+b'\n')
    return b''.join(rows)

def recorded(supp):
    if supp is None:return None
    p=Path(supp);need(sha(p.read_bytes()).hex()==PIN,'SUPPLEMENTARY_PIN')
    with zipfile.ZipFile(p) as z:raw=z.read('supplementary-r001/receipts/state/ucm/journal/EVENTS.jsonl')
    need(len(raw)==281270 and raw.count(b'\n')==138 and reference(raw)['status']=='COMPUTED','RECORDED_JOURNAL_BINDING');return raw

def split_image():
    """Exact R003 receipt application and original default resource envelope."""
    from mcct_general3.campaign import programs
    src,cfg=programs()['receipt'];image=f.link([f.compile_module(s) for s in src],cfg)
    pin=f.read_json(ROOT/'spec/maturity3r4-parent.json');need(image['image_root']==pin['retained_split_image_root'],'SPLIT_IMAGE_PIN');return image

def split_run(path,raw):
    """Retained per-row R003 ELF, with host framing, linkage and whole hash.
    This is a comparison realization, not the independent expected-value oracle.
    Only the same bounded canonical success domain is compared for preference.
    """
    from mcct_general3 import direct
    calls=0
    if len(raw)>CONFIG['limits']['input_max']:return {'status':'INPUT_REFUSED','reason':'INPUT_LIMIT'},calls
    try:
        need(not raw or raw.endswith(b'\n'),'FINAL_LF');lines=raw[:-1].split(b'\n') if raw else [];need(len(lines)<=MAX_ROWS,'COUNT');prev=bytes(32);out=bytearray()
        for i,line in enumerate(lines,1):
            need(0<len(line)<=MAX_ROW,'ROW_SIZE')
            wire=direct.run(path,b'\0'+line,'rec_ru');calls+=1
            if wire['status']!='COMPUTED':return wire,calls
            full=bytes.fromhex(wire['output_hex']);need(full[:-32]==line,'CANONICAL_ROW');need(sha(full[:-32])==full[-32:],'WIRE_DIGEST')
            v=json.loads(full[:-32].decode('ascii'),object_pairs_hook=pairs,parse_int=integer,parse_float=nofloat,parse_constant=nofloat)
            need(type(v) is dict and type(v.get('sequence')) is int and v['sequence']==i and v.get('predecessor')==prev.hex(),'LINKAGE')
            body=direct.run(path,b'\2'+line,'rec_ru');calls+=1
            if body['status']!='COMPUTED':return body,calls
            b=bytes.fromhex(body['output_hex']);need(b[:-32]==codec({k:x for k,x in v.items() if k!='event_root'}),'BODY_PROJECTION');need(sha(b[:-32])==b[-32:] and v.get('event_root')==b[-32:].hex(),'ROOT');prev=b[-32:];out+=full[:-32]+b'\n'
        return good(bytes(out)+len(lines).to_bytes(8,'little')+sha(out)+prev),calls
    except (ValueError,UnicodeError,RecursionError):return refuse(),calls

def roster(supp=None):
    a=chain([None]);b=chain([{'n':-9223372036854775808,'text':'quoted " \\ \n \x00','array':[True,False,None]},[1,2,3],{'n':9223372036854775807}]);two=chain([1,2]);lines=two.splitlines(keepends=True);v=json.loads(lines[1]);v['predecessor']='0'*64;wrongprev=lines[0]+codec(v)+b'\n'
    v=json.loads(a);v['sequence']=2;wrongseq=codec(v)+b'\n';v=json.loads(a);v['event_root']='0'*64;wrongroot=codec(v)+b'\n';v=json.loads(a);del v['event_root'];missing=codec(v)+b'\n'
    overhead=len(chain(['']))-1;at=chain(['a'*(MAX_ROW-overhead)]);assert len(at)==MAX_ROW+1
    big=chain(['a'*7000]*20)
    # Fixed ordinary success/refusal examples; no search, fuzzing or attack campaign.
    xs=[('empty',b'',True,True),('one',a,True,True),('structured_three',b,True,True),('chain_two',two,True,True),('at_row_bound',at,False,True),('extended_input',big,False,True),('max_rows',chain([None]*MAX_ROWS),False,True),('missing_final_lf',a[:-1],True,False),('empty_line',b'\n',True,False),('noncanonical_spacing',b' '+a,True,False),('wrong_sequence',wrongseq,True,False),('wrong_predecessor',wrongprev,True,False),('wrong_event_root',wrongroot,True,False),('missing_root',missing,True,False),('above_row_bound',chain(['a'*(MAX_ROW+1-overhead)]),False,False),('above_row_count',chain([None]*(MAX_ROWS+1)),False,False),('above_input_bound',b' '* (CONFIG['limits']['input_max']+1),True,False)]
    raw=recorded(supp)
    if raw is not None:xs.append(('recorded_s4b_journal',raw,False,True))
    return [{'id':n,'raw':r,'expected':reference(r),'semantic':s,'split':sp,'private':n=='recorded_s4b_journal'} for n,r,s,sp in xs]
