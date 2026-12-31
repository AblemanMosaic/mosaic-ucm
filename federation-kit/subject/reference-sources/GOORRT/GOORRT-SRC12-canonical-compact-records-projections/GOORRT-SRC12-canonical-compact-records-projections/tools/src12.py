#!/usr/bin/env python3
from __future__ import annotations
import argparse, json
from pathlib import Path
from src_compact.codec import reconstruct_file, canonical_bytes, sha_bytes, validate_record

def main():
    p=argparse.ArgumentParser(prog='src12')
    sub=p.add_subparsers(dest='cmd',required=True)
    r=sub.add_parser('reconstruct'); r.add_argument('projection'); r.add_argument('--output')
    v=sub.add_parser('validate'); v.add_argument('record')
    args=p.parse_args()
    if args.cmd=='reconstruct':
        obj=reconstruct_file(args.projection); data=canonical_bytes(obj)+b'\n'
        if args.output: Path(args.output).write_bytes(data)
        else: print(data.decode('utf-8'),end='')
        print(json.dumps({'status':'PASS','record_hash':sha_bytes(canonical_bytes(obj))}),file=__import__('sys').stderr)
        return 0
    obj=json.loads(Path(args.record).read_text(encoding='utf-8')); errors=validate_record(obj)
    print(json.dumps({'status':'PASS' if not errors else 'FAIL','errors':errors},indent=2))
    return 0 if not errors else 1
if __name__=='__main__': raise SystemExit(main())
