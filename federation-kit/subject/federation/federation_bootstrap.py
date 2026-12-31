#!/usr/bin/env python3
"""Reconstruct, run, and passively review the Turn 9 federation bootstrap."""
import argparse
import json
import os
import subprocess
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True

import bootstrap as hosted
import bootstrap_closure as closure
import composition_federation as composition
import kernel_reconstruction as reconstruction
import lifecycle
import native_federation as scheduling
import orchestrate
import ucm02 as u
import workloads
import cco_provider

DISCOVERY = u.spec('federation-bootstrap-abi.json')
EDITION = DISCOVERY['edition']
SCHEDULER = {name: details['scheduler'] for name, details in DISCOVERY['profiles'].items()}
WORKLOADS = tuple(DISCOVERY['workloads'])
RECORD_FILES = set(DISCOVERY['record']['files'])


def distribution_root(value):
    """The imported integration modules and measured sources must be co-located."""
    root = value.resolve()
    u.require(root == ROOT.parent, 'RUN_ENTRY_POINT_FROM_SELECTED_DISTRIBUTION')
    return root


def external_directory(value, distribution, label):
    path = value.resolve()
    u.require(not path.is_relative_to(distribution) and not distribution.is_relative_to(path),
              label + '_OUTSIDE_SEALED_DISTRIBUTION')
    return path


def separate(first, second):
    return not (first.is_relative_to(second) or second.is_relative_to(first))


def profile_binding(profile, pair, dependencies):
    return {
        'bootstrap_edition': EDITION,
        'kernel_profile': profile,
        'scheduler': SCHEDULER[profile],
        'composition_profile': SCHEDULER[profile],
        'provider_realization': 'HOSTED',
        'provider_input_ledger': 'HOSTED_HLIR',
        'pair_root': pair['pair_root'],
        'reconstruction_identity': u.identity(u.canonical(pair)),
        'closure_root': dependencies['closure_root'],
    }


def check_start(start, plan, pair, dependencies):
    workloads.validate_start(start, plan)
    profile = pair['profile']
    u.require(profile in SCHEDULER and dependencies['profile'] == profile and
              dependencies['workload'] == plan['workload'], 'BOOTSTRAP_PROFILE_OR_WORKLOAD')
    expected = {**profile_binding(profile, pair, dependencies), **hosted.BOUND}
    u.require(all(orchestrate.exact(start.get(k), v) for k, v in expected.items()),
              'START_RECONSTRUCTION_OR_CLOSURE_BINDING')
    u.require(set(start) == set(expected) | set(hosted.BOUND) | {
        'schema', 'run_id', 'plan_root', 'started_utc', 'host', 'execution_scope'
    }, 'START_FIELD_INVENTORY')
    u.require(set(start['host']) == {'system', 'machine'} and
              all(type(v) is str for v in start['host'].values()), 'START_HOST_DESCRIPTOR')
    if profile == 'native':
        u.require(start['host'] == {'system': 'Linux', 'machine': 'x86_64'},
                  'NATIVE_START_TARGET')


def occurrence(plan, start, rows, scheduler_trace, composition_trace, pair, dependencies, audit):
    check_start(start, plan, pair, dependencies)
    body = composition.occurrence(
        plan, start, rows, scheduler_trace, composition_trace,
        pair['kernels']['scheduler'], pair['kernels']['composition'], audit,
    )
    del body['occurrence_root']
    body.update(
        schema='ucm02.federation.bootstrap.occurrence.v1', edition=EDITION,
        kernel_pair_root=pair['pair_root'], closure_root=dependencies['closure_root'],
        reconstruction_identity=u.identity(u.canonical(pair)),
    )
    return {**body, 'occurrence_root': orchestrate.root('UCM02.T9.OCCURRENCE.V1', body)}


