#!/usr/bin/env python3
"""Verify exact Batch A packet inventory, not acceptance or authenticity."""
import hashlib, re, sys
from pathlib import Path, PurePosixPath
root=Path(__file__).resolve().parent
try:
    expected={}
    for l in (root/'SHA256SUMS').read_text(encoding='utf-8').splitlines():
        h,n=l.split('  ',1);p=PurePosixPath(n)
        if not re.fullmatch('[a-f0-9]{64}',h) or n in expected or p.is_absolute() or '..' in p.parts or '\\' in n or n=='SHA256SUMS':raise ValueError('manifest entry')
        expected[n]=h
    actual={}
    for p in root.rglob('*'):
        if p.is_symlink():raise ValueError('symlink')
        if p.is_dir():continue
        if not p.is_file():raise ValueError('nonregular file')
        n=p.relative_to(root).as_posix()
        if n!='SHA256SUMS':actual[n]=hashlib.sha256(p.read_bytes()).hexdigest()
    if not expected or expected!=actual:raise ValueError('inventory or digest mismatch')
    print(f'PASS: {len(actual)} exact files; INFORMATION_ONLY, authority_effect NONE')
except (OSError,ValueError) as e:
    print('REFUSED:',e,file=sys.stderr);raise SystemExit(2)
