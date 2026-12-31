"""Black-box qualification of the pinned Turn D receiver. Requires Python 3.9+."""

import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile


HOME_DIR = Path(__file__).resolve().parent
CANDIDATE_COMMIT = "5798d0a4f27d9812ca0df5d98e2592c55095f02a"
CANDIDATE_TREE = "5c863f095efb38a90b565a39243ce693a3f71c24"
MANIFEST_SHA256 = "bebab81cfc19d258460ff2a6575909376b527e4db21378ea3952d721eca364d2"
CHALLENGE_IDENTITY_SHA256 = "5f956ff5e95c1fdb1ce1d7254131ccbbf1defd73b58a6b038715a03f6fdff133"
ORIGINAL_IDS = ("T2-R001", "T4-R003", "T6-R002", "T6-R001")
CASE_IDS = ("candidate", *ORIGINAL_IDS, "changed-known", "source-absent", "reference-challenge")
ABI = "cco.receiver.v1"
MISSING = "<absent field>"

# Literal case and campaign observations from the published source readbacks.
T4_REFUSAL = {"status": "INPUT_REFUSED", "reason": "INPUT_LIMIT"}
T6_REFUSAL = {"status": "REFUSED", "reason": "REQUIRE"}
VALUES = {
    "T2-R001": {
        "T2.permit_count": 23, "T2.consumed": 41, "T2.matched_launch": 0,
        "T2.commitment_count": 508, "T2.join": "HELD_DISTINCT_ID_NAMESPACE_NO_JOIN_CONTRACT",
    },
    "T4-R003": {
        "T4.case_id": "aggregate_input_boundary", "T4.input_bytes": 621214,
        "T4.ceiling_text": "The aggregate frontend input (621,214 bytes) explicitly refuses at 524,288 bytes",
        "T4.expected": T4_REFUSAL, "T4.lane_clang": T4_REFUSAL,
        "T4.lane_direct_elf": T4_REFUSAL, "T4.lane_gcc": T4_REFUSAL,
        "T4.case_match": True, "T4.matches": 101, "T4.cases": 101,
    },
    "T6-R002": {
        "T6.case_id": "control/rewrite-policy", "T6.expected": T6_REFUSAL,
        "T6.lane_clang": T6_REFUSAL, "T6.lane_direct": T6_REFUSAL,
        "T6.lane_gcc": T6_REFUSAL, "T6.lane_reconstructed": T6_REFUSAL,
        "T6.case_match": True, "T6.cases": 1237, "T6.matched": 1237,
        "T6.native_observations": 4948, "T6.donor_cgre_occurrences": 55,
        "T6.target_native_executions": 0, "T6.ugk_occurrences": 0, "T6.live_effect_grants": 0,
        "T6.cgre_external_effects": False, "T6.independent_acceptance": "independent acceptance HELD",
        "T6.admission": "NOT_ESTABLISHED",
    },
}
DISPOSITIONS = {
    "T2-R001": {
        "T2.campaign-standing": "SUPPORTED", "T2.ledger-counts": "SUPPORTED", "T2.permit-join": "HELD",
    },
    "T4-R003": {
        "T4.campaign-standing": "SUPPORTED", "T4.expectation-match": "SUPPORTED",
        "T4.frontend-refusal": "SUPPORTED", "T4.physical-memory": "HELD",
    },
    "T6-R002": {
        "T6.acceptance-admission": "HELD", "T6.campaign-coverage": "SUPPORTED",
        "T6.control-refusal": "SUPPORTED", "T6.corpus-agreement": "SUPPORTED", "T6.live-or-target": "HELD",
    },
}


def sha256(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                      allow_nan=False).encode("utf-8")


def stage_candidate(source_dir, destination):
    """Copy exactly the pinned Git tree to an empty directory. Return the verified pin."""
    source, target = Path(source_dir), Path(destination)
    try:
        raw = (HOME_DIR / "candidate.json").read_bytes()
        if sha256(raw) != MANIFEST_SHA256:
            raise ValueError("candidate manifest digest mismatch")
        pin = json.loads(raw)
        if target.is_symlink() or (target.exists() and (not target.is_dir() or any(target.iterdir()))):
            raise ValueError("candidate staging directory must be empty")
        target.mkdir(parents=True, exist_ok=True)
        for name, expected in pin["files_sha256"].items():
            relative = Path(name)
            entry = source / relative
            if (not entry.is_file() or entry.is_symlink()
                    or any((source / p).is_symlink() for p in relative.parents)):
                raise ValueError("missing or nonregular candidate file: " + name)
            data = entry.read_bytes()
            if sha256(data) != expected:
                raise ValueError("candidate file digest mismatch: " + name)
            dest = target / relative
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
        return pin
    except OSError as error:
        raise ValueError("candidate manifest or source tree unavailable") from error


