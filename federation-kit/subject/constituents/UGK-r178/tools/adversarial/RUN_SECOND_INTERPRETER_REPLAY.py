#!/usr/bin/env python3
"""Portable exact-archive CPython 3.12 recurrence-lane runner.

Run this script *with CPython 3.12* on an independent host. It verifies the
interpreter identity, hashes the exact candidate archive, extracts it to a temporary
directory, and executes that archive's own bounded recurrence probe. The output lane
receipt can then be combined with the CPython 3.13 builder lane by
``finalize_interpreter_matrix.py``.
"""
from __future__ import annotations
import argparse, hashlib, platform, subprocess, sys, tarfile, tempfile
from pathlib import Path

def sha(path:Path)->str:
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''): h.update(chunk)
    return h.hexdigest()

def main()->int:
    ap=argparse.ArgumentParser(); ap.add_argument('archive'); ap.add_argument('output'); a=ap.parse_args()
    if platform.python_implementation()!='CPython' or sys.version_info[:2]!=(3,12):
        print('REFUSED: second interpreter lane requires CPython 3.12; observed '+platform.python_implementation()+' '+platform.python_version(),file=sys.stderr)
        return 2
    archive=Path(a.archive).resolve(); output=Path(a.output).resolve(); digest=sha(archive)
    with tempfile.TemporaryDirectory(prefix='ugk-t3-cpython312-') as td:
        root=Path(td)/'extract'; root.mkdir()
        with tarfile.open(archive,'r:gz') as tf: tf.extractall(root)
        probe=root/'tools/adversarial/cross_interpreter_probe.py'
        if not probe.is_file():
            print('REFUSED: recurrence probe missing from exact archive',file=sys.stderr); return 3
        p=subprocess.run([sys.executable,'-B',str(probe),'--root',str(root),'--archive-sha256',digest,'--output',str(output)],cwd=root)
        if p.returncode: return p.returncode
    print('TURN3_SECOND_INTERPRETER_REPLAY_COMPLETE:'+str(output))
    return 0
if __name__=='__main__': raise SystemExit(main())
