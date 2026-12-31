"""Fail closed on stale hard-coded gate-count claims in declared live documentation surfaces."""
from __future__ import annotations
import re
from pathlib import Path
from ugk.conformance import NOT_ESTABLISHED
LIVE=(
 'tests/README.md','tests/run_full.py','verify_deep.sh','INTEGRITY_BASIS.md',
 'VERIFIER_BOUNDARY.md','tools/BATCHING_ANALYSIS.md','ugk/conformance/run_gates_batch.py',
)
PAT=re.compile(r'\b(?:\d+\s*/\s*\d+\s+gates?|\d+[ -]gate(?:s|\b)|\d+\s+gates?)\b',re.I)
def run():
    root=Path(__file__).resolve().parents[2]
    if not (root/'tests').exists(): return NOT_ESTABLISHED,'source-tree live docs absent from packaged deployment'
    hits=[]
    for rel in LIVE:
        p=root/rel
        if not p.is_file(): hits.append(rel+':missing'); continue
        for i,line in enumerate(p.read_text(encoding='utf-8',errors='replace').splitlines(),1):
            if PAT.search(line): hits.append(f'{rel}:{i}:{line.strip()}')
    return (not hits, 'live docs contain no hard-coded gate-count claims' if not hits else 'stale numeric gate claims: '+' | '.join(hits[:8]))
if __name__=='__main__':
    ok,detail=run(); print(('PASS' if ok is True else 'N/EST' if ok==NOT_ESTABLISHED else 'FAIL'),detail)
