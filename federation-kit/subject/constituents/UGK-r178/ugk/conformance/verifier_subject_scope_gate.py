"""TC-F2/F3 successor replay protocol gate. GATE_GROUP = \"conformance\""""
from __future__ import annotations
import hashlib, tempfile
from pathlib import Path


def run():
    from ugk.legitimacy.verifier_scope import adjudicate_subject, run_no_bytecode
    f=[]
    with tempfile.TemporaryDirectory(prefix='ugk-scope-') as td:
        root=Path(td); (root/'a.txt').write_text('A'); (root/'b.txt').write_text('B')
        expected={'a.txt':hashlib.sha256(b'A').hexdigest(),'b.txt':hashlib.sha256(b'B').hexdigest()}
        r=adjudicate_subject(expected,root)
        if r['disposition']!='SUBJECT_MATCH' or r['missing'] or r['changed'] or r['extra']: f.append('exact subject not SUBJECT_MATCH')
        (root/'successor.txt').write_text('new')
        r2=adjudicate_subject(expected,root)
        if r2['disposition']!='VERIFIER_SUBJECT_SCOPE_REFUSED' or r2['extra']!=['successor.txt']: f.append('successor extras not typed scope refusal')
        (root/'successor.txt').unlink(); (root/'a.txt').write_text('tampered')
        r3=adjudicate_subject(expected,root)
        if r3['disposition']!='VERIFIER_SUBJECT_BYTES_MISMATCH_REFUSED' or r3['changed']!=['a.txt']: f.append('changed predecessor bytes not typed bytes refusal')
        # Observation hygiene is protocol-owned, not a caller instruction.
        (root/'emit.py').write_text('import sys; print(sys.flags.dont_write_bytecode)')
        cp=run_no_bytecode(['python3','emit.py'],root)
        if cp.returncode or cp.stdout.strip()!='1' or (root/'__pycache__').exists(): f.append('no-bytecode verifier observation posture absent')
    return (not f, 'predecessor verifier exact subject passes; successor subject yields typed SCOPE refusal; byte mutation yields typed BYTES refusal; no-bytecode observation is mandatory' if not f else '; '.join(f))

if __name__=='__main__':
    ok,d=run(); print('verifier_subject_scope_gate:', 'PASS' if ok else 'FAIL', d)
