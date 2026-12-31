"""Read-only verifier for the CCO r001 local topic-crystal edition (Python 3)."""
from collections import defaultdict
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parent
TRAILERS = {'PAYLOAD_MANIFEST.json', 'ARCHIVE_ROOT.json', 'SHA256SUMS.txt'}


def check(condition, detail):
    if not condition:
        raise ValueError(detail)


def unique_fields(pairs):
    value = {}
    for key, item in pairs:
        check(key not in value, 'duplicate JSON field ' + key)
        value[key] = item
    return value


def load(path):
    return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique_fields)


def digest(value):
    data = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False)
    return hashlib.sha256(data.encode('utf-8')).hexdigest()


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(root=ROOT):
    index = load(root / 'indexes/CURRENT_OBJECT_INDEX.json')
    closure = load(root / 'closures/CCO_TOPIC_CLOSURE_R001.json')
    profile = load(root / 'CANONICAL_PROFILE.json')
    expected = {}
    by_type = defaultdict(dict)
    for path in sorted((root / 'objects').rglob('*.json')):
        env = load(path)
        key = env['local_key']
        typ = env['object_type']
        address = env.pop('address')
        commitment = env.pop('object_commitment_sha256')
        check(env['canonical_profile'] == profile['profile_id'] and env['namespace'] == profile['namespace'], 'profile: '+key)
        check(env['status'] == 'CURRENT' and env['schema'] == 'gsm.cco.condex-envelope/1', 'unrecognized envelope: '+key)
        check(digest(env) == commitment, 'object commitment: '+key)
        check(address == 'condex:gsm-cco:'+key+'@sha256:'+commitment, 'address: '+key)
        rel = path.relative_to(root).as_posix()
        check(rel == 'objects/'+typ+'/'+key+'--'+commitment[:12]+'.json', 'path: '+key)
        check(key not in expected, 'duplicate key: '+key)
        expected[key] = {'address':address, 'type':typ, 'path':rel}
        by_type[typ][key] = address
    check(expected == index, 'current index and objects disagree')
    for typ, entries in by_type.items():
        check(load(root / 'indexes' / (typ.upper()+'_INDEX.json')) == entries, 'type index: '+typ)
    check({p.name for p in (root/'indexes').iterdir()} == {'CURRENT_OBJECT_INDEX.json'} | {typ.upper()+'_INDEX.json' for typ in by_type}, 'index set differs')
    check(closure['profile'] == profile['profile_id'] and closure['namespace'] == profile['namespace'], 'closure profile')
    check(closure['member_count'] == len(index), 'closure count')
    check(closure['members'] == [index[key]['address'] for key in sorted(index)], 'exact closure membership')
    claimed = closure.pop('closure_commitment_sha256')
    check(digest(closure) == claimed, 'closure commitment')
    files = {p.relative_to(root).as_posix():p for p in root.rglob('*') if p.is_file() and '__pycache__' not in p.relative_to(root).parts}
    manifest = load(root/'PAYLOAD_MANIFEST.json')
    check(set(manifest['files']) == set(files)-TRAILERS, 'payload membership')
    for name, h in manifest['files'].items():
        check(file_hash(files[name]) == h, 'payload bytes: '+name)
    ar = load(root/'ARCHIVE_ROOT.json')
    check(ar['archive_root_sha256'] == digest(manifest), 'manifest commitment')
    check(ar['closure_commitment_sha256'] == claimed, 'root/closure mismatch')
    expected_sums = ''.join(file_hash(files[name])+'  '+name+'\n' for name in sorted(set(files)-{'SHA256SUMS.txt'}))
    check((root/'SHA256SUMS.txt').read_text() == expected_sums, 'checksums differ')
    return {'status':'PASS', 'exact_objects':len(index), 'types':len(by_type), 'closure_sha256':claimed, 'payload_files':len(manifest['files'])}


if __name__ == '__main__':
    try:
        print(json.dumps(verify(), indent=2))
    except (KeyError, TypeError, ValueError, OSError) as err:
        raise SystemExit('FAIL: '+str(err))
