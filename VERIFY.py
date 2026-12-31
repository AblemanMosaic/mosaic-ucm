from hashlib import sha256
from pathlib import Path

root = Path(__file__).resolve().parent
rows = (root / 'SHA256SUMS').read_text(encoding='utf8').splitlines()
for line in rows:
    pin, name = line.split('  ', 1)
    path = root / name
    if not path.resolve().is_relative_to(root) or sha256(path.read_bytes()).hexdigest() != pin:
        raise SystemExit('Mismatch in ' + name)
print('PASS', len(rows), 'listed files')
