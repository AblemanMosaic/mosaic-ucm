#!/usr/bin/env python3
"""Rebuild the pinned native linker and run two new local attempts on Linux x86-64.

From the workbench root, with a clean T4 R003 Git checkout, run

    python3 -B integration/reproduce.py --compiler /path/to/clean-t4 --out /path/to/new-run

The output path must be new and outside both repositories. The new exchange contains
its own obligation, occurrence and raw captures. An interrupted output directory
retains partial evidence; use a fresh path for each later attempt.
"""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import sys
from time import monotonic_ns
from unittest.mock import patch
import uuid


HERE = Path(__file__).resolve().parent
FIXTURE = HERE / "exchange"
SEALED_OBLIGATION = "66f4814a114327aa9dd87967f5c801459c6e57c7ae8f3c2ea6accf973e1b0563"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def write_member(root, name, data):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as output:
        output.write(data)
    return {"path": name, "sha256": digest(data)}


def write_json(root, name, value):
    data = (json.dumps(value, indent=2, sort_keys=True) + "\n").encode("utf-8")
    return write_member(root, name, data)


def read_pinned(path, expected):
    data = path.read_bytes()
    require(digest(data) == expected, f"Digest differs at {path}")
    return data


def freeze(compiler, out):
    sealed = read_pinned(FIXTURE / "obligation.json", SEALED_OBLIGATION)
    request = json.loads(sealed)
    producer = request["producer"]
    head = subprocess.check_output(["git", "-C", compiler, "rev-parse", "HEAD"], text=True).strip()
    require(head == producer["commit"], "Compiler checkout has the wrong revision.")
    status = subprocess.check_output(["git", "-C", compiler, "status", "--porcelain", "--untracked-files=all"])
    require(not status, "Compiler checkout has local changes.")
    for name, expected in producer["source_files"].items():
        read_pinned(compiler / name, expected)
    out.mkdir(parents=True, exist_ok=False)
    attempt_ids = {row["attempt_id"] for row in request["cases"]}
    for row in request["cases"]:
        subject = row["subject"]
        write_member(out, subject["path"], read_pinned(FIXTURE / subject["path"], subject["sha256"]))
        attempt = str(uuid.uuid4())
        require(attempt not in attempt_ids, "Generated attempt identifier is already present.")
        attempt_ids.add(attempt)
        row["attempt_id"] = attempt
    obligation_sha256 = write_json(out, "obligation.json", request)["sha256"]
    write_member(out, "obligation.sha256", (obligation_sha256 + "\n").encode("ascii"))
    return request, obligation_sha256


def build_linker(compiler, out, producer):
    build = out / "build"
    command = [sys.executable, "-B", "tools/hlir-object-bootstrap.py", "build",
               "--lane", "link", "--out", str(build)]
    result = subprocess.run(command, cwd=compiler, stdin=subprocess.DEVNULL, capture_output=True, timeout=120)
    write_member(out, "build.stdout", result.stdout)
    write_member(out, "build.stderr", result.stderr)
    require(result.returncode == 0, f"Linker build exited {result.returncode}; see build.stderr and build.stdout.")
    executable = build / "direct/entry.elf"
    artifacts = {"abi": compiler / "spec/maturity4r3-abi.json",
                 "executable": executable, "image": build / "image.json", "build": build / "direct/build.json"}
    for role, source in artifacts.items():
        target = producer[role]
        write_member(out, target["path"], read_pinned(source, target["sha256"]))
    return executable


def capture_one(row, executable, out, direct, model, campaign):
    name = row["id"]
    subject = row["subject"]
    data = read_pinned(out / subject["path"], subject["sha256"])
    captured = []
    run_process = subprocess.run

    def record_call(argv, **options):
        require(argv == [str(executable)] and options["input"] == data, "Unexpected producer invocation.")
        completed = run_process(argv, **options)
        captured.append(completed)
        return completed

    # Retain the original process result while the producer's own driver decodes it.
    started = utc_now()
    clock = monotonic_ns()
    with patch.object(direct.subprocess, "run", record_call):
        native = direct.run(executable, data, "rec_ru")
    elapsed = monotonic_ns() - clock
    finished = utc_now()
    require(len(captured) == 1, f"Expected one completed native process for {name}.")
    completed = captured[0]
    prefix = f"observations/{name}/"
    case = {"id": name, "attempt_id": row["attempt_id"], "subject_sha256": subject["sha256"],
            "argv": ["direct/entry.elf"], "executable_role": "native_linker",
            "started_at": started, "finished_at": finished, "duration_ns": elapsed,
            "exit_code": completed.returncode,
            "stdout": write_member(out, prefix + "stdout.bin", completed.stdout),
            "stderr": write_member(out, prefix + "stderr.bin", completed.stderr)}
    reference = model.link_reference(data)
    expected = campaign.descriptor(reference)
    case["producer_reference"] = write_json(out, prefix + "producer-reference.json", expected)
    comparison = {"id": name, "attempt_id": row["attempt_id"], "subject_sha256": subject["sha256"],
                  "producer_case": name, "native": campaign.descriptor(native),
                  "hosted_reference": expected, "full_native_result_equals_hosted_reference": native == reference}
    return case, comparison


def reproduce(compiler, out):
    require(sys.platform == "linux" and platform.machine() == "x86_64", "Requires a Linux x86-64 host.")
    require(not out.is_relative_to(HERE.parent) and not out.is_relative_to(compiler),
            "Choose a new directory outside both source trees.")
    request, pin = freeze(compiler, out)
    producer = request["producer"]
    executable = build_linker(compiler, out, producer)
    sys.path.insert(0, str(compiler))
    sys.dont_write_bytecode = True
    from mcct_general3 import direct
    from mcct_boot4r3 import model, campaign

    read_pinned(out / "obligation.json", pin)
    cases = []
    comparisons = []
    for row in request["cases"]:
        case, comparison = capture_one(row, executable, out, direct, model, campaign)
        cases.append(case)
        comparisons.append(comparison)
    references = {"format": "cco.compiler-producer-readback.v1", "producer_commit": producer["commit"],
                  "obligation_sha256": pin, "native_decoder": "mcct_general3.direct.run",
                  "hosted_reference": "mcct_boot4r3.model.link_reference", "cases": comparisons}
    occurrence = {"format": "cco.compiler-occurrence.v1", "producer_commit": producer["commit"],
                  "abi_sha256": producer["abi"]["sha256"],
                  "producer_executable_sha256": producer["executable"]["sha256"],
                  "obligation_sha256": pin, "cases": cases,
                  "producer_readback": write_json(out, "observations/producer-readback.json", references)}
    occurrence_pin = write_json(out, "occurrence.json", occurrence)["sha256"]
    write_member(out, "occurrence.sha256", (occurrence_pin + "\n").encode("ascii"))
    from receiver import receive

    result = receive(out, pin, occurrence_pin)
    write_json(out, "cco-readback.json", result)
    matched = all(item["full_native_result_equals_hosted_reference"] for item in comparisons)
    print(json.dumps({"exchange": str(out), "obligation_sha256": pin, "occurrence_sha256": occurrence_pin,
                      "producer_agreement": matched, "receiver_status": result["status"]}, indent=2))
    return 0 if matched and result["status"] == "MATCHED" else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--compiler", type=Path, required=True, help="Clean Git checkout of T4 R003")
    parser.add_argument("--out", type=Path, required=True, help="New directory for this local occurrence")
    args = parser.parse_args()
    try:
        status = reproduce(args.compiler.resolve(strict=True), args.out.resolve())
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(2, f"Reproduction stopped. {error}\n")
    sys.exit(status)
