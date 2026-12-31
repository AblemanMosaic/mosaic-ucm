"""Fixed, information-only integration roster. No deployment input or arbitrary effects."""
import hashlib,json
from pathlib import Path
from mcct_substrate6r2 import model as s
from mcct_substrate6r3 import model as o
ROOT=s.ROOT
BOUND={**o.BOUND,'independent_acceptance':'HELD','obligations_discharged':0,'fixture_only':True,'production_authority':'NONE'}
LANES=('source','constraint','obligation')
GRANTEE='mcct-r4-fixture-runner'; ISSUER='mcct-r4-public-fixture-authority'; JURISDICTION='mcct-r4-fixture'; OP='test_checkpoint'; EPOCH=2

def need(v,msg):
    if not v:raise ValueError(msg)
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode('utf-8')
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return {'bytes':len(b),'sha256':sha(b)}
def root(domain,x):return sha(domain.encode()+b'\0'+canonical(x))
def make(lane):return s.make() if lane=='source' else o.make(lane)
def sources(lane):return s.sources() if lane=='source' else o.sources(lane)
def config(lane):return s.CONFIG if lane=='source' else o.config(lane)
def reference(lane,raw):return s.reference(raw) if lane=='source' else o.reference(lane,raw)
def eligible(lane,out):
    if out['status']!='COMPUTED':return False
    b=bytes.fromhex(out['output_hex'])
    if lane=='source':return s.unpack_output(b)['choice']!=0
    if lane=='constraint':return o.uints(b)[4]==1
    # Only information-only publication of compiled rows, not obligation discharge.
    return isinstance(json.loads(b),list)

def roster(donor):
    ss={r['id']:r['raw'] for r in s.roster()};oo={r['id']:r for r in donor['records']['cases']}
    specs=[
      ('candidate','source','chain/add_0','allow','allow','normal','PUBLISHED'),
      ('baseline','source','chain/nonneutral_add','allow','allow','normal','PUBLISHED'),
      ('constraint','constraint','constraint/parent-0','allow','allow','normal','PUBLISHED'),
      ('obligations','obligation','obligation/parent','allow','allow','normal','PUBLISHED'),
      ('compute-missing','source','chain/add_0','missing','allow','normal','COMPUTE_REFUSED'),
      ('publish-missing','source','chain/add_1','allow','missing','normal','PUBLISH_REFUSED'),
      ('publish-expired','source','chain/add_2','allow','expired','normal','PUBLISH_REFUSED'),
      ('publish-revoked','source','chain/add_3','allow','revoked','normal','PUBLISH_REFUSED'),
      ('publish-ceiling','source','chain/add_4','allow','ceiling','normal','PUBLISH_REFUSED'),
      ('no-selection','source','chain/wrong_expectation','allow','allow','normal','PUBLISH_REFUSED'),
      ('frozen-axis','constraint','constraint/predicates-9','allow','allow','normal','PUBLISH_REFUSED'),
      ('invalid-source','source','control/root-mismatch','allow','allow','normal','PUBLISH_REFUSED'),
      ('compute-abort','source','chain/add_5','allow','allow','compute_abort','COMPUTE_ABORTED'),
      ('publish-abort','source','chain/add_6','allow','allow','before_write','PUBLISH_ABORTED'),
      ('publish-reconcile','source','chain/sub_0','allow','allow','after_write','RECONCILED_RECORDED'),
      ('publish-in-doubt','source','chain/sub_1','allow','allow','after_write_hold','IN_DOUBT_HELD'),
    ]
    out=[]
    for id,lane,case,cg,pg,mode,expect in specs:
        raw=ss[case] if lane=='source' else bytes.fromhex(oo[case]['raw_hex']);v=reference(lane,raw)
        if lane!='source':need(v==oo[case]['expected'],'DONOR_MISMATCH')
        out.append(dict(id=id,lane=lane,case=case,raw_hex=raw.hex(),expected=v,compute_grant=cg,publish_grant=pg,mode=mode,disposition=expect))
    return out

def subject(c,stage,images):
    # Exact finite fixture scope; no arbitrary op, path, executable or stage accepted.
    v=c['expected'];payload=bytes.fromhex(v['output_hex']) if v['status']=='COMPUTED' else b''
    return root('MCCT.T6R4.FIXTURE_SUBJECT.V1',dict(case=c['id'],stage=stage,lane=c['lane'],request=blob(bytes.fromhex(c['raw_hex'])),expected=v['status'],output=blob(payload),images=images,**BOUND))
def grant_spec(c,stage,images):
    policy=c['compute_grant'] if stage=='compute' else c['publish_grant'] if stage=='publish' else 'allow'
    if policy=='missing':return None
    return dict(grant_id=c['id']+':'+stage,subject_commitment=subject(c,stage,images),grantee=GRANTEE,jurisdiction=JURISDICTION,allowed_ops=(OP,),effect_ceiling='PURE' if stage!='publish' or policy=='ceiling' else 'EXTERNAL_REVERSIBLE',issued_epoch=1,expires_epoch=1 if policy=='expired' else EPOCH,revocation_predicate_commitment=root('MCCT.T6R4.FIXTURE_REVOCATION.V1',{'case':c['id'],'stage':stage}),revocation_observable=True)
def params(c,stage,images,position,computed=None,antecedent=None):
    return dict(profile='mcct.t6r4.fixture.v1',case=c['id'],stage=stage,subject_commitment=subject(c,stage,images),authority_position_root=position.root,qualifying_grant_roots=list(position.qualifying_grant_roots),request=blob(bytes.fromhex(c['raw_hex'])),images=images,computed=computed,antecedent_receipt=antecedent,**BOUND)
