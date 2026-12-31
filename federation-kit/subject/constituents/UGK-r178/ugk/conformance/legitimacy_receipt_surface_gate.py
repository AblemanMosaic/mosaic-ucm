"""Amendment-30 schema/one-chain gate — UGK-BODY-v9 legitimacy evidence. GATE_GROUP = \"conformance\""""
from __future__ import annotations
import os, shutil, tempfile
from pathlib import Path


def run():
    import ugk.kernel as km
    from ugk.kernel import GovernanceKernel, ProtocolError
    from ugk.conformance._fixture import fixture_pubkey
    from ugk.legitimacy.records import ASRAssessmentEvidence, ThetaDeclarationRecord, RefoundingRecord
    from ugk.legitimacy.ops import record_asr_assessment, record_theta_declaration, record_refounding
    from ugk.storage.store import compute_h_body
    f=[]; old_env=os.environ.get('UGK_GENESIS_DIR'); old_pub=km.GOVERNOR_PUBKEY_HEX
    td=Path(tempfile.mkdtemp(prefix='ugk-leg-receipt-')); os.environ['UGK_GENESIS_DIR']=str(td)
    try:
        km.GOVERNOR_PUBKEY_HEX=fixture_pubkey(); k=GovernanceKernel(); k._ceremony(); k.open_session()
        # Ordinary receipt remains v7.
        k.execute(op='test_checkpoint',authority='system',parameters={'label':'legitimacy-v9-nonretroactive'},gate=lambda:True)
        ordinary=k.store.receipts_by_op('test_checkpoint')[-1]
        if ordinary.version!=7 or ordinary.legitimacy_record_type is not None: f.append('ordinary receipt moved out of v7')
        asr=ASRAssessmentEvidence('s'*64,'CONSTITUTIONAL_AMENDMENT_ADMISSION','a'*64,'f'*64,'t'*64,'ASRVerifiedExact','PASS',2,'ASR_EXACT_MINIMAL_DECISIVE_COURT/v1',('COURT_VERSION_CHANGED','THETA_SCHEMA_CHANGED','CORPUS_ROOT_CHANGED','GROUND_TRUTH_REVISED'),True)
        record_asr_assessment(k,authority='governor',record=asr)
        ra=k.store.receipts_by_op('asr_assessment_evidence')[-1]
        if ra.version!=9 or ra.legitimacy_record_type!='ASR_ASSESSMENT_EVIDENCE' or ra.legitimacy_record_root!=asr.record_root: f.append('ASR evidence not receipt-native v9')
        th=ThetaDeclarationRecord('s'*64,'t'*64,'theta:30'); record_theta_declaration(k,authority='governor',record=th)
        rt=k.store.receipts_by_op('theta_declaration')[-1]
        if rt.version!=9 or rt.legitimacy_record_type!='THETA_DECLARATION': f.append('Theta declaration not receipt-native v9')
        rr=RefoundingRecord('UGK-ERA-1','UGK-ERA-2','1'*64,'2'*64,'3'*64,'4'*64,('5'*64,)); record_refounding(k,authority='governor',record=rr)
        rf=k.store.receipts_by_op('refounding_record')[-1]
        if rf.version!=9 or rf.legitimacy_record_type!='REFOUNDING_RECORD': f.append('RefoundingRecord not receipt-native v9')
        if not k.store.verify_receipt_bodies(): f.append('v7/v9 body verification failed')
        # Raw protected op without exact seal must refuse with zero mutation.
        before=k.store.receipt_count()
        try:
            k.execute(op='asr_assessment_evidence',authority='governor',parameters={'legitimacy_record':{'record_type':'ASR_ASSESSMENT_EVIDENCE','record_root':'x'}},gate=lambda:True)
            f.append('raw ASR evidence bypassed protected one-chain seam')
        except ProtocolError: pass
        if k.store.receipt_count()!=before: f.append('protected-op refusal mutated chain')
        k.store.close()
    finally:
        km.GOVERNOR_PUBKEY_HEX=old_pub
        if old_env is None: os.environ.pop('UGK_GENESIS_DIR',None)
        else: os.environ['UGK_GENESIS_DIR']=old_env
        shutil.rmtree(td,ignore_errors=True)
    return (not f, 'legitimacy evidence is UGK-BODY-v9 on the canonical receipt chain; ordinary receipts stay v7; protected record ops cannot bypass the governed seal' if not f else '; '.join(f))

if __name__=='__main__':
    ok,d=run(); print('legitimacy_receipt_surface_gate:', 'PASS' if ok else 'FAIL', d)
