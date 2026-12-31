#!/usr/bin/env python3
"""Qualify both Turn 9 bootstrap profiles on an authorized Linux x86-64 fixture host."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
PROFILES = ('hosted', 'native')
CASES = {'below': ('link-frame', 1412), 'at': ('link-frame', 1413),
         'lifecycle': ('recorded-lifecycle', None)}
AUTH = '--authorize-fixture-execution'


def check(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_bytes())


def write(path, body):
    path.write_text(json.dumps(body, indent=2, sort_keys=True) + '\n', encoding='utf-8')


def identity(path):
    data = path.read_bytes()
    return {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}


def checkout(distribution, destination):
    """Materialize only the files the federation and donor verifiers require."""
    fed = distribution / 'federation'
    pins = read(fed / 'spec/hosted-source-pins.json')
    names = {'SHA256SUMS', 'federation/SOURCE-SHA256SUMS', *pins['files']}
    for line in (fed / 'SOURCE-SHA256SUMS').read_text(encoding='ascii').splitlines():
        _, name = line.split('  ', 1)
        names.add('federation/' + name)
    for name in sorted(names):
        source = distribution / name
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    return len(names)


def qualify(inputs, out):
    distribution = ROOT.parent
    check(platform.system() == 'Linux' and platform.machine() == 'x86_64', 'Linux x86-64 required')
    check(not out.is_relative_to(distribution) and not distribution.is_relative_to(out),
          'Use a new qualification directory outside the distribution')
    check(not out.is_relative_to(inputs) and not inputs.is_relative_to(out), 'Keep inputs separate')
    out.mkdir(parents=True, exist_ok=False)
    logs = out / 'commands'
    logs.mkdir()
    contract = read(ROOT / 'spec/federation-bootstrap-closure.json')
    tools = contract['host_assumptions']['native']['external_commands']
    gates = [g['id'] for g in read(ROOT / 'spec/release-gates.json')['gates']]
    check(len(set(gates)) == 14, 'Expected the 14 distinct inherited acceptance gates')
    report = {'schema': 'ucm02.t9.bootstrap-qualification.v1', 'standing': 'INFORMATION_ONLY',
              'authority_effect': 'NONE', 'python': sys.version, 'system': platform.system(),
              'release': platform.release(), 'machine': platform.machine(), 'path_tools': tools,
              'process_flags': ['-I', '-S', '-B'], 'profiles': {}, 'cases': {}}
    with tempfile.TemporaryDirectory(prefix='bootstrap-', dir=out) as scratch:
        scratch = Path(scratch)
        sources = [scratch / 'checkout-a', scratch / 'checkout-b']
        checkouts = [checkout(distribution, target) for target in sources]
        check(checkouts[0] == checkouts[1], 'Managed checkout counts differ')
        report['staged_files_per_checkout'] = checkouts[0]
        toolpath = scratch / 'native-tools'
        toolpath.mkdir()
        for name in tools:
            resolved = shutil.which(name)
            check(resolved is not None, 'Missing native bootstrap command: ' + name)
            (toolpath / name).symlink_to(resolved)
        empty = scratch / 'empty-path'
        empty.mkdir()

        def invoke(label, replica, args, native=False):
            env = {'PATH': str(toolpath if native else empty), 'LC_ALL': 'C',
                   'TMPDIR': str(scratch)}
            argv = [sys.executable, '-I', '-S', '-B',
                    str(sources[replica] / 'federation/federation_bootstrap.py'),
                    *map(str, args)]
            with (logs / (label + '.json')).open('wb') as stdout, \
                 (logs / (label + '.stderr')).open('wb') as stderr:
                proc = subprocess.run(argv, cwd=scratch, env=env, stdout=stdout,
                                      stderr=stderr, timeout=1800)
            print(label, proc.returncode, flush=True)
            check(proc.returncode == 0, 'Inspect commands/' + label + '.stderr')
            return read(logs / (label + '.json'))

        builds = {(profile, i): scratch / f'{profile}-{i}' for profile in PROFILES for i in range(2)}

        def reconstruct(profile):
            receipts = []
            inventories = []
            for i in range(2):
                build = builds[profile, i]
                invoke(f'{profile}-reconstruct-{i}', i,
                       ['reconstruct', '--profile', profile, '--build', build, AUTH],
                       native=(profile == 'native'))
                inventories.append({p.relative_to(build).as_posix(): identity(p)
                                    for p in sorted(build.rglob('*')) if p.is_file()})
                receipts.append(build / 'reconstruction.json')
                shutil.copyfile(receipts[-1], out / f'{profile}-reconstruction-{i}.json')
            check(receipts[0].read_bytes() == receipts[1].read_bytes(), profile + ' clean rebuild differs')
            check(inventories[0] == inventories[1], profile + ' build files differ')
            write(out / (profile + '-build-inventory.json'), inventories[0])
            return profile, {'identical_build_files': len(inventories[0]),
                             'byte_identical_reconstruction_receipts': True,
                             'receipt': identity(receipts[0])}

        with ThreadPoolExecutor(max_workers=2) as pool:
            report['profiles'] = dict(pool.map(reconstruct, PROFILES))
        hr = read(out / 'hosted-reconstruction-0.json')
        nr = read(out / 'native-reconstruction-0.json')
        check(hr['pair_root'] == nr['pair_root'], 'Cross-profile kernel pair differs')
        report['pair_root'] = hr['pair_root']

        def run_profile(profile):
            i = PROFILES.index(profile)
            for label, (workload, limit) in CASES.items():
                case = out / f'{profile}-{label}'
                extra = ['--inputs', inputs] if limit is None else ['--ceiling', limit]
                build_arg = ['--build', builds[profile, i]]
                invoke(f'{profile}-{label}-run', i, ['run', '--profile', profile, '--workload',
                       workload, '--out', case, *extra, *build_arg, AUTH], native=(profile == 'native'))
                ev = read(case / 'occurrence.json')
                check(ev['status'] == 'MATCHED_WITH_EXTERNAL_HOLDS' and ev['external_holds'] == gates and
                      ev['authority_effect'] == 'NONE' and ev['live_effect_grants'] == 0 and
                      ev['obligations_discharged'] == 0, 'Unexpected standing for ' + str(case))
                rows = {row['id']: row for row in ev['rows']}
                if workload == 'link-frame':
                    target = rows['link/frame']['value']
                    check(target['resource_decision'] == ('REFUSED' if limit == 1412 else 'SATISFIED')
                          and target['hosted_dispatches'] == int(limit == 1413), 'Linker ceiling boundary')
                else:
                    counts = Counter(row['status'] for row in ev['rows'])
                    check(counts == {'MATCHED': 34, 'HELD': 1, 'DEPENDENCY_HELD': 1}, 'Lifecycle dispositions')
                    check(rows['authority/current-use']['status'] == 'HELD' and
                          rows['activation/live']['status'] == 'DEPENDENCY_HELD', 'External authority route')
                    check(rows['governance/recorded-r004']['value']['retained_in_doubt'] == 1 and
                          rows['governance/recorded-r004']['value']['recovery_effect_reexecutions'] == 0,
                          'R004 historical hold')
                    check(sum(row['operation'] == 'charge' for row in
                              read(case / 'composition-trace.json')) == 88, 'Lifecycle ledger coverage')

        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(run_profile, PROFILES))
        for label, (workload, limit) in CASES.items():
            left, right = (out / f'{profile}-{label}' for profile in PROFILES)
            extra = ['--inputs', inputs] if limit is None else []
            result = invoke(label + '-compare', 0, ['compare', '--left', left, '--right', right, *extra])
            check(result['status'] == 'CROSS_PROFILE_MATCH' and result['passive_replays'] == 2 and
                  result['archived_executables_launched'] == 0, 'Expected two passive replays')
            traces = {}
            for name in ('plan.json', 'trace.json', 'composition-trace.json'):
                check((left / name).read_bytes() == (right / name).read_bytes(), 'Different ' + name)
                traces[name] = identity(left / name)
            report['cases'][label] = {'workload': workload, 'ceiling': limit,
                                      'comparison': result, 'identical_files': traces}
    report['status'] = 'PASS'
    write(out / 'qualification.json', report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inputs', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument(AUTH, action='store_true', required=True)
    args = parser.parse_args()
    qualify(args.inputs.resolve(), args.out.resolve())
    print('PASS: two clean constructions per profile, six occurrences and three passive comparisons.')


if __name__ == '__main__':
    main()
