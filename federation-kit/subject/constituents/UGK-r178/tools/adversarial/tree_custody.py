#!/usr/bin/env python3
"""Deterministic tree-custody manifest/diff helper for adversarial archive extraction checks."""
from __future__ import annotations
import hashlib, json
from pathlib import Path

EXCLUDED_PARTS = {"__pycache__", ".pytest_cache", "genesis"}
EXCLUDED_SUFFIXES = {".pyc", ".pyo"}


def sha(path: Path) -> str:
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024), b""):
            h.update(chunk)
    return h.hexdigest()


def manifest(root: Path) -> dict:
    root=root.resolve(); files={}
    for p in sorted(root.rglob("*")):
        if not p.is_file(): continue
        rel=p.relative_to(root)
        if any(part in EXCLUDED_PARTS for part in rel.parts): continue
        if p.suffix in EXCLUDED_SUFFIXES: continue
        files[rel.as_posix()]=sha(p)
    body={"schema":"ugk.tree-custody-manifest.v1","files":files}
    body["manifest_hash"]=hashlib.sha256(json.dumps(body,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
    return body


def compare(a: dict,b: dict)->dict:
    af=a.get("files",{}); bf=b.get("files",{})
    added=sorted(set(bf)-set(af)); removed=sorted(set(af)-set(bf)); changed=sorted(k for k in set(af)&set(bf) if af[k]!=bf[k])
    return {"pass":not(added or removed or changed),"added":added,"removed":removed,"changed":changed,
            "a_manifest_hash":a.get("manifest_hash"),"b_manifest_hash":b.get("manifest_hash")}

__all__=["manifest","compare"]