def call_receiver(receiver, command, request=None):
    """Invoke only the candidate's public entry point. Return exit code and decoded stdout."""
    # Isolated Python ignores environment import paths and disables the user site.
    # -S also disables system site initialization. Only the verified tree is added.
    launch = "import os,runpy,sys;sys.path.insert(0,os.getcwd());runpy.run_path('cco.py',run_name='__main__')"
    args = [sys.executable, "-I", "-S", "-B", "-X", "utf8", "-c", launch, *command]
    stdin = canonical(request) if request is not None else b""
    try:
        child = subprocess.run(args, cwd=receiver, input=stdin, capture_output=True,
                               timeout=90, check=False)
        response = json.loads(child.stdout.decode("utf-8"))
    except subprocess.TimeoutExpired as error:
        raise ValueError("candidate invocation timed out") from error
    except (ValueError, OSError) as error:
        raise ValueError("candidate stdout unavailable or invalid JSON") from error
    if not isinstance(response, dict):
        raise ValueError("candidate stdout is not a JSON object")
    return child.returncode, response


def check(case, name, expected, actual):
    # JSON equality is type-sensitive, including true versus 1 and false versus 0.
    passed = canonical(expected) == canonical(actual)
    case["checks"][name] = {"expected": expected, "actual": actual, "pass": passed}
    if not passed:
        case["status"] = "FAIL"
    return passed


def case_error(case, reason):
    case["status"] = "FAIL"
    case["reason"] = reason


def pick(obj, *keys):
    for key in keys:
        if not isinstance(obj, dict) or key not in obj:
            return MISSING
        obj = obj[key]
    return obj


def check_ingest(case, receiver, packet_path, status, exit_code, *, use_stdin=False):
    # A relative packet path keeps even failed source requests independent of temp roots.
    packet = Path(os.path.relpath(packet_path, receiver)).as_posix()
    if use_stdin:
        code, result = call_receiver(receiver, ["request"],
                                     {"abi": ABI, "op": "ingest", "packet": packet})
    else:
        code, result = call_receiver(receiver, ["ingest", packet])
    case["interface"] = "stdin-request" if use_stdin else "cli-ingest"
    for name, expected in (("abi", ABI), ("op", "ingest"), ("status", status),
                           ("standing", "INFORMATION_ONLY"), ("authority_effect", "NONE"),
                           ("reexecuted_compiler_cases", 0)):
        check(case, name, expected, pick(result, name))
    check(case, "process-exit", exit_code, code)
    if status != "INGESTED":
        for field in ("judgments", "observations", "native_cases", "identity_roots"):
            check(case, "empty-" + field, {}, pick(result, field))
        premise = pick(result, "missing_premise")
        check(case, "missing-premise-present", True,
              isinstance(premise, str) and premise != MISSING and bool(premise.strip()))
    return result


def check_identity(case, result, metadata):
    for key in ("sha256", "schema", "revision"):
        check(case, "packet-" + key, metadata[key], pick(result, "packet", key))


def check_values(case, result, case_id):
    for obs, expected in VALUES[case_id].items():
        check(case, obs, expected, pick(result, "observations", obs, "value"))
    judgments = pick(result, "judgments")
    if not isinstance(judgments, dict):
        judgments = {}
    actual = {key: pick(row, "disposition") for key, row in judgments.items()}
    check(case, "all-finding-dispositions", DISPOSITIONS[case_id], actual)
    for key, disposition in DISPOSITIONS[case_id].items():
        if disposition == "HELD":
            premise = pick(judgments, key, "missing_premise")
            check(case, key + ".missing-premise", True,
                  isinstance(premise, str) and premise != MISSING and bool(premise.strip()))


def stage_packet(case, source, destination, expected_digest):
    try:
        data = source.read_bytes()
    except OSError:
        case_error(case, "archive unavailable")
        return False
    if not check(case, "input-sha256", expected_digest, sha256(data)):
        case_error(case, "archive differs from release pin")
        return False
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(data)
    return True


def historical(case, receiver, packet_path, case_id, metadata):
    held = case_id == "T6-R001"
    result = check_ingest(case, receiver, packet_path,
                          "HELD_UNSUPPORTED_REVISION" if held else "INGESTED", 0,
                          use_stdin=case_id in ("T4-R003", "T6-R001"))
    check_identity(case, result, metadata)
    check(case, "canonical-ingest-sha256", metadata["ingest_sha256"], sha256(canonical(result)))
    if not held:
        check(case, "edition", "r002", pick(result, "edition"))
        check_values(case, result, case_id)


