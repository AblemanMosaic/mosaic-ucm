"""Verify this exact source snapshot without importing the engine or running native code."""
import argparse, hashlib, re, sys
from pathlib import Path, PurePosixPath
ROOT = Path(__file__).resolve().parent


def require(condition, message):
    if not condition:
        raise ValueError(message)


def inventory(root, git_checkout=False):
    result = {}
    for path in root.rglob('*'):
        rel = path.relative_to(root).as_posix()
        if git_checkout and (rel == '.git' or rel.startswith('.git/')):
            continue
        require(not path.is_symlink(), 'symlink: ' + rel)
        if path.is_dir():
            continue
        require(path.is_file(), 'non-regular file: ' + rel)
        if rel != 'SHA256SUMS':
            result[rel] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def parse_manifest(raw):
    result = {}
    for line in raw.decode('utf-8').splitlines():
        digest, name = line.split('  ', 1); path = PurePosixPath(name)
        require(re.fullmatch('[0-9a-f]{64}', digest) is not None and name not in result
                and not path.is_absolute() and '..' not in path.parts and path.as_posix() == name
                and '\\' not in name and ':' not in name and name != 'SHA256SUMS', 'invalid manifest entry')
        result[name] = digest
    require(bool(result), 'empty manifest')
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--git-checkout', action='store_true'); a = p.parse_args()
    expected = parse_manifest((ROOT/'SHA256SUMS').read_bytes()); actual = inventory(ROOT, a.git_checkout)
    require(expected.keys() == actual.keys(), 'inventory mismatch: missing=' + str(sorted(expected.keys()-actual.keys())) + ' extra=' + str(sorted(actual.keys()-expected.keys())))
    for name, digest in expected.items():
        require(actual[name] == digest, 'byte mismatch: ' + name)
    print(f'PASS: {len(actual)} source files; exact snapshot integrity only, no authorization.')

if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError) as exc:
        print('FAIL:', exc, file=sys.stderr); sys.exit(1)
