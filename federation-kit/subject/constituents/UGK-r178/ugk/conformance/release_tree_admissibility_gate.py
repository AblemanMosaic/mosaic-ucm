"""Release-tree closed-world admissibility gate (r175 corrective release)."""
from __future__ import annotations
import importlib.util
from pathlib import Path
from ugk.conformance import NOT_ESTABLISHED

def run():
    root=Path(__file__).resolve().parents[2]
    tool=root/'tools/release/release_tree_admissibility.py'
    policy=root/'tools/release/release_tree_policy.json'
    if not tool.is_file() or not policy.is_file():
        return NOT_ESTABLISHED,'release-tree policy/tool absent from packaged deployment'
    spec=importlib.util.spec_from_file_location('_release_tree_admissibility',tool); mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    ok,failures,detail=mod.check_tree(root)
    return ok, ('closed top-level allowlist PASS (%d entries)'%detail.get('actual_count',0)) if ok else '; '.join(failures)
if __name__=='__main__':
    ok,detail=run(); print(('PASS' if ok is True else 'N/EST' if ok==NOT_ESTABLISHED else 'FAIL'),detail)