def changed_known(case, receiver, original, changed):
    # Keep every native member byte and the registered identity; change only the ZIP comment.
    content = io.BytesIO(original.read_bytes())
    with zipfile.ZipFile(content, "a") as packet:
        packet.comment = b"Turn E qualification: changed archive comment"
    data = content.getvalue()
    changed.write_bytes(data)
    digest = sha256(data)
    check(case, "changed-digest", True, digest != sha256(original.read_bytes()))
    result = check_ingest(case, receiver, changed, "REJECTED_SOURCE_INTEGRITY", 2)
    check(case, "packet-sha256", digest, pick(result, "packet", "sha256"))


def challenge(case, receiver, packet_dir, supplied):
    try:
        pin = json.loads((HOME_DIR / "challenge.json").read_text(encoding="utf-8"))
        identity = {key: pin[key] for key in ("archive", "archive_sha256", "revision", "schema")}
        if sha256(canonical(identity)) != CHALLENGE_IDENTITY_SHA256:
            raise ValueError
        name = pin["archive"]
        metadata = {"schema": pin["schema"], "revision": pin["revision"], "sha256": pin["archive_sha256"]}
    except (KeyError, OSError, TypeError, ValueError):
        case_error(case, "reference challenge release pin unavailable or invalid")
        return
    path = packet_dir / name
    source = supplied if supplied is not None else HOME_DIR / "fixtures" / name
    if stage_packet(case, source, path, metadata["sha256"]):
        result = check_ingest(case, receiver, path, "HELD_UNSUPPORTED_REVISION", 0, use_stdin=True)
        check_identity(case, result, metadata)


def run(receiver, originals, supplied_challenge=None):
    cases = {name: {"status": "BLOCKED", "checks": {}} for name in CASE_IDS}
    receipt = {"format": "cco.turn-e.candidate-qualification.v1", "candidate_commit": CANDIDATE_COMMIT,
               "candidate_tree": CANDIDATE_TREE, "candidate_manifest_sha256": MANIFEST_SHA256,
               "authenticated_files": 0, "standing": "INFORMATION_ONLY", "authority_effect": "NONE",
               "cases": cases}
    with tempfile.TemporaryDirectory(prefix="cco-qualify-") as workspace:
        clean = Path(workspace) / "receiver"
        packets = Path(workspace) / "packets"
        packets.mkdir()
        candidate = cases["candidate"]
        try:
            pin = stage_candidate(receiver, clean)
        except ValueError as error:
            case_error(candidate, str(error))
            for name in CASE_IDS[1:]:
                cases[name]["reason"] = "candidate authentication failed"
        else:
            candidate["status"] = "PASS"
            receipt["authenticated_files"] = len(pin["files_sha256"])
            check(candidate, "commit", CANDIDATE_COMMIT, pin["commit"])
            check(candidate, "tree", CANDIDATE_TREE, pin["tree"])
            check(candidate, "verified-file-count", 68, receipt["authenticated_files"])
            for name in CASE_IDS[1:]:
                case = cases[name]
                case["status"] = "PASS"
                try:
                    if name in ORIGINAL_IDS:
                        metadata = pin["originals"][name]
                        path = packets / metadata["archive"]
                        if stage_packet(case, originals / metadata["archive"], path, metadata["sha256"]):
                            historical(case, clean, path, name, metadata)
                    elif name == "changed-known":
                        original = packets / pin["originals"]["T4-R003"]["archive"]
                        if not original.exists():
                            case.update(status="BLOCKED", reason="pinned Turn 4 original unavailable")
                        else:
                            changed_known(case, clean, original, packets / "changed-known.zip")
                    elif name == "source-absent":
                        check_ingest(case, clean, packets / "absent.zip", "SOURCE_UNAVAILABLE", 2)
                    else:
                        challenge(case, clean, packets, supplied_challenge)
                except ValueError as error:
                    case_error(case, str(error))
                except (OSError, zipfile.BadZipFile):
                    case_error(case, "could not stage or read the case data")
    receipt["summary"] = {s.lower(): sum(c["status"] == s for c in cases.values())
                          for s in ("PASS", "FAIL", "BLOCKED")}
    receipt["status"] = "PASS" if receipt["summary"]["pass"] == len(cases) else "FAIL"
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receiver", type=Path, required=True, help="root of the frozen Turn D source tree")
    parser.add_argument("--originals", type=Path, required=True, help="directory with the four original compiler ZIPs")
    parser.add_argument("--challenge", type=Path, help="reference producer ZIP (defaults to the release fixture)")
    args = parser.parse_args()
    receipt = run(args.receiver, args.originals, args.challenge)
    output = json.dumps(receipt, ensure_ascii=True, indent=2, sort_keys=True, allow_nan=False)
    sys.stdout.buffer.write(output.encode("ascii") + b"\n")
    return 0 if receipt["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