def summary(event, scheduler_trace, composition_trace):
    return {
        **composition.summary(event, scheduler_trace, composition_trace),
        'edition': EDITION, 'profile': event['start']['kernel_profile'],
        'pair_root': event['kernel_pair_root'], 'closure_root': event['closure_root'],
        'scheduler_trace_root': event['trace_root'],
        'composition_trace_root': event['composition_trace_root'],
    }


def reconstruct(args):
    distribution = distribution_root(args.distribution)
    build = external_directory(args.build, distribution, 'BUILD')
    u.require(not build.exists(), 'FRESH_BUILD_DIRECTORY_REQUIRED')
    if args.profile == 'native':
        u.require(args.authorize_fixture_execution, 'EXPLICIT_FIXTURE_AUTHORIZATION_REQUIRED')
    else:
        hosted.FENCE.install()
    # The link-frame bootstrap inventory requires no external lifecycle archives.
    dependencies = closure.verify(distribution, args.profile, 'link-frame')
    _, _, pair = reconstruction.reconstruct(distribution, args.profile, build)
    return {
        'edition': EDITION, 'status': 'RECONSTRUCTED', 'profile': args.profile,
        'pair_root': pair['pair_root'], 'closure_root': dependencies['closure_root'],
        'receipt': 'reconstruction.json', **hosted.BOUND,
    }


def run(args):
    u.require(args.authorize_fixture_execution, 'EXPLICIT_FIXTURE_AUTHORIZATION_REQUIRED')
    distribution = distribution_root(args.distribution)
    out = external_directory(args.out, distribution, 'OUTPUT')
    u.require(not out.exists(), 'FRESH_OUTPUT_DIRECTORY_REQUIRED')
    build = external_directory(args.build, distribution, 'BUILD') if args.build else None
    u.require(build is None or separate(out, build), 'BUILD_OUTPUT_OVERLAP')
    if args.inputs is not None:
        inputs = args.inputs.resolve()
        u.require(separate(out, inputs) and (build is None or separate(build, inputs)),
                  'INPUT_SCRATCH_OVERLAP')
    profile = args.profile
    u.require(profile == 'hosted' or build is not None, 'NATIVE_BUILD_DIRECTORY_REQUIRED')
    if profile == 'hosted':
        hosted.FENCE.install()
    dependencies = closure.verify(distribution, profile, args.workload, args.inputs)
    ctx, plan = scheduling.ctx_plan(distribution, args.inputs, args.workload, args.ceiling)

    if profile == 'hosted':
        ctx.prepare()
        sk, ck, pair = reconstruction.reconstruct(distribution, profile)
        if build is not None:
            raw = (build / 'reconstruction.json').read_bytes()
            u.require(raw == u.canonical(pair), 'HOSTED_RECONSTRUCTION_BINDING')
    elif build.exists():
        sk, ck, pair = reconstruction.load_pair(distribution, build)
    else:
        sk, ck, pair = reconstruction.reconstruct(distribution, profile, build)

    start = {**workloads.start_record(plan), **profile_binding(profile, pair, dependencies)}
    check_start(start, plan, pair, dependencies)
    # Publish only a complete sealed occurrence. A failed attempt leaves OUT free for retry.
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.ucm-bootstrap-', dir=out.parent) as work:
        staged = Path(work) / 'record'
        staged.mkdir()
        for name, value in [('plan.json', plan), ('start.json', start),
                            ('closure.json', dependencies), ('reconstruction.json', pair)]:
            workloads.write(staged / name, value)
        if profile == 'native':
            proxy = scheduling.Proxy(distribution, args.inputs, staged, composition.__file__)
            try:
                rows, st, ct = composition.compose(plan, start, sk, ck, proxy.execute, staged)
                audit = proxy.finish()
            finally:
                proxy.close()
        else:
            before = len(hosted.FENCE.denied)
            dispatcher = composition.GuardedDispatcher(ctx, start['run_id'])
            rows, st, ct = composition.compose(plan, start, sk, ck, dispatcher.execute, staged)
            audit = scheduling.provider_audit(before)
        event = occurrence(plan, start, rows, st, ct, pair, dependencies, audit)
        for name, value in [('trace.json', st), ('composition-trace.json', ct),
                            ('occurrence.json', event)]:
            workloads.write(staged / name, value)
        lifecycle.seal(staged)
        u.require(not out.exists(), 'FRESH_OUTPUT_DIRECTORY_REQUIRED')
        os.rename(staged, out)
    return summary(event, st, ct)


