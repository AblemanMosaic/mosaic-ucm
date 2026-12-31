"""Reconstruct the Turn F engineering receipt from sealed local evidence."""
import hashlib
import json
from pathlib import Path
import sys

from receiver import member, receive

HERE = Path(__file__).resolve().parent
EXCHANGE = HERE / "exchange"
OBLIGATION = "66f4814a114327aa9dd87967f5c801459c6e57c7ae8f3c2ea6accf973e1b0563"
OCCURRENCE = "2ee5882a0d38ec22621ad8fe6f7cb8cebb271a90e47033a51906fad73f23b350"
READER = "1f77776bebb299a43b6aa29735cbda337637b099744623990dd59c57baa6e144"


CAPTURE_SHA256 = "317365f334b8fdc7e203de44f40c60533a175086ba006065ceded3ec06bd52e1"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def check(condition, label):
    if not condition:
        raise ValueError(label)


def local_root(kind, value):
    # Version and kind are part of the hashed UTF-8 representation.
    payload = ["cco.turn-f.identity.v1", kind, value]
    return sha(json.dumps(payload, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode())


def by_id(rows):
    indexed = {row["id"]: row for row in rows}
    check(len(rows) == len(indexed), "duplicate case identifier")
    return indexed


def reconstruct():
    member(HERE, {"path": "provenance/operator-capture.py.txt", "sha256": CAPTURE_SHA256})
    result = receive(EXCHANGE, OBLIGATION, OCCURRENCE)
    check(result["status"] == "MATCHED", "receiver verdict: " + result["status"])
    obligation = json.loads(member(EXCHANGE, {"path": "obligation.json", "sha256": OBLIGATION}))
    occurrence = json.loads(member(EXCHANGE, {"path": "occurrence.json", "sha256": OCCURRENCE}))
    readback = json.loads(member(HERE, {"path": "independent-readback.json", "sha256": READER}))
    oracle = json.loads(member(EXCHANGE, occurrence["producer_readback"]))
    producer = obligation["producer"]
    check(oracle["obligation_sha256"] == readback["obligation_sha256"] == OBLIGATION, "readback obligation")
    check(readback["occurrence_sha256"] == OCCURRENCE, "independent occurrence")
    check(oracle["producer_commit"] == readback["compiler_commit"] == producer["commit"], "compiler revision")

    native = by_id(oracle["cases"])
    reader = by_id(readback["cases"])
    findings = by_id(result["cases"])
    observations = by_id(occurrence["cases"])
    check(native.keys() == reader.keys() == findings.keys() == observations.keys(), "case roster")
    frames = []
    subjects = []
    for case in obligation["cases"]:
        key = case["id"]
        seen, separate, finding = native[key], reader[key], findings[key]
        observed = finding["native_observed"]
        check(seen["attempt_id"] == separate["attempt_id"] == finding["attempt_id"] == case["attempt_id"],
              "attempt identity: " + key)
        check(case["subject"]["sha256"] == seen["subject_sha256"] == separate["subject"]["sha256"],
              "subject identity: " + key)
        check(seen["full_native_result_equals_hosted_reference"] is True and
              seen["native"] == seen["hosted_reference"] == observed == separate["reconstructed_native_outcome"],
              "producer, receiver and separate reader comparison: " + key)
        check(observed == case["expect"]["native"] and finding["disposition"] == "MATCHED", "expectation: " + key)
        for stream in ("stdout", "stderr"):
            check(separate[stream]["sha256"] == observations[key][stream]["sha256"] and
                  separate[stream]["bytes"] == finding["stream_bytes"][stream], "stream comparison: " + key)
        check(separate["exit_code"] == finding["exit_code"], "exit status: " + key)
        subjects.append({"id": key, "sha256": case["subject"]["sha256"]})
        frames.append({"id": key, "attempt_id": case["attempt_id"], "subject": separate["subject"],
                       "exit_code": finding["exit_code"], "streams": finding["stream_bytes"],
                       "native": observed, "cco_disposition": finding["disposition"],
                       "independent_reader": separate["result"]})

    code_digest = sha((HERE / "receiver.py").read_bytes())
    identities = {
        "subject": local_root("subject", [producer["commit"], producer["executable"]["sha256"], subjects]),
        "correspondence": local_root("correspondence", [OBLIGATION, producer["abi"]["sha256"],
                                                       obligation["closure_sha256"], code_digest]),
        "occurrence": local_root("occurrence", OCCURRENCE),
    }
    return {"format": "cco.turn-f.engineering-receipt.v1", "status": "MATCHED",
            "standing": result["standing"], "authority_effect": result["authority_effect"],
            "freeze_git_commit": readback["obligation_commit"], "compiler_git_commit": producer["commit"],
            "original_recorder_sha256": CAPTURE_SHA256, "rule": obligation["rule"], "execution_abi": producer["execution_abi"],
            "receiver_abi": result["abi"], "receiver_sha256": code_digest,
            "frozen_obligation_sha256": OBLIGATION, "fresh_occurrence_sha256": OCCURRENCE,
            "producer_readback_sha256": occurrence["producer_readback"]["sha256"],
            "independent_readback_sha256": READER, "closure_sha256": obligation["closure_sha256"],
            "input_max_bytes": obligation["input_max_bytes"], "workbench_local_roots": identities,
            "cases": frames, "held": obligation["evidence_boundary"]["held"],
            "review_domain": "Separate compiler, receiver and source-reading roles in one local engineering session."}


def main():
    try:
        report = reconstruct()
        expected = json.loads((HERE.parent / "receipts" / "turn-f.json").read_bytes())
        check(report == expected, "reconstructed receipt differs from the published edition")
    except (KeyError, OSError, TypeError, ValueError) as error:
        print(f"Turn F verification failed: {error}", file=sys.stderr)
        return 1
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
