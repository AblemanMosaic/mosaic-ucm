"""Isolated public-fixture authority adapter. Actual UGK r178, never deployment authority."""
import json,os,sys,sqlite3
from dataclasses import asdict
from pathlib import Path
from . import model as m
from mcct_general3 import direct

def save(p,v):p.write_bytes(m.canonical(v)+b'\n')
def read(p):return json.loads(p.read_bytes())
class FixtureAbort(RuntimeError):pass

def setup(state):
    from ugk.conformance._fixture import fixture_pubkey,DEV_FIXTURE_PRIVKEY
    from ugk import DeploymentManifest,write_charter_artifacts
    state.mkdir();manifest=DeploymentManifest.create(fixture_pubkey(),'mcct-t6r4-fixture','example','trace_only');write_charter_artifacts(manifest,genesis_dir=str(state),force=False);(state/'GENESIS_PRIVKEY.hex').write_text(DEV_FIXTURE_PRIVKEY+'\n')

def run(d):
    from ugk import GovernanceKernel,UGKReceiptStore,WarrantStore
    from ugk.kernel import EffectAtomicity,GateRefusal,ExternalEffectNotPerformed
    from ugk.joint_admission.types import AuthorityGrant,AuthorityDefeater
    from ugk.joint_admission.ops import record_authority_grant,record_authority_defeater
    from ugk.joint_admission.authority import reconstruct_authority
    from ugk.integrity.external_reversible import detect_orphan_prepares
    cases=read(d/'roster.json');images=read(d/'images.json');pub=d/'published';pub.mkdir();db=d/'ugk.sqlite';store=UGKReceiptStore(str(db));k=GovernanceKernel(store=store,authority=m.ISSUER);k._ceremony();k.open_session();k.set_warrant_store(WarrantStore(':memory:'))
    rows=[];pending=[]
    def position(c,stage):
        return reconstruct_authority(store.all_receipts(),subject_commitment=m.subject(c,stage,images[c['lane']]),grantee=m.GRANTEE,jurisdiction=m.JURISDICTION,op=m.OP,current_epoch=m.EPOCH,requested_effect_class='EXTERNAL_REVERSIBLE' if stage=='publish' else 'PURE')
    def issue(c,stage):
        g=m.grant_spec(c,stage,images[c['lane']]);
        if g is None:return
        grant=AuthorityGrant(**g);record_authority_grant(k,authority=m.ISSUER,grant=grant)
        if stage=='publish' and c['publish_grant']=='revoked':record_authority_defeater(k,authority=m.ISSUER,defeater=AuthorityDefeater(grant.grant_id,grant.revocation_predicate_commitment,True,True,m.EPOCH))
    def invoke(c,stage,callback,extra_gate=True,computed=None,antecedent=None):
        p=position(c,stage);par=m.params(c,stage,images[c['lane']],p,computed,antecedent);start=store.receipt_count();calls=[];visible=[]
        def cb():
            last=store.all_receipts()[-1];m.need(last.op==(m.OP if stage=='publish' else 'gate_admit'),'RECEIPT_BEFORE_EFFECT');m.need(stage!='publish' or last.effect_phase=='prepare','PREPARE_BEFORE_EFFECT');calls.append(last.h_r)
            # A distinct read-only connection witnesses the already-committed decision.
            roots=[last.effect_gate_admit_ref,last.h_r] if stage=='publish' else [last.h_r]
            with sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True) as observer:
                for h in roots:
                    m.need(observer.execute('SELECT COUNT(*) FROM receipts WHERE h_r=?',(h,)).fetchone()[0]==1,'ADMISSION_NOT_EXTERNALLY_VISIBLE');visible.append(h)
            return callback()
        try:
            kwargs={'idempotency_key':m.subject(c,stage,images[c['lane']])} if stage=='publish' else {}
            result=k.execute(m.OP,authority=m.GRANTEE,parameters=par,gate=lambda:p.authorized and extra_gate,effect=cb,effect_atomicity=EffectAtomicity.EXTERNAL_REVERSIBLE if stage=='publish' else EffectAtomicity.PURE,jurisdiction=m.JURISDICTION,required_locality=m.JURISDICTION,**kwargs);status='COMPLETED'
        except GateRefusal:result=None;status='REFUSED'
        except ExternalEffectNotPerformed:result=None;status='ABORTED'
        except FixtureAbort:result=None;status='INTERRUPTED' if stage=='publish' else 'ABORTED'
        receipts=store.all_receipts()[start:];return result,dict(stage=stage,parameters=par,authorized=p.authorized,eligible=extra_gate,status=status,callbacks=calls,visible_before_callback=visible,receipts=[r.h_r for r in receipts])
    for c in cases:
        issue(c,'compute');actual={};out=None;stages=[];file=pub/(c['id']+'.bin');raw=bytes.fromhex(c['raw_hex'])
        def compute():
            for name,h in images[c['lane']].items():
                p=d/'build'/c['lane']/(name+'.elf');m.need(m.blob(p.read_bytes())==h,'COMPONENT_BYTES_CHANGED');v=direct.run(p,raw,'rec_ru');actual[name]=v;m.need(v==c['expected'],'NATIVE_WITNESS_DISAGREEMENT')
            if c['mode']=='compute_abort':raise FixtureAbort('controlled failure after pure computation')
            return actual['reconstructed']
        out,r=invoke(c,'compute',compute);stages.append(r)
        if r['status']!='COMPLETED':disposition='COMPUTE_REFUSED' if r['status']=='REFUSED' else 'COMPUTE_ABORTED'
        else:
            issue(c,'publish');b=bytes.fromhex(out['output_hex']) if out['status']=='COMPUTED' else b'';eligible=m.eligible(c['lane'],out)
            def publish():
                if c['mode']=='before_write':raise ExternalEffectNotPerformed('fixture confirmed no write')
                with file.open('xb') as f:f.write(b);f.flush();os.fsync(f.fileno())
                fd=os.open(pub,os.O_RDONLY|os.O_DIRECTORY)
                try:os.fsync(fd)
                finally:os.close(fd)
                m.need(file.read_bytes()==b,'FIXTURE_READBACK')
                if c['mode'] in ('after_write','after_write_hold'):raise FixtureAbort('controlled interruption after fixture write')
                return m.blob(b)
            _,r=invoke(c,'publish',publish,eligible,m.blob(b) if out['status']=='COMPUTED' else None,stages[0]['receipts'][-1]);stages.append(r)
            disposition={'COMPLETED':'PUBLISHED','REFUSED':'PUBLISH_REFUSED','ABORTED':'PUBLISH_ABORTED','INTERRUPTED':'IN_DOUBT_HELD'}[r['status']]
            if r['status']=='INTERRUPTED' and c['mode']=='after_write':pending.append((c,stages,file,b))
        rows.append(dict(id=c['id'],actual=actual,stages=stages,disposition=disposition))
        print(c['id'],disposition,flush=True)
    # Persist the original orphan observation, then reopen the actual store. No callback re-execution.
    before=detect_orphan_prepares(store.all_receipts());save(d/'orphans-before.json',before);k.close_session();store.close();store=UGKReceiptStore(str(db));k=GovernanceKernel(store=store,authority=m.ISSUER);k._ceremony();k.open_session();k.set_warrant_store(WarrantStore(':memory:'))
    for c,stages,file,b in pending:
        prep=stages[-1]['callbacks'][0];m.need(any(x['prepare_ref']==prep for x in detect_orphan_prepares(store.all_receipts())),'RECOVERY_NOT_ORPHAN');issue(c,'recovery')
        observation,rr=invoke(c,'recovery',lambda:m.blob(file.read_bytes()),file.is_file() and file.read_bytes()==b,m.blob(b),prep);m.need(rr['status']=='COMPLETED' and observation==m.blob(b),'RECOVERY_OBSERVATION');stages.append(rr)
        # Local explicit readback basis, recorded-grade donor reconciliation, not a proof of external events.
        evidence_ref=m.root('MCCT.T6R4.READBACK.V1',{'prepare':prep,'observation':observation,'receipt':rr['receipts'][-1]});m.need(position(c,'recovery').authorized,'RECOVERY_AUTHORITY');terminal=k.reconcile_external_reversible_forward(prepare_ref=prep,determination='performed',evidence_ref=evidence_ref,authority=m.GRANTEE,jurisdiction=m.JURISDICTION,verified=False)
        row=next(x for x in rows if x['id']==c['id']);row.update(disposition='RECONCILED_RECORDED',recovery={'prepare':prep,'observation':observation,'evidence_ref':evidence_ref,'terminal':terminal.h_r,'effect_reexecutions':0})
    k.close_session();m.need(store.verify_stream_hash() and store.verify_receipt_bodies(),'UGK_INTEGRITY');save(d/'receipts.json',[asdict(r) for r in store.all_receipts()]);save(d/'orphans-after.json',detect_orphan_prepares(store.all_receipts()));store.close();save(d/'cases.json',rows)
    outputs=[]
    for row in rows:
        path=pub/(row['id']+'.bin')
        if path.exists():
            disposition=row['disposition'];terminal=row['recovery']['terminal'] if 'recovery' in row else row['stages'][1]['receipts'][-1] if disposition=='PUBLISHED' else None
            outputs.append({'case':row['id'],'file':path.name,'bytes':m.blob(path.read_bytes()),'disposition':disposition,'terminal_receipt':terminal,'fixture_consumable':terminal is not None,**m.BOUND})
    save(d/'output-register.json',outputs)

if __name__=='__main__':
    op=sys.argv[1];p=Path(sys.argv[2]);setup(p) if op=='setup' else run(p)
