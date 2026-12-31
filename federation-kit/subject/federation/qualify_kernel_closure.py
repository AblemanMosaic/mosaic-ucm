#!/usr/bin/env python3
"""Qualify the two kernel constructors with only their declared managed files."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import bootstrap_closure as closure
import ucm02 as u


# This harness runs in isolated Python with only its selected distribution subtree.
# Its audit hook observes parent Python opens and direct child launches. Child-of-child
# source consumption is covered by physically omitting all unlisted managed files.
RUNNER = """
import json, os, sys
from pathlib import Path
root = Path(sys.argv[1]).resolve()
profile = sys.argv[2]
build = Path(sys.argv[3])
opened = set()
children = []
def observe(event, args):
    if event == 'open' and type(args[0]) is str:
        path = Path(args[0]).absolute()
        if path.is_relative_to(root) and path.is_file():
            opened.add(path.relative_to(root).as_posix())
    if event == 'subprocess.Popen':
        children.append(Path(os.fsdecode(args[0])).name)
sys.addaudithook(observe)
sys.path.insert(0, str(root / 'federation'))
import kernel_reconstruction as k
import scheduler as s
import composition as c
sk, ck, receipt = k.reconstruct(root, profile, build if profile == 'native' else None)
sr = sk(s.MAGIC + s.words(0, 1, 0))
cr = ck(c.frame(3, 1413, 1412))
if s.decoded(sr) != (0,) or s.decoded(cr) != (4, 0, 0):
    raise ValueError('PROJECTED_PAIR_PROBE')
print(json.dumps({'reconstruction': receipt, 'observed_source_opens': sorted(opened),
                  'direct_child_commands': children, 'kernel_probes': {'scheduler': sr, 'composition': cr}}))
"""


def qualify(distribution, profile, scratch=None):
    verification = closure.verify(distribution, profile, 'link-frame', inventory=True)
    sources = closure.kernel_construction_files(distribution, verification['file_inventory'], profile)
    if scratch is not None:
        u.require(not scratch.resolve().is_relative_to(distribution), 'SCRATCH_OUTSIDE_DISTRIBUTION')
    with tempfile.TemporaryDirectory(prefix='ucm02-t9-construction-', dir=scratch) as tmp:
        temp = Path(tmp).resolve()
        u.require(not temp.is_relative_to(distribution), 'SCRATCH_OUTSIDE_DISTRIBUTION')
        root = temp / 'selected'
        for name, identity in sources.items():
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(distribution / name, target)
            u.require(closure.file_identity(target) == identity, 'PROJECTED_FILE_PIN:' + name)
        execution = subprocess.run([sys.executable, '-I', '-S', '-B', '-c', RUNNER,
                                    str(root), profile, str(temp / 'build')],
                                   cwd=temp, capture_output=True, timeout=480)
        u.require(execution.returncode == 0, 'CLOSURE_CONSTRUCTION:' + execution.stderr.decode(errors='replace')[-2000:])
        observed = u.decode(execution.stdout)
        u.require(set(observed['observed_source_opens']) <= set(sources), 'UNDECLARED_CONSTRUCTION_SOURCE')
        if profile == 'hosted':
            u.require(not observed['direct_child_commands'], 'HOSTED_CONSTRUCTION_LAUNCHED_PROCESS')
        else:
            u.require(observed['direct_child_commands'] ==
                      ['sh', 'sh', 'object.elf', 'link.elf', 'backend.elf',
                       'object.elf', 'link.elf', 'backend.elf', 'scheduler.elf', 'composition.elf'],
                      'NATIVE_CONSTRUCTION_COMMAND_ROSTER')
        u.require({p.relative_to(root).as_posix(): closure.file_identity(p)
                   for p in root.rglob('*') if p.is_file()} == sources, 'CONSTRUCTION_SOURCE_MUTATION')
    return {
        'schema': 'ucm02.t9.kernel-construction-qualification.v1', 'status': 'PASS',
        'profile': profile, 'system_python': list(sys.version_info[:3]), 'platform': sys.platform,
        'closure_root': verification['closure_root'],
        'source_inventory': sources, **verification['kernel_construction_files'],
        'reconstruction': observed['reconstruction'], 'kernel_probes': observed['kernel_probes'],
        'observed_source_opens': observed['observed_source_opens'],
        'direct_child_commands': observed['direct_child_commands'],
        'harness': 'One isolated Python qualification process, fresh sibling construction directory, exact source subset',
        'scope': 'Constructor and two bounded kernel probes. Excludes integrated federation planning, provider dispatch, host runtime and OS dependency minimization.',
        'authority_effect': 'NONE',
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--distribution', type=Path, default=HERE.parent)
    parser.add_argument('--profile', choices=closure.PROFILES, required=True)
    parser.add_argument('--scratch', type=Path, help='existing directory for disposable qualification subtrees')
    parser.add_argument('--authorize-fixture-execution', action='store_true', required=True)
    args = parser.parse_args()
    try:
        result = qualify(args.distribution.resolve(), args.profile, args.scratch)
    except (ValueError, OSError, KeyError, TypeError, subprocess.TimeoutExpired) as exc:
        print('HELD:', str(exc), file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == '__main__':
    sys.exit(main())
