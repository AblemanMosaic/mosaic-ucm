"""Recompute the frozen Turn F engineering readback from two checkouts and an evidence ZIP."""
import argparse
import hashlib
import json
import struct
import subprocess
from pathlib import Path
from zipfile import ZipFile


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify(condition, label):
    if not condition:
        raise ValueError(label)


def git_blob(repo, commit, path):
    return subprocess.check_output(["git", "-C", str(repo), "show", f"{commit}:{path}"])


def describe(data):
    return {"bytes": len(data), "sha256": digest(data)}


def describe_link_result(output, request):
    magic, ordinal, token, imports, size = struct.unpack_from("<8s4Q", output)
    verify(magic == b"MCCTLNK1", "link result marker")
    verify(len(output) == 40 + size + 32 * imports, "declared link result length")
    verify(output[40:40+size] == request, "single-object canonical request differs")
    verify(request[:8] == b"MCCTREQ1", "request marker")
    module, function, count, object_size = struct.unpack_from("<32s32s2Q", request, 8)
    verify(count == 1 and len(request) == 88 + object_size, "single-object request shape")
    verify(request[88:96] == b"MCCTOBJ1", "object marker")
    obj_header = struct.unpack_from("<8s32s6Q", request, 88)
    verify(obj_header[1] == module, "entry module and object header")
    name_end = lambda value: value.rstrip(b"\0").decode("ascii")
    definition = struct.unpack_from("<32s32s22Q", request, 88 + 88)
    verify(definition[:4] == (module, function, 1, 1) and definition[7] == token and ordinal == 1,
           "linked entry and exported object definition")
    return {"magic": magic.decode(), "entry_module_ordinal": ordinal, "entry_function_token": token,
            "entry_module": name_end(module), "entry_function": name_end(function),
            "import_rows": imports, "canonical_request_bytes": size, "object_count": count,
            "object_bytes": object_size, "canonical_request_matches_exact_subject": True,
            "entry_matches_exported_object_definition": True}


