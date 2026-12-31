"""Verify exact inventory. Integrity only; no authorization."""
from pathlib import Path,PurePosixPath
import hashlib,re
ROOT=Path(__file__).resolve().parent
expected={}
for line in (ROOT/'SHA256SUMS').read_text(encoding='utf-8').splitlines():
    h,p=line.split('  ',1);q=PurePosixPath(p)
    if not re.fullmatch('[0-9a-f]{64}',h) or p in expected or q.is_absolute() or '..' in q.parts or q.as_posix()!=p or '\\' in p or ':' in p or p=='SHA256SUMS':raise SystemExit('Invalid manifest')
    expected[p]=h
actual={}
for p in ROOT.rglob('*'):
    if p.is_symlink():raise SystemExit('Symlink refused')
    if p.is_file() and p!=ROOT/'SHA256SUMS':actual[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
if actual!=expected:raise SystemExit('FAIL: inventory or byte mismatch')
print(f'PASS: {len(actual)} manifested files; integrity only.')
