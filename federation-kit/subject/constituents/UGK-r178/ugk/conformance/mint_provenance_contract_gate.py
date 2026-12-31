"""r175 mint-provenance contract gate.

Proves the release declaration names the exact canonical mint tool, external receipt
emitter, and closed-world tree policy shipped in this tree. This is an in-archive
contract check; the exact archive-bound mint receipt remains external to avoid self-reference.
"""
from __future__ import annotations
import hashlib,re
from pathlib import Path
from ugk.conformance import NOT_ESTABLISHED

def _sha(p:Path): return hashlib.sha256(p.read_bytes()).hexdigest()
def _field(txt,name):
    m=re.search(r'^'+re.escape(name)+r':\s*(\S+)',txt,re.M); return m.group(1) if m else None

def run():
    root=Path(__file__).resolve().parents[2]
    release=root/'RELEASE.txt'
    if not release.is_file(): return NOT_ESTABLISHED,'RELEASE.txt absent'
    txt=release.read_text(encoding='utf-8',errors='replace')
    expected={
      'mint_recipe':'ugk-canonical-gnu-tar-gzip-v2',
      'mint_tool':'tools/release/mint_release.sh',
      'mint_provenance_tool':'tools/release/mint_provenance.py',
      'tree_policy':'tools/release/release_tree_policy.json',
      'mint_receipt_schema':'ugk.release.mint-provenance.v1',
      'mint_receipt_location':'EXTERNAL_SIBLING',
    }
    failures=[]
    for k,v in expected.items():
        if _field(txt,k)!=v: failures.append(f'{k}_mismatch')
    paths={k:root/v for k,v in expected.items() if k in {'mint_tool','mint_provenance_tool','tree_policy'}}
    for k,p in paths.items():
        if not p.is_file(): failures.append(k+'_missing')
    hash_fields={
      'mint_tool_sha256': paths['mint_tool'],
      'mint_provenance_tool_sha256': paths['mint_provenance_tool'],
      'tree_policy_sha256': paths['tree_policy'],
    }
    for field,p in hash_fields.items():
        if p.is_file() and _field(txt,field)!=_sha(p): failures.append(field+'_drift')
    if paths['mint_tool'].is_file():
        tool=paths['mint_tool'].read_text(encoding='utf-8',errors='replace')
        for needle,label in [
          ('release_tree_admissibility.py','tree_admissibility_not_invoked'),
          ('tools/archive_hygiene_check.py','archive_hygiene_not_invoked'),
          ('mint_provenance.py','provenance_emitter_not_invoked'),
          ('mv "$tmp" "$OUT"','atomic_archive_publication_missing'),
          ('mv "$tmpr" "$RECEIPT"','atomic_receipt_publication_missing'),
        ]:
            if needle not in tool: failures.append(label)
    return (not failures, 'mint path + external provenance contract exact-bound' if not failures else '; '.join(failures))
if __name__=='__main__':
    ok,detail=run(); print(('PASS' if ok is True else 'N/EST' if ok==NOT_ESTABLISHED else 'FAIL'),detail)
