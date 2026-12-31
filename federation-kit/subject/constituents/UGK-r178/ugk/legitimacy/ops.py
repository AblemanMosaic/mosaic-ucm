"""One-chain BS-01 recorders for active legitimacy evidence."""
from __future__ import annotations
from dataclasses import asdict
from ugk.joint_admission.seal import _mint_governed_execution_seal
from .records import ASRAssessmentEvidence, ThetaDeclarationRecord, RefoundingRecord, surface_from_record

PROTECTED_OPS=frozenset({"asr_assessment_evidence","theta_declaration","refounding_record"})

def _record(kernel, op, authority, record):
    surface=surface_from_record(record)
    params={"legitimacy_record":surface}
    seal=_mint_governed_execution_seal(op,params)
    return kernel.execute(op=op,authority=authority,parameters=params,gate=lambda:True,governed_execution_seal=seal)

def record_asr_assessment(kernel, *, authority: str, record: ASRAssessmentEvidence):
    return _record(kernel,"asr_assessment_evidence",authority,record)

def record_theta_declaration(kernel, *, authority: str, record: ThetaDeclarationRecord):
    return _record(kernel,"theta_declaration",authority,record)

def record_refounding(kernel, *, authority: str, record: RefoundingRecord):
    if record.ordinary_amendment_eligible:
        raise ValueError("REFOUNDING_LAUNDERED_AS_AMENDMENT_REFUSED")
    return _record(kernel,"refounding_record",authority,record)
