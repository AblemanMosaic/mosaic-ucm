#!/usr/bin/env python3
from __future__ import annotations
import hashlib
import os
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT.parent / (ROOT.name + '.zip')
EXCLUDE = {'.pytest_cache', '__pycache__'}

def include(path):
    return not any(part in EXCLUDE or part.endswith('.pyc') for part in path.parts)

def main():
    files = [p for p in ROOT.rglob('*') if p.is_file() and include(p.relative_to(ROOT))]
    files.sort(key=lambda p: p.relative_to(ROOT).as_posix())
    with zipfile.ZipFile(OUT, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in files:
            rel = f'{ROOT.name}/{p.relative_to(ROOT).as_posix()}'
            info = zipfile.ZipInfo(rel, date_time=(1980,1,1,0,0,0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = (0o644 & 0xFFFF) << 16
            z.writestr(info, p.read_bytes(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    digest = hashlib.sha256(OUT.read_bytes()).hexdigest()
    sha = OUT.with_suffix(OUT.suffix + '.sha256')
    sha.write_text(f'{digest}  {OUT.name}\n', encoding='ascii', newline='\n')
    print(f'{OUT}\nsha256={digest}\nentries={len(files)}')

if __name__ == '__main__':
    main()
