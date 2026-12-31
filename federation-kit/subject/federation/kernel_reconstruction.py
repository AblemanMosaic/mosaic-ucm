"""Construct the two fixed federation kernels from the current distribution.

The public bootstrap CLI verifies the release closure and the caller's fixture
authorization before calling this module. All build directories are trusted
local scratch. Only the last file, reconstruction.json, marks a completed build.
"""
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

import composition
import orchestrate
import scheduler
import ucm02 as u

EDITION = 'UCM02.T9.R001'
KERNELS = {'scheduler': scheduler, 'composition': composition}
STAGES = ('object', 'link', 'backend')
PIN_FILE = 'bootstrap-kernel-pins.json'


def _prepare(distribution):
    distribution = Path(distribution).resolve(strict=True)
    u.require(distribution == u.ROOT.parent, 'BOOTSTRAP_DISTRIBUTION_MUST_OWN_LOADED_FEDERATION')
    mcct = distribution / 'constituents' / 'MCCT'
    for name, module in sys.modules.copy().items():
        if name.startswith('mcct_'):
            origin = getattr(module, '__file__', None)
            u.require(origin and Path(origin).resolve().is_relative_to(mcct), 'FOREIGN_MCCT_MODULE:' + name)
    if str(mcct) not in sys.path:
        sys.path.insert(0, str(mcct))
    sys.setrecursionlimit(max(10000, sys.getrecursionlimit()))
    return mcct


def _sources(pins):
    kernels = {}
    subjects = {}
    for name, module in KERNELS.items():
        pin = pins['kernels'][name]
        source = u.identity(module.SOURCE.read_bytes())
        u.require(source == pin['source'] and orchestrate.exact(module.CONFIG, pin['config']),
                  'BOOTSTRAP_KERNEL_SOURCE_OR_CONFIG:' + name)
        kernel = module.Interpreted()
        u.require(kernel.image['image_root'] == pin['image_root'], 'BOOTSTRAP_CHECKED_IMAGE:' + name)
        kernels[name] = kernel
        subjects[name] = {'source': source, 'config': module.CONFIG, 'image_root': kernel.image['image_root']}
    return kernels, subjects


def _native_host():
    u.require(sys.platform == 'linux' and platform.machine() == 'x86_64', 'NATIVE_LINUX_X86_64_REQUIRED')


def _scratch(distribution, build_dir):
    path = Path(build_dir).resolve()
    u.require(not path.is_relative_to(Path(distribution).resolve()), 'BUILD_OUTSIDE_SEALED_DISTRIBUTION_REQUIRED')
    path.mkdir(parents=True, exist_ok=False)
    return path


def _executable(path, data):
    path.write_bytes(data)
    path.chmod(0o755)


def _seeds(pins, out=None):
    """The pinned direct Python emitter constructs the initial executables.

    Using the R5 explicit source sets restricts reads to the ten compiler
    modules. Neither archived stage executables nor a C toolchain are needed.
    """
    from mcct_boot4r5 import seed
    from mcct_general2 import frontend
    from mcct_general3 import direct

    seeds = {}
    if out is not None:
        out.mkdir()
    for stage in STAGES:
        source, config = seed.source_set(stage)
        image = frontend.link([frontend.compile_module(raw) for raw in source], config)
        data = direct.build(image)[0]
        seeds[stage] = u.identity(data)
        u.require(seeds[stage] == pins['seed'][stage], 'BOOTSTRAP_SEED_IDENTITY:' + stage)
        if out is not None:
            _executable(out / (stage + '.elf'), data)
    return seeds


def _generation(mcct, initial, out, expected):
    args = ['sh', str(mcct / 'tools/hlir-native-rebuild.sh'), '--authorize-fixture-execution',
            str(initial), str(out)]
    try:
        result = subprocess.run(args, cwd=mcct, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=180)
    except subprocess.TimeoutExpired as exc:
        raise ValueError('COMPILER_REBUILD_TIMEOUT:' + out.name) from exc
    u.require(result.returncode == 0, 'COMPILER_REBUILD_HELD:' + result.stderr.decode(errors='replace')[-500:])
    stages = {stage: u.identity((out / (stage + '.elf')).read_bytes()) for stage in STAGES}
    u.require(stages == expected, 'COMPILER_GENERATION_IDENTITY:' + out.name)
    return stages