def readback(workbench, native, archival):
    exchange = workbench / "integration/exchange"
    obligation_bytes = (exchange / "obligation.json").read_bytes()
    occurrence_bytes = (exchange / "occurrence.json").read_bytes()
    frozen = "68f18e69327bd088f8fa59f0c421b2104adadec3"
    verify(git_blob(workbench, frozen, "integration/exchange/obligation.json")
           == obligation_bytes, "frozen Git obligation")
    obligation = json.loads(obligation_bytes)
    occurrence = json.loads(occurrence_bytes)
    verify(occurrence["obligation_sha256"] == digest(obligation_bytes), "occurrence binding")
    firm = obligation["producer"]
    commit = firm["commit"]
    verify(commit == occurrence["producer_commit"], "source commit binding")
    verify(digest(archival.read_bytes()) == firm["source_archive_sha256"], "archive digest")
    for name, expected_hash in firm["source_files"].items():
        verify(digest(git_blob(native, commit, name)) == expected_hash, name)
    abi_bytes = git_blob(native, commit, "spec/maturity4r3-abi.json")
    verify(abi_bytes == (exchange / firm["abi"]["path"]).read_bytes(), "Git ABI bytes")
    verify(digest(abi_bytes) == firm["abi"]["sha256"] == occurrence["abi_sha256"], "ABI digest")
    abi = json.loads(abi_bytes)
    limit = abi["lanes"]["link"]["limits"]["input_max"]
    verify(limit == obligation["input_max_bytes"], "input ceiling")
    with ZipFile(archival) as archive:
        prefix = "MCCT-MATURITY-T4-R003-EVIDENCE/"
        for role, member in (("executable", "link/direct/entry.elf"), ("build", "link/direct/build.json"),
                             ("image", "link/image.json")):
            original = archive.read(prefix + member)
            verify(original == (exchange / firm[role]["path"]).read_bytes(), role)
            verify(digest(original) == firm[role]["sha256"], role + " digest")
        verify(occurrence["producer_executable_sha256"] == firm["executable"]["sha256"], "ELF binding")
        records = archive.read(prefix + "cases.json")
        verify(digest(records) == firm["original_cases_sha256"], "original case records")
        original_cases = json.loads(records)
        judgments = []
        verify(len(occurrence["cases"]) == len(obligation["cases"]) == 2, "case roster")
        verify(len({r["attempt_id"] for r in occurrence["cases"]}) == 2, "distinct attempts")
        for case, actual in zip(obligation["cases"], occurrence["cases"]):
            case_id = case["id"]
            original = original_cases[case["original_case_array_index"]]
            verify(case_id == actual["id"] == original["id"] and original["lane"] == "link",
                   "case identity")
            verify(case["attempt_id"] == actual["attempt_id"], "attempt identity")
            stdin = (exchange / case["subject"]["path"]).read_bytes()
            verify(describe(stdin) == original["input"], "input matches archived digest and length")
            verify(digest(stdin) == actual["subject_sha256"] == case["subject"]["sha256"], "input binding")
            verify(stdin == archive.read(prefix + "blobs/" + digest(stdin)), "original subject bytes")
            streams = {}
            for stream in ("stdout", "stderr"):
                path = f"observations/{case_id}/{stream}.bin"
                verify(actual[stream]["path"] == path, "capture path")
                streams[stream] = (exchange / path).read_bytes()
                verify(digest(streams[stream]) == actual[stream]["sha256"], "capture digest")
            out, err = streams["stdout"], streams["stderr"]
            exit_code = actual["exit_code"]
            result = {"id": case_id, "attempt_id": case["attempt_id"], "subject": describe(stdin),
                      "stdout": describe(out), "stderr": describe(err), "exit_code": exit_code}
            if case_id == "one":
                verify(exit_code == 0 and not err, "ordinary native result")
                result["linked_structure"] = describe_link_result(out, stdin)
                verify(out == archive.read(prefix + "blobs/" + original["expected"]["sha256"]),
                       "all linked result bytes as archived")
                interpreted = {"status": "COMPUTED", **describe(out)}
                result["archive_result_equal_byte_for_byte"] = True
            elif case_id == "aggregate_input_boundary":
                verify(exit_code == 1 and not out and not err, "direct runtime stop 1")
                verify(len(stdin) > limit, "subject is over the programmed input limit")
                interpreted = {"status": "INPUT_REFUSED", "reason": "INPUT_LIMIT"}
                result["exceeds_input_limit_by_bytes"] = len(stdin) - limit
                result["enforcement_attribution"] = ("Inferred from the verified runtime's bounded read "
                                                    "before compute, exit mapping, and the bound subject.")
            else:
                raise ValueError("unrecognized case")
            verify(interpreted == original["expected"] == case["expect"]["native"]
                   and exit_code == case["expect"]["exit_code"], "comparison to frozen prediction")
            result["reconstructed_native_outcome"] = interpreted
            result["result"] = "AGREES_WITH_FROZEN_PREDICTION"
            judgments.append(result)
    return {"format": "cco.turn-f.independent-engineering-readback.v1",
            "role": "Separate local evidence reader in the same operator domain",
            "method": ("Recomputed from original case bytes, verified native ABI and sources, raw "
                       "stdout and stderr, and the recorded process exit. No receiver findings or "
                       "producer verdict files were read. The operator announced overall agreement "
                       "when providing the capture location. This is an independent calculation, "
                       "not an outcome-blinded trial or external acceptance."),
            "obligation_commit": frozen, "obligation_sha256": digest(obligation_bytes),
            "occurrence_sha256": digest(occurrence_bytes), "closure_sha256": obligation["closure_sha256"],
            "compiler_commit": commit, "native_abi": firm["execution_abi"],
            "abi_sha256": digest(abi_bytes), "executable_sha256": firm["executable"]["sha256"],
            "archive_sha256": firm["source_archive_sha256"], "entry": firm["entry"],
            "input_limit_bytes": limit, "cases": judgments, "standing": "INFORMATION_ONLY",
            "authority_effect": "NONE", "boundary": ("Two fixed request frames, one fresh native "
                "process capture for each. Process identity and exits use the operator record. "
                "Physical RAM pressure, general linker correctness, provider or UGK enforcement "
                "and independent release admission remain unmeasured or unestablished.")}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workbench", type=Path, required=True, help="CCO workbench Git checkout")
    parser.add_argument("--compiler", type=Path, required=True, help="Mosaic compiler Git checkout")
    parser.add_argument("--archive", type=Path, required=True, help="T4 R003 original evidence ZIP")
    args = parser.parse_args()
    print(json.dumps(readback(args.workbench.resolve(), args.compiler.resolve(), args.archive.resolve()), indent=2))
