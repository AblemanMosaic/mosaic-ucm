"""Verify or enumerate the exact managed input envelope of a Turn 9 occurrence."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path, PurePosixPath

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE))
import ucm02 as u

CONTRACT = 'federation/spec/federation-bootstrap-closure.json'
FEDERATION_INDEX = 'federation/SOURCE-SHA256SUMS'
PROVIDER_INDEX = 'federation/spec/hosted-source-pins.json'
PROFILES = ('hosted', 'native')
WORKLOADS = ('link-frame', 'recorded-lifecycle')


def manifest_entries(data):
    """Read a SHA256SUMS index with unique, distribution-relative POSIX paths."""
    result = {}
    for line in data.decode('utf-8').splitlines():
        digest, path = line.split('  ', 1)
        u.safe_name(path)
        u.require(re.fullmatch('[0-9a-f]{64}', digest) and path not in result,
                  'CLOSURE_MANIFEST_ENTRY:' + path)
        result[path] = digest
    u.require(result, 'CLOSURE_EMPTY_MANIFEST')
    return result


def file_identity(path):
    u.require(path.is_file() and not path.is_symlink(), 'CLOSURE_FILE_REQUIRED:' + str(path))
    digest = hashlib.sha256()
    length = 0
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
            length += len(chunk)
    return {'bytes': length, 'sha256': digest.hexdigest()}


def checked_bytes(root, name, pins):
    path = root / name
    u.require(path.is_file() and not path.is_symlink(), 'CLOSURE_FILE_REQUIRED:' + name)
    raw = path.read_bytes()
    u.require(u.digest(raw) == pins.get(name), 'CLOSURE_INDEX_DIGEST:' + name)
    return raw


def tree_names(root, subdirectory):
    directory = root / subdirectory
    u.require(directory.is_dir() and not directory.is_symlink(), 'CLOSURE_DIRECTORY:' + subdirectory)
    result = set()
    for path in directory.rglob('*'):
        u.require(not path.is_symlink(), 'CLOSURE_UNSEALED_LINK:' + str(path))
        if not path.is_dir():
            result.add(path.relative_to(root).as_posix())
    return result


def managed_inventory(root, distribution, federation, providers):
    """The old planning path actually checks every listed federation and provider file."""
    names = {'federation/' + name: digest for name, digest in federation.items()}
    names[FEDERATION_INDEX] = distribution[FEDERATION_INDEX]
    u.require(tree_names(root, 'federation') == set(names), 'CLOSURE_FEDERATION_INVENTORY')
    groups = providers['groups']
    expected = providers['files']
    found = set()
    for group in groups:
        found.update(tree_names(root, 'constituents/' + group))
    u.require(found == set(expected), 'CLOSURE_PROVIDER_INVENTORY')
    names.update(expected)
    inventory = {}
    for name, digest in sorted(names.items()):
        u.require(distribution.get(name) == digest, 'CLOSURE_OUTER_CORRESPONDENCE:' + name)
        identity = file_identity(root / name)
        u.require(identity['sha256'] == digest, 'CLOSURE_FILE_DIGEST:' + name)
        inventory[name] = identity
    return inventory


def validate_source_roles(contract, inventory, profile):
    roles = dict(contract['shared_sources'])
    if profile == 'native':
        roles.update(contract['native_sources'])
    for value in roles.values():
        for path in value if isinstance(value, list) else [value]:
            u.require(path in inventory, 'CLOSURE_UNBOUND_SOURCE_ROLE:' + path)
    return roles


def kernel_construction_files(root, entries, profile):
    manifest = 'federation/spec/kernel-construction-files.json'
    u.require(manifest in entries, 'KERNEL_CONSTRUCTION_INDEX')
    paths = u.decode((root / manifest).read_bytes())
    names = paths['shared'] + (paths['native_additions'] if profile == 'native' else [])
    u.require(len(names) == len(set(names)) and set(names) <= set(entries),
              'KERNEL_CONSTRUCTION_FILE_ROSTER')
    return {path: entries[path] for path in sorted(names)}


def external_pins(root, workload):
    if workload == 'link-frame':
        return {}
    pins = u.decode((root / 'federation/spec/source-lock.json').read_bytes())['inputs']
    life = u.decode((root / 'federation/spec/lifecycle-inputs.json').read_bytes())
    return {'T6R004': pins['T6R004'], 'T6R006': pins['T6R006'], 'supplementary': life['supplementary']}


def verify_inputs(inputs, pins):
    if pins:
        u.require(inputs is not None, 'PINNED_INPUT_DIRECTORY_REQUIRED')
    for name, pin in pins.items():
        filename = pin['filename']
        u.require(PurePosixPath(filename).name == u.safe_name(filename), 'CLOSURE_INPUT_NAME:' + name)
        found = file_identity(Path(inputs) / filename)
        u.require(found == {k: pin[k] for k in ('bytes', 'sha256')}, 'CLOSURE_INPUT_PIN:' + name)


def verify(distribution, profile, workload, inputs=None, *, inventory=False,
           expected_distribution_manifest_sha256=None):
    """No subprocesses. The portable root binds all selected content and declared host roles.

    The outer index is a control input. Only its verified selected entries enter the root,
    so unrelated history and packaging files need not be present in a reduced checkout.
    A separately obtained digest can optionally anchor the outer index at this entry point.
    """
    u.require(profile in PROFILES, 'CLOSURE_PROFILE')
    u.require(workload in WORKLOADS, 'CLOSURE_WORKLOAD')
    root = Path(distribution).resolve()
    for parent in ('federation', 'federation/spec', 'constituents'):
        directory = root / parent
        u.require(directory.is_dir() and not directory.is_symlink(), 'CLOSURE_DIRECTORY:' + parent)
    outer_index = root / 'SHA256SUMS'
    u.require(outer_index.is_file() and not outer_index.is_symlink(), 'CLOSURE_DISTRIBUTION_MANIFEST')
    outer = outer_index.read_bytes()
    if expected_distribution_manifest_sha256 is not None:
        u.require(u.digest(outer) == expected_distribution_manifest_sha256, 'CLOSURE_DISTRIBUTION_PIN')
    outer_pins = manifest_entries(outer)
    federation = manifest_entries(checked_bytes(root, FEDERATION_INDEX, outer_pins))
    contract = u.decode(checked_bytes(root, CONTRACT, outer_pins))
    locked = contract['inventory']
    provider_bytes = checked_bytes(root, PROVIDER_INDEX, outer_pins)
    providers = u.decode(provider_bytes)
    u.require(u.digest(provider_bytes) == locked['provider_index_sha256']
              and providers['groups'] == locked['provider_groups']
              and len(providers['files']) == locked['provider_file_count'], 'CLOSURE_PROVIDER_LOCK')
    entries = managed_inventory(root, outer_pins, federation, providers)
    roles = validate_source_roles(contract, entries, profile)
    pins = external_pins(root, workload)
    u.require(list(pins) == contract['workloads'][workload]['external_inputs'], 'CLOSURE_INPUT_ROSTER')
    verify_inputs(inputs, pins)
    gates = u.decode((root / roles['external_gates']).read_bytes())['gates']
    u.require(len(gates) == len({g['id'] for g in gates}) == 14
              and all(g['status'] == 'HELD' and g['discharge'] == 'EXTERNAL_ONLY' for g in gates),
              'CLOSURE_GATE_ROSTER')
    build_files = kernel_construction_files(root, entries, profile)
    host = contract['host_assumptions']
    receipt = {
        'schema': 'ucm02.t9.bootstrap-closure.v1',
        'edition': contract['edition'],
        'profile': profile,
        'workload': workload,
        'contract': entries[CONTRACT],
        'managed_inventory': {
            'files': len(entries),
            'bytes': sum(row['bytes'] for row in entries.values()),
            'content_root': u.digest(u.canonical(entries)),
            'federation_files': len(federation) + 1,
            'provider_files': len(providers['files']),
            'provider_groups': providers['groups'],
            'indices': {name: entries[name] for name in (FEDERATION_INDEX, PROVIDER_INDEX)},
            'control_input': 'SHA256SUMS',
            'outer_index_selected_entries_verified': True,
        },
        'kernel_construction_files': {
            'index': 'federation/spec/kernel-construction-files.json',
            'files': len(build_files),
            'bytes': sum(row['bytes'] for row in build_files.values()),
            'content_root': u.digest(u.canonical(build_files)),
        },
        'source_roles': roles,
        'external_inputs': pins,
        'environment_contract': {
            'shared': host['shared'],
            'profile': host[profile],
            'passive_replay': host['passive_replay'],
            'platform_identity': host['platform_identity'],
        },
        'external_holds': [g['id'] for g in gates],
        'authority_effect': 'NONE',
    }
    receipt['closure_root'] = u.digest(b'UCM02.T9.MANAGED.CLOSURE.V1\x00' + u.canonical(receipt))
    if inventory:
        receipt['file_inventory'] = entries
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--distribution', type=Path, default=HERE.parent)
    parser.add_argument('--profile', choices=PROFILES, required=True)
    parser.add_argument('--workload', choices=WORKLOADS, required=True)
    parser.add_argument('--inputs', type=Path)
    parser.add_argument('--inventory', action='store_true', help='include every managed path, length and digest')
    parser.add_argument('--expected-distribution-manifest-sha256', help='externally supplied exact SHA256SUMS digest')
    args = parser.parse_args()
    try:
        result = verify(args.distribution, args.profile, args.workload, args.inputs,
                        inventory=args.inventory,
                        expected_distribution_manifest_sha256=args.expected_distribution_manifest_sha256)
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print('HELD:', str(exc), file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == '__main__':
    sys.exit(main())
