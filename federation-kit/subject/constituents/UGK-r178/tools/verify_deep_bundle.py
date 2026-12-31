#!/usr/bin/env python3
"""Pure UGK deep-verification bundle consumer.

No subprocesses, no scheduling, no retries, no environment probing, no evidence mutation.  The
verifier consumes a declared plan + evidence bundle and deterministically returns the aggregate
COMP-S-01 disposition.
"""
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
from ugk.orchestration.deep_plan import plan_from_dict
from ugk.orchestration.work import VerificationBundle, SemanticDisposition, verify_bundle


def main(argv=None)->int:
    ap=argparse.ArgumentParser(description="Pure deep-verification bundle consumer")
    ap.add_argument("--plan",required=True); ap.add_argument("--bundle",required=True)
    ns=ap.parse_args(argv)
    plan=plan_from_dict(json.loads(Path(ns.plan).read_text(encoding="utf-8")))
    bundle=VerificationBundle.from_dict(json.loads(Path(ns.bundle).read_text(encoding="utf-8")))
    v=verify_bundle(plan,bundle)
    print(json.dumps(v.as_dict(),indent=2,sort_keys=True))
    if v.disposition==SemanticDisposition.PASS: return 0
    if v.disposition==SemanticDisposition.HOLD_RESOURCE_ENVELOPE: return 3
    if v.disposition in {SemanticDisposition.REFUSE,SemanticDisposition.NOT_ESTABLISHED}: return 2
    return 1

if __name__=="__main__": raise SystemExit(main())
