"""Disposable fixture only: exercises UGK gate/receipt ordering with a pure return value.
No production authority, external target, revision or storage commit.
"""
import hashlib,json,os,sys
from pathlib import Path
base=Path(sys.argv[1]);private=Path(sys.argv[2]);sys.path.insert(0,str(base));os.environ['UGK_GENESIS_DIR']=str(private/'genesis')
from ugk.charter import DeploymentManifest,write_charter_artifacts
from ugk.vendor.ed25519 import generate_keypair
private_key,public=generate_keypair();manifest=DeploymentManifest.create(public,phase_code='cgre-e-fixture',jurisdiction='cgre.qualify.fixture',authority_model='custom');write_charter_artifacts(manifest,str(private/'genesis'),force=False)
from ugk.kernel import GovernanceKernel,EffectAtomicity,GateRefusal,UndeclaredOp
from ugk.storage.store import UGKReceiptStore
from ugk.authority.authority_model import AuthorityModel
from ugk.schema import GOVERNANCE_OPS
p=json.load(sys.stdin);subject=p['binding_root'];op='cgre_fixture_occurrence_record';actor='cgre-fixture-local-operator';store=UGKReceiptStore(db_path=str(private/'receipts.sqlite'));k=GovernanceKernel(store=store,authority=actor)
try:
    k._ceremony();k.set_authority_model(AuthorityModel.custom(hashlib.sha256((base/'ugk/invariants.py').read_bytes()).hexdigest(),actor,require_gate=True,description='CGRE disposable fixture mandatory local gate; no warrant or intent grant.'));k.open_session()
    assert op in GOVERNANCE_OPS and 'cgre_revision_apply' not in GOVERNANCE_OPS
    rows=[];called=[]
    def effect():
        trail=store.all_receipts();last=trail[-1];assert last.op=='gate_admit';called.append(last.h_r);return subject
    # Only the selected fixture root may produce the pure response.
    for label,root in [('matching-root',subject),('different-root','0'*64)]:
        before=len(called);start=store.receipt_count()
        try:
            result=k.execute(op,authority=actor,parameters={'binding_root':root,'fixture':label},gate=lambda:root==subject,effect=effect,effect_atomicity=EffectAtomicity.PURE)
            assert label=='matching-root' and result==subject and len(called)==before+1;standing='LOCAL_FIXTURE_GATE_ADMITTED'
        except GateRefusal:
            assert label=='different-root' and len(called)==before;standing='LOCAL_FIXTURE_GATE_REFUSED'
        rs=store.all_receipts()[start:];rows.append({'case':label,'standing':standing,'effect_called':len(called)>before,'receipts':[{'op':r.op,'root':r.h_r,'parent':r.parent_h_r,'body_root':r.h_body} for r in rs]})
    k.close_session();assert store.verify_stream_hash() and store.verify_receipt_bodies()
    print(json.dumps({'schema':'mosaic.cgre.ugk-fixture.v0.1','standing':'NATIVE_DERIVED_FIXTURE_PASS','binding_root':subject,'profile':'CGRE-E-FIXTURE','authority_model':'LOCAL_GATE_ONLY_NO_WARRANT_NO_INTENT','rows':rows,'receipt_before_callback':called,'chain_integrity':True,'receipt_body_integrity':True,'authority_effect':'NONE','production_authority':'NOT_ESTABLISHED'},sort_keys=True))
finally:store.close()