def read_record(directory):
    u.require(directory.is_dir() and not directory.is_symlink(), 'EVIDENCE_DIRECTORY')
    files = lifecycle.exactfiles(directory)
    u.require(set(files) == RECORD_FILES, 'EVIDENCE_INVENTORY')
    u.verify_manifest(files)
    record = {name: u.decode(raw) for name, raw in files.items() if name.endswith('.json')}
    u.require(all(u.canonical(value) == files[name] for name, value in record.items()),
              'NONCANONICAL_EVIDENCE')
    return record


def replay_context(distribution, inputs, plan):
    workload = plan['workload']
    u.require(workload in WORKLOADS, 'UNKNOWN_WORKLOAD')
    ctx = hosted.Hosted(distribution, inputs, workload)
    projected = ctx.plan(plan['parameters'], hosted.HOST_CAPS)
    u.require(orchestrate.exact(projected, plan), 'PLAN_RECONSTRUCTION')
    ctx.prepare()
    return ctx


def replay(distribution, directory, record, dependencies, ctx):
    # Use fresh interpreter objects for each occurrence, even when comparing two
    # occurrences of the same plan. The original provider row binds its own UUID.
    plan, start, pair = (record[n] for n in ('plan.json', 'start.json', 'reconstruction.json'))
    u.require(orchestrate.exact(dependencies, record['closure.json']), 'DEPENDENCY_RECONSTRUCTION')
    reconstruction.check_receipt(distribution, pair)
    check_start(start, plan, pair, dependencies)
    before = len(hosted.FENCE.denied)
    sk, ck, checked = reconstruction.reconstruct(distribution, 'hosted')
    u.require(pair['pair_root'] == checked['pair_root'], 'REPLAY_KERNEL_PAIR')
    dispatch = composition.GuardedDispatcher(ctx, start['run_id'])
    rows, st, ct = composition.compose(plan, start, sk, ck, dispatch.execute, directory, quiet=True)
    event = occurrence(plan, start, rows, st, ct, pair, dependencies, scheduling.provider_audit(before))
    for name, rebuilt in [('trace.json', st), ('composition-trace.json', ct), ('occurrence.json', event)]:
        u.require(orchestrate.exact(rebuilt, record[name]), 'EXACT_BOOTSTRAP_REPLAY:' + name)
    return {**summary(event, st, ct), 'passive_replay': True, 'archived_executables_launched': 0}


def check_dependencies(distribution, inputs, record):
    return closure.verify(distribution, record['start.json']['kernel_profile'],
                          record['plan.json']['workload'], inputs)


def verify(args):
    distribution = distribution_root(args.distribution)
    hosted.FENCE.install()
    record = read_record(args.out)
    dependencies = check_dependencies(distribution, args.inputs, record)
    ctx = replay_context(distribution, args.inputs, record['plan.json'])
    return replay(distribution, args.out, record, dependencies, ctx)


