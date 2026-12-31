import hashlib
from pathlib import Path
p=Path(__file__).resolve().parent
manifest=p/'SHA256SUMS'
e={}
for line in manifest.read_text(encoding='utf-8').splitlines():
    h,n=line.split('  ',1)
    if n in e: raise SystemExit('duplicate: '+n)
    e[n]=h
a={f.relative_to(p).as_posix() for f in p.rglob('*') if f.is_file() and f!=manifest}
if a!=set(e): raise SystemExit('inventory mismatch: '+repr(sorted(a^set(e))))
for n,h in e.items():
    if hashlib.sha256((p/n).read_bytes()).hexdigest()!=h: raise SystemExit('digest mismatch: '+n)
print('PASS: '+str(len(e))+' exact distribution files; authority effect NONE')
