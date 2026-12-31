#!/usr/bin/env python3
"""Closed-world release-tree/archive top-level admissibility check.

Unlike the historical bytecode-only hygiene denylist, this policy says every shipped
root entry must be explicitly admitted. Unexpected entries and any `--`-prefixed root
name refuse the release before publication.
"""
from __future__ import annotations
import argparse, json, tarfile
from pathlib import Path, PurePosixPath

HERE=Path(__file__).resolve().parent
POLICY=HERE/'release_tree_policy.json'

def _policy():
    d=json.loads(POLICY.read_text(encoding='utf-8'))
    if d.get('schema')!='ugk.release-tree-policy.v1':
        raise ValueError('release_tree_policy_schema_mismatch')
    return d

def _check(names):
    d=_policy(); allowed=set(d['allowed_top_level']); prefixes=tuple(d.get('forbid_top_level_prefixes',[]))
    actual=set(names)
    unexpected=sorted(actual-allowed); missing=sorted(allowed-actual)
    prefixed=sorted(n for n in actual if prefixes and n.startswith(prefixes))
    failures=[]
    if unexpected: failures.append('unexpected_top_level:'+','.join(unexpected))
    if missing: failures.append('missing_required_top_level:'+','.join(missing))
    if prefixed: failures.append('forbidden_top_level_prefix:'+','.join(prefixed))
    return not failures, failures, {'allowed_count':len(allowed),'actual_count':len(actual),'unexpected':unexpected,'missing':missing,'forbidden_prefix':prefixed}

def check_tree(root:Path):
    names=[p.name for p in root.iterdir() if p.name!='.git']
    return _check(names)

def check_archive(path:Path):
    roots=set()
    with tarfile.open(path,'r:*') as tf:
        for m in tf.getmembers():
            name=m.name
            while name.startswith('./'): name=name[2:]
            if not name: continue
            pp=PurePosixPath(name)
            # GNU tar's canonical `-C ROOT -cf - .` recipe emits a root member
            # named `.`. PurePosixPath('.').parts is empty; the root container is
            # structural metadata, not a shipped top-level entry. Ignore it while
            # continuing to fail closed on absolute/traversal-bearing members.
            if not pp.parts:
                continue
            if pp.is_absolute() or '..' in pp.parts:
                return False,['unsafe_archive_member:'+m.name],{}
            roots.add(pp.parts[0])
    return _check(sorted(roots))

def main():
    ap=argparse.ArgumentParser(); g=ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--tree'); g.add_argument('--archive'); a=ap.parse_args()
    ok,failures,detail=check_tree(Path(a.tree).resolve()) if a.tree else check_archive(Path(a.archive).resolve())
    print(json.dumps({'pass':ok,'disposition':'ESTABLISHED' if ok else 'REFUSED','failures':failures,'detail':detail},indent=2,sort_keys=True))
    return 0 if ok else 1
if __name__=='__main__': raise SystemExit(main())
