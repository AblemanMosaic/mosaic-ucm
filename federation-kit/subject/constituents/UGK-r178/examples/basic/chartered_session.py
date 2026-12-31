#!/usr/bin/env python3
"""Continue the exact deployment created by ``ugk charter``.

This public quickstart deliberately does NOT found a second development-fixture deployment.
It opens the caller-supplied state directory, runs a Tier-1 test_checkpoint through the governed
kernel, closes the session, and verifies the receipt stream.
"""
from __future__ import annotations
import argparse, os, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))

def main(argv=None)->int:
    ap=argparse.ArgumentParser()
    ap.add_argument('--state-dir', required=True)
    ns=ap.parse_args(argv)
    state=Path(ns.state_dir).resolve(); os.environ['UGK_GENESIS_DIR']=str(state)
    from ugk import GovernanceKernel, UGKReceiptStore
    from ugk.kernel import EffectAtomicity
    store=UGKReceiptStore(db_path=str(state/'ugk.db'))
    k=GovernanceKernel(store=store, authority='quickstart')
    k._ceremony(); sid=k.open_session()
    k.execute(op='test_checkpoint', authority='quickstart', parameters={'quickstart':True},
              gate=lambda:True, effect=lambda:None, layer='I', effect_atomicity=EffectAtomicity.NON_ATOMIC)
    k.close_session()
    intact=k.store.verify_stream_hash()
    print(f'session={sid} receipts={len(k.store.all_receipts())} chain_intact={intact}')
    return 0 if intact else 1
if __name__=='__main__': raise SystemExit(main())
