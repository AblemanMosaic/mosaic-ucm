"""Build an independent synthetic packet about byte budgets using only the stdlib."""

import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
from typing import Optional
from zipfile import ZIP_STORED, ZipFile, ZipInfo


SCHEMA = "urn:cco:qualification:byte-tally:v1"
DEFAULT_SUBJECT = "reference-batch"
SEMANTIC_SPEC = (
    "Byte Tally synthetic reference producer, revision 1.\n"
    "For nonnegative seed s, base = 12 + (s mod 23), extra = 1 + (s mod 7).\n"
    "carry: ceiling base + extra + (s mod 2), parts [base, extra].\n"
    "spill: ceiling base, parts [base, extra].\n"
    "await: ceiling base + extra, parts [base, null].\n"
    "Any missing part gives null total and size_unknown. Otherwise sum parts.\n"
    "Total at or below ceiling gives within_budget; above gives budget_exceeded.\n"
)


def assess(record_id: str, ceiling: int, parts: list[Optional[int]]) -> dict:
    total = 0
    for size in parts:
        if size is None:
            total = None
            break
        total += size

    if total is None:
        assessment = "size_unknown"
    elif total <= ceiling:
        assessment = "within_budget"
    else:
        assessment = "budget_exceeded"

    return {
        "id": record_id,
        "ceiling_bytes": ceiling,
        "part_bytes": parts,
        "total_bytes": total,
        "assessment": assessment,
    }


def build_packet(seed: int, *, subject: str = DEFAULT_SUBJECT) -> bytes:
    """Return the complete ZIP. An optional subject label is preserved verbatim."""
    if type(seed) is not int or seed < 0:
        raise ValueError("seed must be a nonnegative integer")
    if not isinstance(subject, str) or not subject.strip():
        raise ValueError("subject must contain a non-whitespace character")

    base = 12 + seed % 23
    extra = 1 + seed % 7
    records = [
        assess("carry", base + extra + seed % 2, [base, extra]),
        assess("spill", base, [base, extra]),
        assess("await", base + extra, [base, None]),
    ]
    members = {
        "summary.json": {
            "schema": SCHEMA,
            "producer": "synthetic byte tally",
            "seed": seed,
            "subject": subject,
        },
        "git-lineage.json": {
            "new_commit": hashlib.sha1(
                SEMANTIC_SPEC.encode("utf-8"), usedforsecurity=False
            ).hexdigest(),
            "identity_method": "sha1-utf8-semantic-spec",
            "semantic_spec": SEMANTIC_SPEC,
        },
        "cases.json": {"records": records},
    }
    buffer = io.BytesIO()
    with ZipFile(buffer, mode="w") as archive:
        for name, data in members.items():
            entry = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            entry.compress_type = ZIP_STORED
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            payload = json.dumps(data, sort_keys=True, separators=(",", ":")) + "\n"
            archive.writestr(entry, payload.encode("utf-8"))
    return buffer.getvalue()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--output", type=Path, required=True, help="destination ZIP")
    parser.add_argument("--seed", type=int, default=0, help="nonnegative integer")
    parser.add_argument("--subject", default=DEFAULT_SUBJECT, help="batch label")
    args = parser.parse_args()
    try:
        packet = build_packet(args.seed, subject=args.subject)
    except ValueError as error:
        parser.error(str(error))

    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(dir=args.output.parent, delete=False) as temp:
            temp_path = Path(temp.name)
            temp.write(packet)
        os.replace(temp_path, args.output)
    except OSError as error:
        parser.exit(1, f"{parser.prog}: could not write output: {error}\n")
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
