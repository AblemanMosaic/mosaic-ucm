"""Native structural tape contract, independent expected tape and hosted receiver."""
import re, struct
from pathlib import Path
from mcct_general2 import frontend as f, source_oracle as oracle
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'fixtures/maturity4r1/scan.hlir'
CONFIG={'entry':['scan','main'],'limits':{'fuel':100000000,'heap_cells':262144,'allocations':4,'call_depth':16,'loop_limit':65536,'input_max':65536}}
TOKEN=struct.Struct('<IIIHBB')
CAP=16000
REFUSED={'status':'REFUSED','reason':'REQUIRE'}
LIMIT={'status':'INPUT_REFUSED','reason':'INPUT_LIMIT'}
BOUND={'standing':'INFORMATION_ONLY','authority_effect':'NONE','g0':'CLOSED'}

def source():return SOURCE.read_bytes()
def make():
    s=source();return f.link([f.compile_module(s)],CONFIG),oracle.check_sources([s],CONFIG)

def reference(raw):
    """Independent regex/span and explicit-stack construction; no MCCT parser imports used here."""
    if type(raw) is not bytes or len(raw)>65536:return LIMIT.copy()
    if not raw or re.search(rb'[^\x09\x0a\x0d\x20-\x7e]',raw):return REFUSED.copy()
    rows=[];stack=[]
    for match in re.finditer(rb';[^\n]*|[()]|[^;()\t\n\r ]+',raw):
        val=match.group();off=match.start();n=len(rows)+1
        if val.startswith(b';'):continue
        if n>CAP:return REFUSED.copy()
        if val==b'(':
            if len(stack)==48 or (not stack and rows):return REFUSED.copy()
            rows.append([off,1,stack[-1] if stack else 0,0,1,len(stack)+1]);stack.append(n)
        elif val==b')':
            if not stack:return REFUSED.copy()
            opener=stack.pop();rows[opener-1][3]=n;rows.append([off,1,opener,opener,2,len(stack)+1])
        else:
            if not stack:return REFUSED.copy()
            rows.append([off,len(val),stack[-1],0,3,len(stack)])
    if stack or not rows:return REFUSED.copy()
    return {'status':'COMPUTED','output_hex':(struct.pack('<Q',len(rows))+b''.join(TOKEN.pack(*r) for r in rows)).hex()}

def decode(raw,tape):
    """Validated receiver. Reject noncanonical tape and reconstruct source tree.
    Recomputing the independent reference is deliberate at this witness boundary;
    it is not a native-only compiler integration.
    """
    expected=reference(raw)
    if expected.get('status')!='COMPUTED' or tape.hex()!=expected['output_hex']:raise ValueError('TAPE_CORRESPONDENCE')
    stack=[];tree=None
    for off,size,parent,mate,kind,depth in TOKEN.iter_unpack(tape[8:]):
        if kind==1:
            node=[]
            if stack:stack[-1].append(node)
            else:tree=node
            stack.append(node)
        elif kind==2:stack.pop()
        else:stack[-1].append(raw[off:off+size].decode('ascii'))
    return tree

def roster():
    # Fixed ordinary source and boundary fixtures. No search or randomized inputs.
    synthetic=[('empty',b''),('empty_list',b'()'),('nested',b'(a(b) c)'),('comments_crlf',b'; prologue\r\n (module x; inline ( ignored\r\n (a b)) ;tail'),('adjacent',b'(a(b)c(d))'),('atom_span',b'(abc;ignored\n def_123 0 !? )'),('only_comment',b'; ignored ()'),('only_space',b' \t\n\r'),('top_atom',b'a'),('two_roots',b'() ()'),('trailing_atom',b'() a'),('missing_close',b'((a)'),('extra_close',b'())'),('close_first',b')'),('invalid_ascii',b'(a\x80)'),('invalid_comment_char',b'();\x00'),('depth_48',b'('*48+b')'*48),('depth_49',b'('*49+b')'*49),('tokens_16000',b'('+b'x '*15998+b')'),('tokens_16001',b'('+b'x '*15999+b')'),('source_65536',b'('+b' '*65534+b')'),('source_65537',b'('+b' '*65535+b')')]
    out=[{'id':n,'raw':r,'file':None,'semantic':True} for n,r in synthetic]
    # All shipped general-HLIR fixtures, plus the new parser itself.
    for p in sorted((ROOT/'fixtures').glob('maturity3*/*.hlir'))+sorted(SOURCE.parent.glob("*.hlir")):
        rel=p.relative_to(ROOT).as_posix();out.append({'id':rel,'raw':p.read_bytes(),'file':rel,'semantic':True})
    return out
