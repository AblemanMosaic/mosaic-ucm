#!/usr/bin/env python3
"""Read-only verification and explicit extraction of exact research companion releases."""
from pathlib import Path, PurePosixPath
import argparse, hashlib, json, re, stat, zipfile

ROOT = Path(__file__).resolve().parents[1]

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def sha(b):
    return hashlib.sha256(b).hexdigest()

def safe_path(n):
    p = PurePosixPath(n)
    require(bool(p.parts) and not p.is_absolute() and '..' not in p.parts and '\\' not in n and ':' not in n and p.as_posix() == n, 'UNSAFE_PATH')
    return p

def load_and_verify(archives=None):
    lock = json.loads((ROOT / 'spec/research-companions-lock.json').read_bytes())
    verified = []
    for pin in lock['companions']:
        rel = safe_path(pin['path'])
        path = Path(archives).resolve() / rel.name if archives is not None else ROOT.joinpath(*rel.parts)
        require(path.is_file(), 'EXTERNAL_COMPANION_REQUIRED:' + pin['id'])
        raw = path.read_bytes()
        require(len(raw) == pin['bytes'] and sha(raw) == pin['sha256'], 'ARCHIVE_PIN:' + pin['id'])
        files = {}
        with zipfile.ZipFile(path) as archive:
            for info in archive.infolist():
                p = safe_path(info.filename)
                require(p.parts[0] == pin['archive_root'] and len(p.parts) > 1 and not info.is_dir() and not stat.S_ISLNK(info.external_attr >> 16), 'ARCHIVE_MEMBER')
                n = PurePosixPath(*p.parts[1:]).as_posix()
                require(n not in files, 'DUPLICATE_MEMBER')
                files[n] = archive.read(info)
        require(len(files) == pin['archive_members'], 'ARCHIVE_COUNT')
        expected = {}
        for line in files['SHA256SUMS'].decode('utf-8').splitlines():
            h, n = line.split('  ', 1)
            safe_path(n)
            require(re.fullmatch('[0-9a-f]{64}', h) and n not in expected and n != 'SHA256SUMS', 'BAD_MANIFEST')
            expected[n] = h
        require(expected == {n: sha(b) for n,b in files.items() if n != 'SHA256SUMS'}, 'COMPANION_MANIFEST:' + pin['id'])
        verified.append((pin, files, len(expected)))
    atlas, aclab = verified
    snap = json.loads(atlas[1]['legend/v4/snapshot.json'])
    reg = json.loads(atlas[1]['legend/v4/registry.json'])
    pins = json.loads(aclab[1]['src/mosaic_aclab/pins.json'])
    require(all(snap[k] == v for k,v in atlas[0]['legend'].items()), 'LEGEND_METADATA_PIN')
    require(snap['record_count'] == len(snap['directory']) == sum(snap['counts'].values()) == reg['entry_count'], 'LEGEND_COUNT')
    require(snap['registry_root'] == reg['registry_root'] == pins['atlas']['registry_root'] and snap['root'] == pins['atlas']['snapshot_root'], 'LEGEND_ROOT_PIN')
    require(pins == aclab[0]['upstream_pins'] and pins['atlas']['sha256'] == atlas[0]['sha256'], 'ACLAB_ATLAS_PIN')
    cgre = next(x for x in json.loads((ROOT/'spec/dependency-lock.json').read_bytes())['dependencies'] if x['id']=='CGRE_CORE')
    require(pins['cgre']['sha256'] == cgre['expected_sha256'], 'ACLAB_CGRE_PIN')
    return lock, verified

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('operation', choices=('verify','extract'))
    p.add_argument('--out', type=Path)
    p.add_argument('--archives', type=Path, help='directory of separately held exact companion archives')
    args = p.parse_args()
    lock, items = load_and_verify(args.archives)
    result = {'standing':'INFORMATION_ONLY','authority_effect':'NONE','runtime_integration':'NOT_ESTABLISHED','companions':[{'id':pin['id'],'archive_sha256':pin['sha256'],'manifest_members_verified':count} for pin,_,count in items], 'legend':items[0][0]['legend']}
    if args.operation == 'extract':
        require(args.out is not None, 'OUTPUT_REQUIRED')
        out = args.out.resolve()
        require(out != ROOT and ROOT not in out.parents and not out.exists(), 'NEW_OUTPUT_OUTSIDE_SEALED_CORE_REQUIRED')
        out.mkdir(parents=True)
        for pin, files, _ in items:
            for name, data in files.items():
                dest = out / pin['archive_root'] / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(data)
        result['extracted_to'] = str(out)
    print(json.dumps(result, indent=2, sort_keys=True))

if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as e:
        raise SystemExit('REFUSED: ' + str(e))
