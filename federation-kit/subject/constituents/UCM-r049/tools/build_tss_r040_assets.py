from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
while str(SRC) in sys.path:
    sys.path.remove(str(SRC))
sys.path.insert(0, str(SRC))

from uclop.canonical import canonical_bytes
from ucm.temporal_state import (compile_temporal_state_ir,
    run_temporal_demonstration, run_temporal_demonstration_suite,
    temporal_state_contract)


def assets() -> dict[Path, bytes]:
    contract = temporal_state_contract()
    records = {
        ROOT / "spec" / "TEMPORAL-STATE-CONTRACT.json": contract,
        ROOT / "spec" / "TEMPORAL-STATE-IR.json": compile_temporal_state_ir(contract),
        ROOT / "examples" / "temporal-state-systems" / "PIPPI-COURTHOUSE-WITHDRAWAL.json": run_temporal_demonstration("PIPPI_COURTHOUSE_WITHDRAWAL_RACE"),
        ROOT / "examples" / "temporal-state-systems" / "TRANSACTIONAL-CONDITIONAL-WRITE.json": run_temporal_demonstration("TRANSACTIONAL_CONDITIONAL_WRITE_AND_DELIVERY_RECOVERY"),
        ROOT / "examples" / "temporal-state-systems" / "ARCHIVE-BASE-SUFFIX.json": run_temporal_demonstration("ARCHIVE_BASE_SUFFIX_RETENTION_RECONSTRUCTION"),
        ROOT / "examples" / "temporal-state-systems" / "DEMONSTRATION-SUITE.json": run_temporal_demonstration_suite(),
    }
    return {path: canonical_bytes(value) + b"\n" for path, value in records.items()}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    expected = assets()
    if args.check:
        stale = [str(path.relative_to(ROOT)) for path, raw in expected.items()
                 if not path.is_file() or path.read_bytes() != raw]
        if stale:
            raise SystemExit("TSS_R040_ASSETS_STALE:" + ",".join(stale))
        return 0
    for path, raw in expected.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
    obsolete = ROOT / "examples" / "temporal-state-systems" / "TRANSACTIONAL-CONCURRENT-WRITE.json"
    if obsolete.exists():
        obsolete.unlink()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
