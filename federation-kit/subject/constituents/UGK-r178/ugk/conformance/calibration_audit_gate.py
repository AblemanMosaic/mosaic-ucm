"""Adjudication-calibration measurement gate. GATE_GROUP = "conformance"

Calibration is measurement only: it must never mutate policy or grant standing/authority.
"""
from __future__ import annotations

def run():
    from ugk.joint_admission.calibration import CalibrationCase, audit_calibration, CalibrationRefusal
    cases=(
      CalibrationCase('1','fault',True,'ADMIT','c1','e1'),
      CalibrationCase('2','fault',False,'REFUSE','c1','e2'),
      CalibrationCase('3','fault',False,'ADMIT','c1','e3'),
      CalibrationCase('4','fault',True,'REFUSE','c1','e4'),
      CalibrationCase('5','fault',True,'SUSPEND','c1','e5'),
    )
    r=audit_calibration(cases,subject_domain='fault'); f=[]
    if (r.true_positive,r.true_negative,r.false_positive,r.false_negative,r.suspend_count)!=(1,1,1,1,1): f.append('confusion matrix mismatch')
    if (r.coverage,r.sensitivity,r.specificity)!=('4/5','1/2','1/2'): f.append('metric mismatch')
    if r.standing_effect!='NONE' or r.authority_effect!='NONE': f.append('calibration acquired standing/authority')
    try:
        audit_calibration(cases,subject_domain='other'); f.append('cross-domain calibration admitted')
    except CalibrationRefusal as x:
        if x.code!='SUBJECT_FIBER_MISMATCH_REFUSED': f.append('cross-domain wrong refusal '+x.code)
    return (not f, 'calibration is subject-bound governed measurement with TP/TN/FP/FN/SUSPEND and zero standing/authority effect' if not f else '; '.join(f))

if __name__=='__main__':
    ok,d=run(); print('calibration_audit_gate:', 'PASS' if ok else 'FAIL', d)