def compare(args):
    distribution = distribution_root(args.distribution)
    hosted.FENCE.install()
    left, right = read_record(args.left), read_record(args.right)
    starts = [r['start.json'] for r in (left, right)]
    u.require({s['kernel_profile'] for s in starts} == set(SCHEDULER), 'TWO_DISTINCT_PROFILES_REQUIRED')
    u.require(starts[0]['run_id'] != starts[1]['run_id'], 'DISTINCT_OCCURRENCES_REQUIRED')
    u.require(orchestrate.exact(left['plan.json'], right['plan.json']), 'COMPARISON_PLAN_MISMATCH')
    dependencies = [check_dependencies(distribution, args.inputs, r) for r in (left, right)]
    ctx = replay_context(distribution, args.inputs, left['plan.json'])
    results = [replay(distribution, path, record, dep, ctx)
               for path, record, dep in zip((args.left, args.right), (left, right), dependencies)]
    u.require(all(result['status'] == 'MATCHED_WITH_EXTERNAL_HOLDS' for result in results),
              'COMPARISON_WORKLOAD_HELD')
    u.require(results[0]['pair_root'] == results[1]['pair_root'], 'COMPARISON_KERNEL_PAIR_MISMATCH')
    for name in ('trace.json', 'composition-trace.json'):
        u.require(orchestrate.exact(left[name], right[name]), 'COMPARISON_TRACE_MISMATCH:' + name)
    u.require(orchestrate.exact(scheduling.semantic(left['occurrence.json']['rows']),
                                scheduling.semantic(right['occurrence.json']['rows'])),
              'COMPARISON_PROVIDER_OUTCOME_MISMATCH')
    return {
        'edition': EDITION, 'status': 'CROSS_PROFILE_MATCH',
        'workload': left['plan.json']['workload'], 'plan_root': left['plan.json']['plan_root'],
        'pair_root': results[0]['pair_root'], 'passive_replays': len(results),
        'archived_executables_launched': 0,
        'occurrence_roots': {result['profile']: result['occurrence_root'] for result in results},
        'byte_identical': {name: u.identity(u.canonical(left[name])) for name in
                           ('trace.json', 'composition-trace.json')},
        'external_holds': left['occurrence.json']['external_holds'], **hosted.BOUND,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    discover = commands.add_parser('discover')
    discover.add_argument('--distribution', type=Path, default=ROOT.parent)
    for operation in ('closure', 'reconstruct', 'run', 'verify', 'compare'):
        cmd = commands.add_parser(operation)
        cmd.add_argument('--distribution', type=Path, default=ROOT.parent)
        if operation != 'reconstruct':
            cmd.add_argument('--inputs', type=Path, help='directory containing the three pinned lifecycle archives')
        if operation in ('closure', 'reconstruct', 'run'):
            cmd.add_argument('--profile', choices=tuple(SCHEDULER), required=True)
        if operation == 'closure':
            cmd.add_argument('--inventory', action='store_true')
            cmd.add_argument('--expected-distribution-manifest-sha256')
        if operation in ('closure', 'run'):
            cmd.add_argument('--workload', choices=WORKLOADS, required=True)
        if operation in ('reconstruct', 'run'):
            cmd.add_argument('--build', type=Path, required=operation == 'reconstruct')
            cmd.add_argument('--authorize-fixture-execution', action='store_true')
        if operation in ('run', 'verify'):
            cmd.add_argument('--out', type=Path, required=True)
        if operation == 'run':
            cmd.add_argument('--ceiling', type=int, default=1413)
        if operation == 'compare':
            cmd.add_argument('--left', type=Path, required=True)
            cmd.add_argument('--right', type=Path, required=True)

    args = parser.parse_args(argv)
    if args.command == 'discover':
        result = {**DISCOVERY, 'provider_registry': cco_provider.registry(),
                  'providers': {'CCO': cco_provider.discover(distribution_root(args.distribution))}}
    elif args.command == 'closure':
        result = closure.verify(distribution_root(args.distribution), args.profile, args.workload, args.inputs,
                                inventory=args.inventory,
                                expected_distribution_manifest_sha256=args.expected_distribution_manifest_sha256)
    else:
        result = {'reconstruct': reconstruct, 'run': run, 'verify': verify, 'compare': compare}[args.command](args)
    print(json.dumps(result, indent=2, sort_keys=True))
    return int(result.get('status') == 'HELD_WORKLOAD')


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (ValueError, OSError, KeyError, IndexError, TypeError, ImportError, RuntimeError, subprocess.SubprocessError) as exc:
        print('HELD:', str(exc), file=sys.stderr)
        sys.exit(2)
