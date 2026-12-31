#!/usr/bin/env python3
"""Mint-time archive hygiene + release-tree admissibility assertion.

Fails closed on bytecode/cache entries, unsafe archive paths, forbidden `--` root names,
or any unexpected/missing top-level release entry under the canonical release-tree policy.
"""
from __future__ import annotations
import importlib.util, sys, tarfile
from pathlib import Path, PurePosixPath

def check(tarball_path: str):
    offenders=[]
    with tarfile.open(tarball_path,'r:*') as tf:
        for m in tf.getmembers():
            name=m.name; low=name.lower()
            cleaned=name
            while cleaned.startswith('./'): cleaned=cleaned[2:]
            pp=PurePosixPath(cleaned) if cleaned else PurePosixPath('.')
            if cleaned and (pp.is_absolute() or '..' in pp.parts): offenders.append('unsafe-path:'+name)
            if low.endswith('.pyc') or '__pycache__' in low or low.endswith('.pyo'): offenders.append(name)
    tool=Path(__file__).resolve().parent/'release'/'release_tree_admissibility.py'
    spec=importlib.util.spec_from_file_location('_release_tree_admissibility',tool); mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    ok,failures,_=mod.check_archive(Path(tarball_path))
    offenders.extend(failures)
    return offenders

def main(argv):
    if len(argv)!=2: print('usage: archive_hygiene_check.py <tarball>'); return 2
    offenders=check(argv[1])
    if offenders:
        print(f'HYGIENE FAIL: {len(offenders)} archive hygiene/admissibility violation(s):')
        for o in offenders[:50]: print('  '+o)
        return 1
    print(f'HYGIENE PASS: {argv[1]} has no bytecode/cache/unsafe paths and matches the closed top-level release policy.')
    return 0
if __name__=='__main__': raise SystemExit(main(sys.argv))
