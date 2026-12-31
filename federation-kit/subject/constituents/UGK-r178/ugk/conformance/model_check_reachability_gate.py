"""Finite joint-product reachability gate. GATE_GROUP = "conformance"""
from __future__ import annotations

def run():
    from ugk.joint_admission.model_check import run_model_check
    r=run_model_check(); f=[]
    if r.total_cases!=3200: f.append(f'expected 3200 cases, got {r.total_cases}')
    if r.mismatches: f.append(f'{r.mismatches} product disposition mismatches')
    if r.illegal_external_admits: f.append(f'{r.illegal_external_admits} illegal external admits')
    if not r.subject_fiber_attack_refused: f.append('subject-fiber attack not refused')
    if r.violation_roots: f.append('violation roots non-empty')
    if 'UNMARKED_LEGACY_OPS_REMAIN_REACHABLE_OUTSIDE_JOINT_ADMISSION_PROFILE' not in r.legacy_boundary: f.append('legacy boundary not explicit')
    return (not f, f'joint-product finite reachability closed: {r.total_cases} states, 0 mismatches, 0 illegal external admits; subject attack refused; legacy non-profile boundary explicit' if not f else '; '.join(f))

if __name__=='__main__':
    ok,d=run(); print('model_check_reachability_gate:', 'PASS' if ok else 'FAIL', d)
