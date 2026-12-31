"""Recheck the pinned GSM and the Turn A mechanism inventory. Python standard library."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
from zipfile import ZipFile, BadZipFile

ROOT = Path(__file__).resolve().parents[1]
TRUSTED_GSM = '12644237da9330dbbe9841d67d2106ea1efe3b6f9468f02baed24123fcdda938'


def require(condition, explanation):
    if not condition:
        raise ValueError(explanation)


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def file_hash(path):
    return sha256(path.read_bytes()).hexdigest()


def check_archive_members(path, members):
    if path.suffix == '.zip':
        with ZipFile(path) as archive:
            for name, expected in members.items():
                require(sha256(archive.read(name)).hexdigest() == expected, f'{path.name}: {name}')
    elif path.suffix == '.gz':
        with tarfile.open(path, 'r:gz') as archive:
            for name, expected in members.items():
                stream = archive.extractfile(name)
                require(stream is not None, f'{path.name}: missing member {name}')
                with stream:
                    require(sha256(stream.read()).hexdigest() == expected, f'{path.name}: {name}')
    else:
        raise ValueError(f'Cannot inspect archive format of {path.name}')


def check_inventory(directories, index):
    inventory = read_json(ROOT / 'inventory/mechanisms.json')
    sources = inventory['sources']
    records = inventory['mechanisms']
    source_keys = set()
    record_ids = set()
    fixtures = {p.stem for p in (ROOT/'fixtures').glob('*.json')}
    for row in records:
        name = row['id']
        require(name not in record_ids, f'duplicate mechanism {name}')
        record_ids.add(name)
        for field in ('evidence','edition_or_scope','open_mapping','resolution_owner','reuse_in_workbench'):
            require(row[field].strip(), f'{name}: missing {field}')
        require(row['model_keys'] and set(row['model_keys']) <= set(index), f'{name}: unknown ontology key')
        require(set(row['fixture_ids']) <= fixtures, f'{name}: unknown fixture')
        require(row['sources'] and set(row['sources']) <= set(sources), f'{name}: unresolved source')
        source_keys.update(row['sources'])
    require(source_keys == set(sources), 'inventory sources and mechanism references differ')
    packet_count = member_count = 0
    if directories:
        for key, source in sources.items():
            candidates = [directory / source['file'] for directory in directories]
            actual = next((candidate for candidate in candidates if candidate.is_file()), None)
            require(actual is not None, f'{key}: missing {source["file"]}')
            require(file_hash(actual) == source['sha256'], f'{key}: file digest mismatch')
            members = source.get('member_sha256', {})
            if members:
                check_archive_members(actual, members)
            packet_count += 1
            member_count += len(members)
    return {'rows':len(records), 'source_editions':len(sources), 'original_source_status':'PASS' if directories else 'NOT_RUN',
            'original_files_checked':packet_count, 'original_members_checked':member_count}


def run(directories):
    pins = read_json(ROOT/'baseline/pin.json')
    path = ROOT/'baseline'/pins['file']
    require(file_hash(path) == pins['sha256'] == TRUSTED_GSM, 'GSM archive pin mismatch')
    roadmap = pins['roadmap']
    require(file_hash(ROOT/'baseline'/roadmap['file']) == roadmap['sha256'], 'roadmap pin mismatch')
    checks = {}
    with ZipFile(path) as archive, tempfile.TemporaryDirectory() as work:
        index = json.loads(archive.read('indexes/CURRENT_OBJECT_INDEX.json'))
        ar = json.loads(archive.read('ARCHIVE_ROOT.json'))
        require(ar['archive_root_sha256'] == pins['archive_root_sha256'], 'GSM archive root mismatch')
        require(ar['closure_commitment_sha256'] == pins['closure_sha256'], 'GSM closure mismatch')
        # Only the already authenticated, locally authored ontology archive is unpacked here.
        archive.extractall(work)
        for script in ('validate.py','validate_semantic.py'):
            result = subprocess.run([sys.executable,'-E','-s','-B',script],cwd=work,capture_output=True,text=True,check=True)
            checks[script] = json.loads(result.stdout)
            require(checks[script]['status']=='PASS', f'baseline {script} failed')
    return {'status':'PASS','standing':'LOCAL_ARCHIVE_AND_REFERENCE_CHECKS','baseline_checks':checks,
            'authority_effect':'NONE','inventory':check_inventory(directories,index)}


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('--inventory-sources',type=Path,action='append',default=[],metavar='DIR',help='Original inventory source files; repeat for more directories.')
    try:
        report = run(args.parse_args().inventory_sources)
    except (ValueError, KeyError, OSError, BadZipFile, tarfile.TarError, subprocess.SubprocessError) as error:
        print(json.dumps({'status':'FAIL','error':str(error)}))
        return 1
    print(json.dumps(report,sort_keys=True,indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
