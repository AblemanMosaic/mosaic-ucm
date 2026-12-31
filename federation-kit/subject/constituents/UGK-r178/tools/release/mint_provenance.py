#!/usr/bin/env python3
"""Emit deterministic EXTERNAL mint provenance for a sealed candidate archive.

The receipt is intentionally outside the archive to avoid self-reference. It is created
before the mint script atomically publishes the final archive filename.
"""
from __future__ import annotations
import argparse, hashlib, json, re, tarfile
from pathlib import Path

def sha(p:Path): return hashlib.sha256(p.read_bytes()).hexdigest()
def canon(o): return json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()

def index_digest(archive:Path):
    rows=[]
    with tarfile.open(archive,'r:gz') as tf:
        for m in tf.getmembers():
            row={'name':m.name,'mode':m.mode,'uid':m.uid,'gid':m.gid,'mtime':m.mtime,'size':m.size,'type':m.type.decode('latin1') if isinstance(m.type,bytes) else str(m.type)}
            if m.isfile():
                f=tf.extractfile(m); row['content_sha256']=hashlib.sha256(f.read()).hexdigest() if f else None
            rows.append(row)
    return hashlib.sha256(canon(rows)).hexdigest(),len(rows)

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('archive'); ap.add_argument('worktree'); ap.add_argument('receipt'); ap.add_argument('--archive-label',default=None); a=ap.parse_args()
    archive=Path(a.archive).resolve(); wt=Path(a.worktree).resolve(); out=Path(a.receipt).resolve()
    txt=(wt/'RELEASE.txt').read_text(encoding='utf-8')
    rm=re.search(r'^release:\s+r(\d+)\b',txt,re.M); vm=re.search(r'^UGK v([0-9.]+)',txt)
    if not rm or not vm: raise SystemExit('release/version identity missing from RELEASE.txt')
    idx,n=index_digest(archive)
    body={
      'schema':'ugk.release.mint-provenance.v1',
      'release':'r'+rm.group(1),'version':vm.group(1),
      'archive_name':a.archive_label or archive.name,
      'archive_sha256':sha(archive),'archive_bytes':archive.stat().st_size,
      'archive_member_count':n,'archive_index_sha256':idx,
      'recipe_id':'ugk-canonical-gnu-tar-gzip-v2',
      'recipe_contract':{'sort':'name','owner':0,'group':0,'numeric_owner':True,'mtime':'2026-01-01T00:00:00Z','gzip':'-n','publication':'atomic_after_postpack_checks_and_receipt'},
      'mint_tool':'tools/release/mint_release.sh','mint_tool_sha256':sha(wt/'tools/release/mint_release.sh'),
      'mint_provenance_tool':'tools/release/mint_provenance.py','mint_provenance_tool_sha256':sha(wt/'tools/release/mint_provenance.py'),
      'tree_policy':'tools/release/release_tree_policy.json','tree_policy_sha256':sha(wt/'tools/release/release_tree_policy.json'),
      'archive_hygiene_tool_sha256':sha(wt/'tools/archive_hygiene_check.py'),
      'external_receipt':True,
      'self_reference_nonclaim':'Receipt is external and was not embedded into the archive it identifies.'
    }
    body['receipt_commitment']=hashlib.sha256(canon(body)).hexdigest()
    out.write_text(json.dumps(body,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    print(json.dumps({'pass':True,'archive_sha256':body['archive_sha256'],'receipt':str(out),'receipt_commitment':body['receipt_commitment']},sort_keys=True))
    return 0
if __name__=='__main__': raise SystemExit(main())
