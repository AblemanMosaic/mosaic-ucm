"""Read a pinned bilateral compiler exchange. The receiver executes no producer code."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import sys
import struct


ABI = "cco.compiler-exchange.v1"
CLOSURE = "f9089079496998ab190c46cebf9c4fff5d70135b76972d9264c680fc145d50dd"


COMMIT = "a024f14fc08f195d978d163ae5e06cbdb8d9b957"
NATIVE_ABI = "mcct.bootstrap4.object-link.abi.v1"
ABI_SHA256 = "a9d48bd10b5a526d9f5471f016df894b237f5317482529007b3b8fc417cf79bc"
ELF_SHA256 = "c435db24d6e7936b97109edd0c229b11ab9b405a1ccd8668a905a23b5825d0cd"
PROFILE = "mcct.hlir.general.region.v2"
LINK_HEADER = struct.Struct("<8s4Q")
# Upstream mcct_general3/direct.py, STOPS.
STOP = {
    1: ("INPUT_REFUSED", "INPUT_LIMIT"), 2: ("RESOURCE_HELD", "FUEL"),
    3: ("RESOURCE_HELD", "CALL_DEPTH"), 4: ("RESOURCE_HELD", "LOOP_LIMIT"),
    5: ("RESOURCE_HELD", "HEAP_CELLS"), 6: ("RESOURCE_HELD", "ALLOCATIONS"),
    7: ("REFUSED", "REQUIRE"), 8: ("REFUSED", "SHIFT_RANGE"),
    9: ("REFUSED", "BOUNDS"), 10: ("REFUSED", "INPUT_BOUNDS"),
    11: ("REFUSED", "OUTPUT_BOUNDS"), 12: ("REFUSED", "OUTPUT_BYTE"),
    13: ("ENVIRONMENT_FAILURE", "NATIVE_IO_OR_MAP"),
    14: ("ENVIRONMENT_FAILURE", "INTERNAL_REF"),
}


class BindingError(ValueError):
    """The supplied evidence disagrees with its declared identity or contract."""


class EvidenceMissing(ValueError):
    """A necessary piece of evidence is unavailable."""


def require(condition, message):
    if not condition:
        raise BindingError(message)


def text(value, label):
    require(isinstance(value, str) and value.strip(), f"{label} must be nonempty text")
    return value


def digest(value, label, length=64):
    require(isinstance(value, str) and re.fullmatch("[0-9a-f]{" + str(length) + "}", value),
            f"{label} must be a lowercase {length}-digit digest")
    return value


def sha(data):
    return hashlib.sha256(data).hexdigest()


def parse_json(raw):
    def unique(pairs):
        result = {}
        for name, value in pairs:
            if name in result:
                raise ValueError(f"duplicate field {name!r}")
            result[name] = value
        return result

    def reject(token):
        raise ValueError(f"invalid JSON number {token}")

    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique, parse_constant=reject)


def member(root, ref):
    require(isinstance(ref, dict), "file reference must be an object")
    name = text(ref.get("path"), "file path")
    path = PurePosixPath(name)
    require(not path.is_absolute() and name == str(path) and path.parts and
            ".." not in path.parts and "\\" not in name and ":" not in name,
            "file reference must name an exchange-relative member")
    expected = digest(ref.get("sha256"), f"{name} digest")
    full = (root / Path(*path.parts)).resolve()
    require(root in full.parents, "file reference resolves outside the exchange")
    try:
        raw = full.read_bytes()
    except OSError as error:
        raise EvidenceMissing(f"A readable copy of {name} is required.") from error
    require(sha(raw) == expected, f"digest mismatch at {name}")
    if "bytes" in ref:
        require(type(ref["bytes"]) is int and ref["bytes"] == len(raw), f"byte count mismatch at {name}")
    return raw


def manifest(root, name, expected):
    raw = member(root, {"path":name, "sha256":expected})
    try:
        doc = parse_json(raw)
    except (UnicodeError, ValueError) as error:
        raise BindingError(f"{name} is invalid JSON: {error}") from error
    require(isinstance(doc, dict), f"{name} must be an object")
    return doc


def case_index(rows, label):
    require(isinstance(rows, list), f"{label} cases must be an array")
    result = {}
    attempts = set()
    for row in rows:
        require(isinstance(row, dict), f"{label} case must be an object")
        key = text(row.get("id"), "case id")
        attempt = text(row.get("attempt_id"), "attempt id")
        require(key not in result and attempt not in attempts, f"duplicate case or attempt in {label}")
        result[key] = row
        attempts.add(attempt)
    return result


def descriptor(value):
    require(isinstance(value, dict), "native descriptor must be an object")
    status = text(value.get("status"), "native status")
    if status == "COMPUTED":
        require(set(value) == {"status", "bytes", "sha256"} and type(value["bytes"]) is int
                and value["bytes"] >= 0, "invalid byte computation descriptor")
        digest(value["sha256"], "native output digest")
    else:
        require(set(value) == {"status", "reason"} and
                status in {"INPUT_REFUSED", "REFUSED", "RESOURCE_HELD", "ENVIRONMENT_FAILURE"},
                "invalid stop descriptor")
        text(value["reason"], "native stop reason")
    return value


def native_observation(code, stdout, stderr):
    """Independently decode the raw direct ELF byte-returning lane."""
    if stderr:
        return {"status": "ENVIRONMENT_FAILURE", "reason": "NATIVE_STDERR"}
    if code == 0:
        return {"status": "COMPUTED", "bytes": len(stdout), "sha256": sha(stdout)}
    if code in STOP and not stdout:
        status, reason = STOP[code]
        return {"status": status, "reason": reason}
    return {"status": "ENVIRONMENT_FAILURE", "reason": "NATIVE_EXIT_OR_PARTIAL_OUTPUT"}


def link_frame(raw):
    """Check the outer MCCTLNK1 layout, including its nested request marker."""
    if len(raw) < LINK_HEADER.size:
        return None
    magic, module, token, imports, request_bytes = LINK_HEADER.unpack_from(raw)
    end = LINK_HEADER.size + request_bytes
    if (magic != b"MCCTLNK1" or not module or not token or request_bytes < 80 or
            raw[40:48] != b"MCCTREQ1" or end + imports * 32 != len(raw)):
        return None
    return {"magic": "MCCTLNK1", "entry_module_ordinal": module, "entry_function_token": token,
            "import_rows": imports, "canonical_request_bytes": request_bytes}


def utc_time(value):
    raw = text(value, "UTC timestamp")
    require(raw.endswith(("Z", "+00:00")) and "T" in raw, "expected UTC timestamp")
    instant = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    require(instant.utcoffset() == timezone.utc.utcoffset(instant), "expected UTC timestamp")
    return instant


def register_file(root, ref, occupied):
    require(isinstance(ref, dict), "file reference must be an object")
    name = text(ref.get("path"), "file path")
    resolved = (root / name).resolve()
    require(resolved not in occupied, f"file path reused across roles or attempts: {name}")
    occupied.add(resolved)


def observed_case(root, asked, seen, readback, occupied, ceiling):
    key = asked["id"]
    subject = asked["subject"]
    expected = asked["expect"]
    result = {"id": key, "attempt_id": asked["attempt_id"], "subject": subject, "expected": expected,
              "disposition": "HELD", "producer_status": None, "missing_premise": None}
    if seen is None:
        return dict(result, missing_premise="A native capture for this declared attempt is required.")
    if readback is None:
        return dict(result, missing_premise="The producer reading for this declared attempt is required.")
    for field in ("native", "hosted_reference", "full_native_result_equals_hosted_reference"):
        if field not in readback:
            return dict(result, missing_premise=f"The producer reading for {key} requires {field}.")
    require(readback["attempt_id"] == asked["attempt_id"] and readback.get("subject_sha256") == subject["sha256"]
            and readback.get("producer_case") == key, f"producer readback binding mismatch at {key}")
    producer_native = descriptor(readback["native"])
    producer_hosted = descriptor(readback["hosted_reference"])
    require(type(readback["full_native_result_equals_hosted_reference"]) is bool,
            f"invalid producer comparison at {key}")
    require(seen["attempt_id"] == asked["attempt_id"] and seen.get("subject_sha256") == subject["sha256"],
            f"attempt or subject binding mismatch at {key}")
    roles = ("stdout", "stderr", "producer_reference")
    required = roles + ("exit_code", "argv", "executable_role", "started_at", "finished_at", "duration_ns")
    missing = [name for name in required if seen.get(name) is None]
    if missing:
        return dict(result, missing_premise=f"{key} requires " + ", ".join(missing))
    require(type(seen["exit_code"]) is int, f"invalid native exit status at {key}")
    require(seen["argv"] == ["direct/entry.elf"] and seen["executable_role"] == "native_linker",
            f"unexpected native command at {key}")
    require(utc_time(seen["started_at"]) <= utc_time(seen["finished_at"]) and
            type(seen["duration_ns"]) is int and seen["duration_ns"] >= 0,
            f"invalid capture interval at {key}")
    for name in roles:
        register_file(root, seen[name], occupied)
    result.update(exit_code=seen["exit_code"], streams={name: seen[name] for name in ("stdout", "stderr")},
                  producer_reference=seen["producer_reference"],
                  capture={name: seen[name] for name in ("argv", "executable_role", "started_at", "finished_at", "duration_ns")})
    try:
        subject_bytes = member(root, subject)
        stdout = member(root, seen["stdout"])
        stderr = member(root, seen["stderr"])
        reference = descriptor(parse_json(member(root, seen["producer_reference"])))
    except EvidenceMissing as error:
        return dict(result, missing_premise=str(error))
    observed = native_observation(seen["exit_code"], stdout, stderr)
    computed = expected["native"]["status"] == "COMPUTED"
    frame = link_frame(stdout) if observed["status"] == "COMPUTED" else None
    fits = len(subject_bytes) <= ceiling
    matches = {
        "native": observed == expected["native"],
        "exit_code": seen["exit_code"] == expected["exit_code"],
        "empty_stderr": not stderr,
        "producer_reference": observed == reference,
        "reference_expectation": reference == expected["native"],
        "producer_decoder": observed == producer_native,
        "producer_reference_copy": producer_hosted == reference,
        "producer_full_comparison": readback["full_native_result_equals_hosted_reference"],
        "request_magic": subject_bytes.startswith(b"MCCTREQ1"),
        "subject_size_boundary": fits == computed,
    }
    if computed:
        matches["link_frame"] = frame is not None
    result.update(native_observed=observed, producer_status=producer_native["status"], producer_native=producer_native,
                  producer_reference_result=reference, matches=matches, link_frame=frame,
                  subject_bytes=len(subject_bytes), input_max=ceiling,
                  stream_bytes={"stdout": len(stdout), "stderr": len(stderr)})
    result["disposition"] = "MATCHED" if all(matches.values()) else "DISAGREED"
    return result


def _receive(root, obligation_digest, occurrence_digest, result):
    obligation = manifest(root, "obligation.json", obligation_digest)
    require(obligation.get("format") == "cco.compiler-obligation.v1", "unsupported obligation format")
    require(obligation.get("closure_sha256") == CLOSURE, "unknown workbench ontology closure")
    result["closure_sha256"] = CLOSURE
    producer = obligation["producer"]
    require(isinstance(producer, dict), "producer binding must be an object")
    require(producer.get("commit") == COMMIT, "unsupported compiler source commit")
    abi = producer["abi"]
    executable = producer["executable"]
    occupied = {(root / name).resolve() for name in ("obligation.json", "occurrence.json")}
    for ref in (abi, executable, producer["build"], producer["image"]):
        register_file(root, ref, occupied)
    require(abi.get("sha256") == ABI_SHA256, "unsupported native ABI digest")
    abi_doc = parse_json(member(root, abi))
    require(isinstance(abi_doc, dict) and abi_doc.get("schema") == NATIVE_ABI, "unknown native ABI schema")
    ceiling = abi_doc["lanes"]["link"]["limits"]["input_max"]
    require(type(ceiling) is int and ceiling == abi_doc["limits"]["framed_link_input_bytes"],
            "incompatible linker input limits")
    require(executable.get("sha256") == ELF_SHA256, "unsupported native executable digest")
    elf = member(root, executable)
    require(elf.startswith(b"\x7fELF\x02\x01") and elf[18:20] == b"\x3e\x00",
            "native executable must be x86-64 ELF64 little-endian")
    build = parse_json(member(root, producer["build"]))
    image = parse_json(member(root, producer["image"]))
    require(isinstance(build, dict) and isinstance(image, dict), "build and image must be JSON objects")
    require(producer.get("execution_abi") == build.get("abi") == "mcct.general.x86.linux.direct.v1" and
            build.get("elf_sha256") == executable["sha256"] and type(build.get("elf_bytes")) is int
            and build["elf_bytes"] == len(elf), "build receipt differs from the retained executable or direct ABI")
    require(abi_doc.get("profile") == image.get("profile") == PROFILE and abi_doc.get("target") == "Linux x86-64 ELF",
            "incompatible image profile or executable target")
    require(build.get("image_root") == digest(image.get("image_root"), "image root") and
            producer.get("entry") == "linker.main" and image["config"]["entry"] == ["linker", "main"],
            "build receipt, image and expected entry point differ")
    require(type(obligation.get("input_max_bytes")) is int and obligation["input_max_bytes"] == ceiling,
            "obligation input limit differs from native ABI")
    result["producer"] = producer

    asked = case_index(obligation.get("cases"), "obligation")
    require(len(asked) == 2, "exchange requires exactly two declared cases")
    statuses = set()
    for row in asked.values():
        register_file(root, row["subject"], occupied)
        digest(row["subject"].get("sha256"), "subject digest")
        require(type(row["subject"].get("bytes")) is int and row["subject"]["bytes"] >= 0,
                "subject byte count must be a nonnegative integer")
        exp = row.get("expect")
        require(isinstance(exp, dict) and set(exp) == {"native", "exit_code"} and
                type(exp["exit_code"]) is int, "invalid expected outcome")
        native = descriptor(exp["native"])
        statuses.add(native["status"])
        require((exp["exit_code"] == 0 and native["status"] == "COMPUTED") or
                (exp["exit_code"] == 1 and native == {"status": "INPUT_REFUSED", "reason": "INPUT_LIMIT"}),
                "unsupported obligation for this direct linker ABI")
    require(statuses == {"COMPUTED", "INPUT_REFUSED"}, "specify one computation and one INPUT_LIMIT refusal")
    require(len({row["subject"]["sha256"] for row in asked.values()}) == len(asked), "duplicate subject digest")

    occurrence = manifest(root, "occurrence.json", occurrence_digest)
    require(occurrence.get("format") == "cco.compiler-occurrence.v1", "unsupported occurrence format")
    require(occurrence.get("obligation_sha256") == obligation_digest, "occurrence bound to a different obligation")
    require(occurrence.get("producer_commit") == COMMIT and occurrence.get("abi_sha256") == ABI_SHA256
            and occurrence.get("producer_executable_sha256") == executable["sha256"],
            "occurrence producer, ELF or ABI differs from the obligation")
    seen = case_index(occurrence.get("cases"), "occurrence")
    require(set(seen) <= set(asked), "occurrence contains an undeclared case")
    if occurrence.get("producer_readback") is None:
        raise EvidenceMissing("The aggregate compiler-side reading is required.")
    readback_ref = occurrence["producer_readback"]
    register_file(root, readback_ref, occupied)
    aggregate = parse_json(member(root, readback_ref))
    require(isinstance(aggregate, dict) and aggregate.get("format") == "cco.compiler-producer-readback.v1"
            and aggregate.get("obligation_sha256") == obligation_digest and aggregate.get("producer_commit") == COMMIT,
            "compiler-side reading has incompatible format, source or obligation")
    compiler_readings = case_index(aggregate.get("cases"), "producer readback")
    require(set(compiler_readings) <= set(asked), "producer readback contains an undeclared case")
    result["producer_readback"] = readback_ref
    findings = [observed_case(root, row, seen.get(key), compiler_readings.get(key), occupied, ceiling)
                for key, row in asked.items()]
    status = "MATCHED"
    if any(row["disposition"] == "DISAGREED" for row in findings):
        status = "DISAGREED"
    elif any(row["disposition"] == "HELD" for row in findings):
        status = "HELD"
    return dict(result, status=status, cases=findings)


def receive(exchange, obligation_sha256, occurrence_sha256):
    """Read an exchange and compare two native outcomes using caller-supplied pins."""
    result = {"abi":ABI, "status":"HELD", "standing":"INFORMATION_ONLY", "authority_effect":"NONE",
              "obligation_sha256":obligation_sha256, "occurrence_sha256":occurrence_sha256, "cases":[]}
    try:
        return _receive(Path(exchange).resolve(), obligation_sha256, occurrence_sha256, result)
    except EvidenceMissing as error:
        return dict(result, missing_premise=str(error))
    except (BindingError, OSError, KeyError, TypeError, ValueError) as error:
        return dict(result, status="REJECTED_INTEGRITY", error=str(error))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exchange", required=True, type=Path)
    parser.add_argument("--obligation-sha256", required=True)
    parser.add_argument("--occurrence-sha256", required=True)
    args = parser.parse_args()
    result = receive(args.exchange, args.obligation_sha256, args.occurrence_sha256)
    print(json.dumps(result, ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False))
    return {"MATCHED":0, "DISAGREED":1}.get(result["status"], 2)


if __name__ == "__main__":
    sys.exit(main())