def _native_artifacts(mcct, pins, subjects, out):
    from mcct_boot4r5 import campaign

    fixed = u.decode((mcct / 'spec/maturity4r5-abi.json').read_bytes())['expected_fixed_points']
    u.require(fixed == pins['generation'], 'COMPILER_FIXED_POINT_PINS')
    seeds = _seeds(pins, out / 'seed' if out else None)
    first = second = fixed
    if out is not None:
        first = _generation(mcct, out / 'seed', out / 'generation-1', fixed)
        second = _generation(mcct, out / 'generation-1', out / 'generation-2', first)
        (out / 'kernels').mkdir()

    for name, module in KERNELS.items():
        source = [module.SOURCE.read_bytes()]
        expected, _ = campaign.expect(source, module.CONFIG)
        objects, frame, linked, req, elf, _ = expected
        stages = {k: u.identity(v) for k, v in (
            ('object', objects[0]), ('link_frame', frame), ('linked', linked),
            ('backend_request', req), ('elf', elf))}
        u.require(stages == pins['kernels'][name]['stages'], 'BOOTSTRAP_KERNEL_STAGE_PINS:' + name)
        if out is not None:
            # compile_actual only forwards actual output and checks object, link
            # frame, linked bytes, backend request and ELF against the projections.
            observed = campaign.compile_actual(out / 'generation-2', source, module.CONFIG, expected)
            _executable(out / 'kernels' / (name + '.elf'), observed)
        subjects[name]['stages'] = stages
    return {'seed': seeds, 'generation': first, 'second_generation': second}


def _pair(distribution, profile, out=None):
    u.require(profile in ('hosted', 'native'), 'UNKNOWN_BOOTSTRAP_PROFILE')
    pins = u.spec(PIN_FILE)
    mcct = _prepare(distribution)
    kernels, subjects = _sources(pins)
    pair_root = orchestrate.root('UCM02.T9.KERNEL.PAIR.V1', subjects)
    compiler = _native_artifacts(mcct, pins, subjects, out) if profile == 'native' else None
    receipt = {
        'schema': 'ucm02.kernel-pair.reconstruction.v1', 'edition': EDITION,
        'profile': profile, 'pair_root': pair_root, 'kernels': subjects, 'compiler': compiler,
        **orchestrate.BOUND,
    }
    if profile == 'native' and out is not None:
        kernels = {n: m.Native(out / 'kernels' / (n + '.elf')) for n, m in KERNELS.items()}
    return kernels['scheduler'], kernels['composition'], receipt


def reconstruct(distribution, profile, build_dir=None):
    """Return (scheduler, composition, receipt). No host fallback."""
    u.require(profile in ('hosted', 'native'), 'UNKNOWN_BOOTSTRAP_PROFILE')
    if profile == 'native':
        _native_host()
        u.require(build_dir is not None, 'NATIVE_BUILD_DIRECTORY_REQUIRED')
    out = _scratch(distribution, build_dir) if build_dir is not None else None
    try:
        sk, ck, receipt = _pair(distribution, profile, out)
        if out is not None:
            pending = out / 'reconstruction.json.partial'
            pending.write_bytes(u.canonical(receipt))
            os.replace(pending, out / 'reconstruction.json')
    except BaseException:
        # _scratch acquired this directory exclusively. A failed invocation
        # must not leave a later same-path run mistaking it for a cached pair.
        if out is not None:
            shutil.rmtree(out)
        raise
    return sk, ck, receipt


def check_receipt(distribution, receipt):
    """Compare all fields to source-derived expectations without starting a process.

    For a native receipt, the recorded occurrence of the two shell rebuilds
    remains an active-run claim. Passive replay derives the expected bytes.
    """
    u.require(type(receipt) is dict, 'INVALID_KERNEL_PAIR_RECEIPT')
    _, _, reference = _pair(distribution, receipt.get('profile'))
    u.require(orchestrate.exact(reference, receipt), 'KERNEL_PAIR_RECEIPT_MISMATCH')


def load_pair(distribution, build_dir):
    """Load the two identity-checked runtime ELFs from a completed native build."""
    _native_host()
    build_dir = Path(build_dir).resolve(strict=True)
    u.require(not build_dir.is_relative_to(Path(distribution).resolve()), 'BUILD_OUTSIDE_SEALED_DISTRIBUTION_REQUIRED')
    receipt_file = build_dir / 'reconstruction.json'
    u.require(receipt_file.is_file() and not receipt_file.is_symlink(), 'NATIVE_RECEIPT_REQUIRED')
    receipt = u.decode(receipt_file.read_bytes())
    u.require(receipt.get('profile') == 'native', 'NATIVE_PAIR_REQUIRED')
    check_receipt(distribution, receipt)
    kernel_dir = build_dir / 'kernels'
    u.require(not kernel_dir.is_symlink() and kernel_dir.is_dir(), 'NATIVE_KERNEL_DIRECTORY_REQUIRED')
    kernels = {}
    for name, module in KERNELS.items():
        path = kernel_dir / (name + '.elf')
        u.require(path.is_file() and not path.is_symlink() and os.access(path, os.X_OK),
                  'EXECUTABLE_KERNEL_REQUIRED:' + name)
        u.require(u.identity(path.read_bytes()) == receipt['kernels'][name]['stages']['elf'],
                  'NATIVE_KERNEL_BYTES:' + name)
        kernels[name] = module.Native(path)
    return kernels['scheduler'], kernels['composition'], receipt
