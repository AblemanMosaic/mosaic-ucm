"""Measure the Hosted offer and exercise the non-dispatching lifecycle."""
import copy
import json
from pathlib import Path
import payload as r
from lifecycle import plan, project
from offer_reader import parse

def test():
    B = Path(__file__).resolve().parent
    raw = (B / 'offer.json').read_bytes()
    if r.sha(raw) != '9f64b3869b17f35dfaf629beef8c7ebea54c315679339fb9cbc62ca02f006f23':
        raise ValueError('OFFER_DRIFT')
    offer = parse(raw)
    data = {}
    for role, pin in offer['artifacts'].items():
        member, = (B / role).iterdir()
        data[role] = member.read_bytes()
        if r.sha(data[role]) != pin:
            raise ValueError('ROLE_DRIFT.' + role)
    r.payload(data)
    obs = dict(offer=offer, offer_sha256=r.sha(raw), receipt='BYTES_MATCH', revision=r.sha(raw))
    for k in ['product', 'icon', 'glyphs', 'archive']:
        try:
            r.payload({**data, k: data[k][:-1]})
        except Exception:
            pass
        else:
            raise AssertionError(k)
    ctx = dict(request_id='fixture-open-1', actor='fixture', workspace='offline', deployment='demo', session='demo', generation='g1', profile_id='scratch', handler_sha256='a' * 64, limits=dict(processes=1, memory_bytes=134217728, cpu_ms=10000, wall_ms=60000, disk_bytes=1048576, instances=1), dependencies={k: 'fixture' for k in obs['offer']['dependencies']}, rollback='unselected', jurisdiction='fixture')
    p = plan(obs, ctx)
    inst = {k: p[k] for k in ('workspace', 'application', 'generation', 'deployment', 'session', 'profile_id')}
    inst.update(pid=123, created=444, image=r.HASH)
    window = dict(instance=inst, hwnd=55, hwnd_owner_verified=True, descriptor_current=True, descriptor=dict(application_id='mosaic.calculator', instance=dict(pid=123, created=444, hwnd=55), session='demo', generation='g1', revision=2))

    def row(kind, **kw):
        return dict(request_id=p['request_id'], intent=p['intent'], event_id=kind, kind=kind, **kw)
    pending = row('PENDING')
    approved = row('ADMITTED', decision_ref='fixture')
    claimed = row('CLAIMED', decision_ref='fixture', reservation_ref='demo')
    start = row('STARTED', instance=inst)
    end = row('EXITED', instance=inst, receipt='terminal')
    running = [pending, approved, claimed, start]
    checks = {}

    def case(key, expect, events, w=None, request=p):
        result = project(request, json.loads(json.dumps(events)), w)
        assert result['status'] == expect and result['dispatches'] == 0, (key, result)
        checks[key] = result['status']
    case('pending', 'PENDING_PERSON_APPROVAL', [pending])
    for k in ['DENIED', 'EXPIRED', 'REVOKED']:
        case(k, k, [pending, row(k)])
    case('approval_alone', 'ADMITTED', running[:2], window)
    case('lost_response', 'UNCERTAIN', running[:3])
    case('missing_observation', 'UNCERTAIN', running)
    case('process', 'PROCESS_ONLY', running, dict(window, hwnd_owner_verified=False))
    case('stale_descriptor', 'WINDOW_OBSERVED', running, dict(window, descriptor_current=False))
    case('reused_pid', 'HELD', running, dict(window, instance=dict(inst, created=445)))
    case('duplicate', 'WINDOW_AND_DESCRIPTOR_OBSERVED', running + [start], window)
    case('changed_intent', 'HELD', running, window, plan(obs, dict(ctx, actor='other')))
    case('after_exit', 'EXITED', running + [end], window)
    case('failed', 'FAILED', running[:3] + [row('FAILED', receipt='demo', no_remaining_process=True)])
    case('duplicate_failure', 'FAILED', running[:3] + [row('FAILED', receipt='demo', no_remaining_process=True)] * 2)
    case('changed_terminal', 'HELD', running + [end, dict(end, receipt='substituted')])
    case('second_start', 'HELD', running + [dict(start, event_id='extra')], window)
    p2 = plan(obs, dict(ctx, request_id='fixture-open-2'))
    second = copy.deepcopy(running)
    for x in second:
        x.update(request_id=p2['request_id'], intent=p2['intent'])
    second[-1]['instance']['created'] = 445
    w = copy.deepcopy(window)
    w['instance']['created'] = 445
    w['descriptor']['instance']['created'] = 445
    case('new_open', 'WINDOW_AND_DESCRIPTOR_OBSERVED', second, w, p2)
    case('wrong_birth_on_reopen', 'HELD', second, window, p2)
    return dict(receipt=obs['receipt'], roles=len(data), simulated_checks=checks, dispatches=0)
if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    print(json.dumps(test(), indent=2))
