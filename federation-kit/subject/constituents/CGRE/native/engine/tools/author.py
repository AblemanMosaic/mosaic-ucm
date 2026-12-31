#!/usr/bin/env python3
"""Trusted authoring boundary: frozen source validation; no Python transition execution.
Input is an ordinary JSON request; native cg3 accepts only canonical ASCII bytes.
Pins are explicitly supplied by the caller. See docs/CONTRACT.md.
"""
import argparse, json, sys, subprocess
from pathlib import Path
from mosaic_cgre import model, runtime
from mosaic_cgre._reference.precision import validate as validate_numeric


def verify_execute(q):
    model.shape('execute-request', q)
    e,m=runtime.bind(q); model.check_plan(q['plan'],m)
    model.need(q['plan']['candidate_rules']==[a['rule'] for a in q['actions']], 'PLAN_ACTIONS_MISMATCH')
    for g in e['guards'].values(): validate_numeric(m['expressions'][g['expression']])


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--binary',required=True);p.add_argument('operation',choices=['execute','execute-specialized','plan','search','topology','plan-specialized','search-specialized','topology-specialized','search-repeat','search-repeat-specialized','lower-local','replay','numeric','checkpoint-prepare','checkpoint-check','checkpoint-resume'])
    p.add_argument('pins',nargs='+');p.add_argument('--input',default='-');a=p.parse_args()
    q=model.strict_json(sys.stdin.read() if a.input=='-' else Path(a.input).read_text(encoding='utf8'))
    op=a.operation
    if op in ('execute','execute-specialized','lower-local'):verify_execute(q)
    elif op in ('plan','search','topology','plan-specialized','search-specialized','topology-specialized'):
        model.shape('search-request',q); e,m=runtime.bind(q);model.need(q['goal_type'] in m['types'],'GOAL_TYPE')
        for g in e['guards'].values():validate_numeric(m['expressions'][g['expression']])
    elif op in ('search-repeat','search-repeat-specialized'):
        model.need(set(q)=={'request','repetitions'} and type(q['repetitions']) is int and 1<=q['repetitions']<=16,'REPEAT_SCHEMA');r=q['request'];model.shape('search-request',r);e,m=runtime.bind(r);model.need(r['goal_type'] in m['types'],'GOAL_TYPE')
        for g in e['guards'].values():validate_numeric(m['expressions'][g['expression']])
    elif op in ('replay','checkpoint-prepare'):
        model.shape('verify-request',q);verify_execute(q['request'])
    elif op in ('checkpoint-check','checkpoint-resume'):
        model.shape('checkpoint-check-request' if op=='checkpoint-check' else 'checkpoint-resume-request',q);verify_execute(q['checkpoint']['verified']['request'])
        if op=='checkpoint-resume':
            import copy
            extended=copy.deepcopy(q['checkpoint']['verified']['request']);extended['actions']+=q['actions'];extended['plan']['candidate_rules']=[x['rule'] for x in extended['actions']];extended['plan']['goal_type']=q['goal_type'];verify_execute(extended)
    else:
        model.need(set(q)=={'document','request'},'NUMERIC_SCHEMA');validate_numeric(q['document']);model.shape('numeric-request',q['request'])
    c=subprocess.run([str(Path(a.binary).resolve()),op,*a.pins],input=model.canonical(q),capture_output=True,timeout=60)
    sys.stdout.buffer.write(c.stdout);sys.stderr.buffer.write(c.stderr);return c.returncode
if __name__=='__main__':
    try:sys.exit(main())
    except (ValueError,KeyError,TypeError,OSError,subprocess.TimeoutExpired) as e:
        print('AUTHORING_HELD:'+str(e),file=sys.stderr);sys.exit(2)
