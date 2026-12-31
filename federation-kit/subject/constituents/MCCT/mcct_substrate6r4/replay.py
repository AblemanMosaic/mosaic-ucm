"""Read-only donor receipt replay and independent fixture outcome checks."""
import json,sys
from dataclasses import asdict
from pathlib import Path
from . import model as m
from .fixture import read

def verify(d):
    from ugk import UGKReceiptStore
    from ugk.joint_admission.types import AuthorityGrant
    from ugk.joint_admission.authority import reconstruct_authority
    from ugk.integrity.external_reversible import detect_orphan_prepares
    db=d/'ugk.sqlite';m.need(not Path(str(db)+'-wal').exists() or Path(str(db)+'-wal').stat().st_size==0,'WAL_UNCHECKPOINTED')
    # Read-only store may create transient SQLite SHM sidecars; use a temporary copy.
    import tempfile,shutil
    with tempfile.TemporaryDirectory(prefix='mcct-r4-readonly-') as t:
        p=Path(t)/'ugk.sqlite';shutil.copyfile(db,p);store=UGKReceiptStore(str(p),read_only=True);m.need(store.verify_stream_hash() and store.verify_receipt_bodies(),'RECEIPT_BODY_OR_LINKAGE');rs=store.all_receipts();store.close()
    m.need(json.loads(m.canonical([asdict(r) for r in rs]))==read(d/'receipts.json'),'DB_EXPORT');by={r.h_r:r for r in rs};idx={r.h_r:i for i,r in enumerate(rs)};m.need(len(by)==len(rs),'RECEIPT_IDENTITY')
    cases=read(d/'roster.json');rows=read(d/'cases.json');images=read(d/'images.json');m.need(len(cases)==len(rows),'ROSTER');pub={};before=read(d/'orphans-before.json');after=read(d/'orphans-after.json');used=set();grant_count=0;defeater_count=0;outputs=[];visible_count=0;stage_count=0;native_count=0;callback_count=0;refuse_count=0;abort_count=0;recovered=0;grants_expected=[];defeaters_expected=[]
    for c,r in zip(cases,rows):
        m.need(c['id']==r['id'] and c['disposition']==r['disposition'],'DISPOSITION:'+c['id']);raw=bytes.fromhex(c['raw_hex']);exp=m.reference(c['lane'],raw);m.need(exp==c['expected'],'COMPUTATIONAL_REFERENCE');actual=r['actual'];native_count+=len(actual);m.need(actual==({} if c['compute_grant']=='missing' else {n:exp for n in images[c['lane']]}),'NATIVE_RECORD');eligible=m.eligible(c['lane'],exp);expected_stages=['compute'] if r['disposition'] in ('COMPUTE_REFUSED','COMPUTE_ABORTED') else ['compute','publish']+(['recovery'] if r['disposition']=='RECONCILED_RECORDED' else []);m.need([x['stage'] for x in r['stages']]==expected_stages,'STAGE_ROSTER');b=bytes.fromhex(exp['output_hex']) if exp['status']=='COMPUTED' else b''
        for st in r['stages']:
            stage=st['stage'];stage_count+=1;roots=st['receipts'];m.need(bool(roots) and all(x in by and x not in used for x in roots),'RECEIPT_BINDING');used.update(roots);start=idx[roots[0]];m.need([x.h_r for x in rs[start:start+len(roots)]]==roots,'RECEIPT_SEQUENCE');prefix=rs[:start];pos=reconstruct_authority(prefix,subject_commitment=m.subject(c,stage,images[c['lane']]),grantee=m.GRANTEE,jurisdiction=m.JURISDICTION,op=m.OP,current_epoch=m.EPOCH,requested_effect_class='EXTERNAL_REVERSIBLE' if stage=='publish' else 'PURE');g=m.grant_spec(c,stage,images[c['lane']]);
            if g is not None:
                gg=AuthorityGrant(**g);grants_expected.append(json.loads(m.canonical(asdict(gg))));grant_count+=1
            if stage=='publish' and c['publish_grant']=='revoked':
                from ugk.joint_admission.types import AuthorityDefeater
                defeaters_expected.append(asdict(AuthorityDefeater(gg.grant_id,gg.revocation_predicate_commitment,True,True,m.EPOCH)));defeater_count+=1
            computed=None if stage=='compute' or exp['status']!='COMPUTED' else m.blob(b);antecedent=None if stage=='compute' else r['stages'][0]['receipts'][-1] if stage=='publish' else r['stages'][1]['callbacks'][0];par=m.params(c,stage,images[c['lane']],pos,computed,antecedent);ok=stage!='publish' or eligible;m.need(st['parameters']==par and st['authorized']==pos.authorized and st['eligible']==ok,'GATE_INPUT');expected_auth=(c['compute_grant']=='allow') if stage=='compute' else (c['publish_grant']=='allow') if stage=='publish' else True;m.need(pos.authorized==expected_auth,'EXPECTED_AUTHORITY');can=pos.authorized and ok;m.need(bool(st['callbacks'])==can and len(st['callbacks'])<=1,'CALLBACK_COUNT');callback_count+=len(st['callbacks']);r0=by[roots[0]];m.need(r0.op==('gate_admit' if can else 'gate_refuse') and r0.parameters.get('op')==m.OP and r0.parameters.get('parameters')==par,'GATE_RECEIPT');m.need(r0.authority==m.GRANTEE,'GATE_AUTHORITY')
            if not can:
                refuse_count+=1;m.need(st['status']=='REFUSED' and len(roots)==1 and r0.failed and st['visible_before_callback']==[],'REFUSAL');continue
            m.need(not r0.failed,'ADMISSION');stat=st['status'];expected_stat='ABORTED' if (stage=='compute' and c['mode']=='compute_abort') or (stage=='publish' and c['mode']=='before_write') else 'INTERRUPTED' if stage=='publish' and c['mode'] in ('after_write','after_write_hold') else 'COMPLETED';m.need(stat==expected_stat,'STAGE_DISPOSITION');terminal=by[roots[-1]];visible=roots[:2] if stage=='publish' else roots[:1];m.need(st['visible_before_callback']==visible,'DURABLE_BEFORE_CALLBACK_OBSERVATION');visible_count+=len(visible)
            if stage=='publish':
                m.need(len(roots)==(2 if stat=='INTERRUPTED' else 3) and st['callbacks']==[roots[1]],'PUBLICATION_PHASES');prep=by[roots[1]];m.need(prep.op==m.OP and prep.effect_atomicity=='external_reversible' and prep.effect_phase=='prepare' and prep.effect_gate_admit_ref==r0.h_r and prep.effect_idempotency_key==par['subject_commitment'] and prep.parameters==par,'PREPARE');
                if stat!='INTERRUPTED':m.need(terminal.effect_prepare_ref==prep.h_r and terminal.effect_idempotency_key==prep.effect_idempotency_key and terminal.effect_phase==('commit' if stat=='COMPLETED' else 'abort') and terminal.failed==(stat=='ABORTED') and terminal.parameters==par,'PUBLICATION_TERMINAL')
                if stat=='ABORTED':m.need(terminal.effect_abort_reason=='external_effect_not_performed','PUBLICATION_ABORT_REASON')
            else:
                m.need(len(roots)==2 and st['callbacks']==[roots[0]],'PURE_PHASES');m.need(terminal.op==m.OP and terminal.effect_atomicity=='pure' and terminal.failed==(stat=='ABORTED'),'PURE_TERMINAL')
                if stat=='ABORTED':m.need(terminal.effect_gate_admit_ref==r0.h_r and terminal.effect_abort_reason=='effect_failure' and terminal.parameters=={**par,'effect_aborted':True},'PURE_ABORT')
                else:m.need(terminal.parameters==par,'PURE_SUCCESS_BINDING')
            if stat=='ABORTED':abort_count+=1
        if r['disposition'] in ('PUBLISHED','RECONCILED_RECORDED','IN_DOUBT_HELD'):
            p=d/'published'/(c['id']+'.bin');m.need(p.is_file() and p.read_bytes()==b,'PUBLICATION_READBACK');pub[p.name]=m.blob(b)
        if r['disposition']=='RECONCILED_RECORDED':
            recovered+=1;rr=r['recovery'];prep=r['stages'][1]['callbacks'][0];obs=m.blob(b);expected_ref=m.root('MCCT.T6R4.READBACK.V1',{'prepare':prep,'observation':obs,'receipt':r['stages'][-1]['receipts'][-1]});m.need(rr=={'prepare':prep,'observation':obs,'evidence_ref':expected_ref,'terminal':rr['terminal'],'effect_reexecutions':0},'RECOVERY_RECORD');term=by[rr['terminal']];m.need(term.effect_prepare_ref==prep and term.effect_phase=='commit' and not term.failed and idx[term.h_r]>idx[r['stages'][-1]['receipts'][-1]],'RECOVERY_TERMINAL');m.need(term.parameters.get('reconciled') is True and term.parameters.get('reconciliation_evidence_ref')==expected_ref,'RECOVERY_PROVENANCE');used.add(term.h_r)
        if r['disposition'] in ('PUBLISHED','RECONCILED_RECORDED','IN_DOUBT_HELD'):
            terminal=r['recovery']['terminal'] if 'recovery' in r else r['stages'][1]['receipts'][-1] if r['disposition']=='PUBLISHED' else None
            outputs.append({'case':r['id'],'file':r['id']+'.bin','bytes':m.blob(b),'disposition':r['disposition'],'terminal_receipt':terminal,'fixture_consumable':terminal is not None,**m.BOUND})
    m.need(outputs==read(d/'output-register.json'),'OUTPUT_REGISTER')
    grants=[r.parameters['joint_record'] for r in rs if r.op=='authority_grant_record' and not r.failed];defeaters=[r.parameters['joint_record'] for r in rs if r.op=='authority_defeater_record' and not r.failed];m.need(sorted(grants,key=lambda g:g['grant_id'])==sorted(grants_expected,key=lambda g:g['grant_id']) and defeaters==defeaters_expected,'GRANT_ROSTER');m.need(set(pub)=={p.name for p in (d/'published').iterdir()},'PUBLICATION_INVENTORY');m.need(after==detect_orphan_prepares(rs) and len(after)==1 and len(before)==2,'ORPHAN_COUNTS');first_recovery=min(idx[r['stages'][-1]['receipts'][0]] for r in rows if 'recovery' in r);m.need(before==detect_orphan_prepares(rs[:first_recovery]),'ORPHAN_BEFORE_REPLAY');m.need(all(x['prepare_ref']==next(r for r in rows if r['id']=='publish-in-doubt')['stages'][1]['callbacks'][0] for x in after),'RETAINED_ORPHAN');
    # No additional application checkpoint or gate records outside the fixed roster (grant record gates are separate).
    for r in rs:
        if r.op==m.OP or (r.op in ('gate_admit','gate_refuse') and r.parameters.get('op')==m.OP):m.need(r.h_r in used,'UNEXPECTED_CHECKPOINT')
    return {'status':'PASS_WITH_RETAINED_FIXTURE_HOLD','cases':len(cases),'native_observations':native_count,'fixture_grants':grant_count,'fixture_revocations':defeater_count,'checkpoints':stage_count,'callbacks':callback_count,'separate_connection_receipt_observations':visible_count,'refused_checkpoints':refuse_count,'aborted_checkpoints':abort_count,'normal_publications':sum(r['disposition']=='PUBLISHED' for r in rows),'reconciled_publications':recovered,'retained_in_doubt':len(after),'fixture_files':len(pub),'receipt_count':len(rs),'receipt_linkage_verified':True,'receipt_bodies_verified':True,'recovery_effect_reexecutions':0,**m.BOUND}
if __name__=='__main__':print(json.dumps(verify(Path(sys.argv[1])),sort_keys=True))
