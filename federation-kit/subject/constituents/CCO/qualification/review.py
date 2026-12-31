"""Repeat the bounded Turn E review using a pinned receiver and original evidence."""
import argparse
import hashlib
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import BadZipFile, ZipFile

from reference_producer import build_packet
from run import stage_candidate


HERE = Path(__file__).resolve().parent
SNAPSHOT_SHA256 = "7f1b1b630c78feed9ec21d0019bc4416831df61c179ab535e148f76cd62614b5"
SOURCE_READBACK = "6c99312c34450274dca79e88f62c100c5dd7934b7cd5d7f8e64a69bb01d516bc"
ABI = "cco.reviewer.v1"


def check(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_bytes())


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def verified_json(path, digest):
    raw = path.read_bytes()
    check(sha(raw) == digest, f"Digest mismatch for {path.name}")
    return json.loads(raw)


def resolve(obj, pointer):
    if pointer == "":
        return obj
    check(pointer.startswith("/"), "Invalid native field pointer")
    for token in pointer[1:].split("/"):
        key = token.replace("~1", "/").replace("~0", "~")
        obj = obj[int(key)] if isinstance(obj, list) else obj[key]
    return obj


def native_observations(archive_path, packet):
    raw_archive = archive_path.read_bytes()
    check(sha(raw_archive) == packet["archive_sha256"], "Original archive digest mismatch")
    checked = {}
    with ZipFile(BytesIO(raw_archive)) as archive:
        for row in packet["observations"]:
            raw = archive.read(row["member"])
            if "pointer" in row:
                value = resolve(json.loads(raw), row["pointer"])
            else:
                line = raw.decode("utf-8").splitlines()[row["line"] - 1]
                value = line[row["start"]:row["start"] + len(row["value"])]
            check(canonical(value) == canonical(row["value"]), f"Source mismatch for {row['id']}")
            check(row["id"] not in checked, "Duplicate review observation ID")
            checked[row["id"]] = value
    return checked


def candidate_query(staged, request):
    proc = subprocess.run([sys.executable, "-E", "-s", "-B", "cco.py", "request", "-"], cwd=staged,
                          input=canonical(request).encode("utf-8"), capture_output=True)
    check(proc.returncode == 0, "Verified candidate failed a required request")
    return json.loads(proc.stdout)


def compare_native(staged, pins, originals, source_review, crosswalk):
    pairs = []
    total_observations = 0
    covered = set()
    for producer, packet in sorted(source_review["packets"].items()):
        pin = next(p for p in pins["originals"].values() if p["sha256"] == packet["archive_sha256"])
        path = originals / pin["archive"]
        observations = native_observations(path, packet)
        total_observations += len(observations)
        result = candidate_query(staged, {"abi": "cco.receiver.v1", "op": "ingest", "packet": str(path), "edition": "r002"})
        check(sha(canonical(result).encode("utf-8")) == pin["ingest_sha256"], "Candidate result changed")
        by_id = {row["id"]: row for row in packet["findings"]}
        matched = set()
        for case, reviewer_id, finding_id, assessment in crosswalk["rows"]:
            if case != producer:
                continue
            source = by_id[reviewer_id]
            finding = result["judgments"][finding_id]
            check(reviewer_id not in matched and finding_id not in covered, "Duplicate crosswalk entry")
            matched.add(reviewer_id)
            covered.add(finding_id)
            check(source["observation_ids"] and set(source["observation_ids"]) <= set(observations), "Unbound review citation")
            check(source["disposition"] == finding["disposition"], f"Disposition disagreement at {finding_id}")
            if source["disposition"] == "HELD":
                check(source["missing_premise"] and finding["missing_premise"], f"Missing hold explanation at {finding_id}")
            pairs.append({"candidate_id": finding_id, "reviewer_id": reviewer_id, "disposition": finding["disposition"],
                          "source_claim": source["claim"], "candidate_claim": finding["claim"],
                          "source_missing_premise": source["missing_premise"], "candidate_missing_premise": finding["missing_premise"],
                          "source_observation_ids": source["observation_ids"], "assessment": assessment})
        check(matched == set(by_id) and set(result["judgments"]) <= covered, "Incomplete review pairing")
    check(len(pairs) == len(crosswalk["rows"]) == 12, "Incomplete source review")
    return {"status": "PASS", "review_sha256": SOURCE_READBACK, "observations_verified": total_observations,
            "pairs": pairs, "held": [row["candidate_id"] for row in pairs if row["disposition"] == "HELD"]}


def verify_supplement(pins, originals):
    digest = "4daf95fb8399c9787c53e98c053958574cf833fec9b6e801b37485558353bcb7"
    packet = verified_json(HERE/"ledger-supplement.json", digest)
    path = originals/pins["originals"]["T2-R001"]["archive"]
    obs = native_observations(path, packet)
    raw = path.read_bytes()
    check(sha(raw) == packet["archive_sha256"], "Original ledger packet digest mismatch")
    with ZipFile(BytesIO(raw)) as archive:
        member = next(row["member"] for row in packet["observations"] if row["id"] == "first-permit-comparison")
        rows = json.loads(archive.read(member))
    permit_labels = {r["label"] for r in rows if r["label"].startswith("permit:")}
    check(len(permit_labels) == obs["commitment-permit-role"] == 23 and obs["executor-consumed"] == 41,
          "Ledger supplement count disagreement")
    return {"status":"PASS", "sha256":digest, "observations_verified":len(obs),
            "distinct_permit_comparisons":len(permit_labels), "conclusion":packet["conclusion"]}


def check_native_lanes(pins, originals):
    path = originals/pins["originals"]["T6-R002"]["archive"]
    count = 0
    raw = path.read_bytes()
    check(sha(raw) == pins["originals"]["T6-R002"]["sha256"], "Original corpus packet digest mismatch")
    with ZipFile(BytesIO(raw)) as archive:
        cases = json.loads(archive.read("cases.json"))
    for case in cases:
        expected = case["expected"]
        if "output_hex" in expected:
            data = bytes.fromhex(expected["output_hex"])
            predicted = {"status":expected["status"], "bytes":len(data), "sha256":sha(data)}
        else:
            predicted = expected
        check(case["match"] is True and set(case["native"]) == {"clang","direct","gcc","reconstructed"},
              "Wrong native lane roster or case standing")
        for value in case["native"].values():
            check(canonical(value) == canonical(predicted), "Native lane result differs from expectation")
            count += 1
    return {"cases_checked":len(cases), "recorded_lane_outcomes_checked":count, "workloads_executed":0}


def reference_challenge(staged, manifest, archive_path):
    check(sha((HERE / "reference_producer.py").read_bytes()) == manifest["producer_sha256"], "Producer hash mismatch")
    check(sha((HERE / "protocol.json").read_bytes()) == manifest["protocol_sha256"], "Protocol hash mismatch")
    raw = archive_path.read_bytes()
    check(sha(raw) == manifest["archive_sha256"], "Reserved archive hash mismatch")
    check(raw == build_packet(manifest["seed"], subject=manifest["subject"]), "Producer rebuild mismatch")
    with ZipFile(BytesIO(raw)) as archive:
        rows = json.loads(archive.read("cases.json"))["records"]
    expected = {"carry": ("within_budget", "SATISFIED"), "spill": ("budget_exceeded", "REFUSED"), "await": ("size_unknown", "HELD")}
    check([r["id"] for r in rows] == list(expected), "Unexpected challenge record roster")
    outcomes = []
    for i, row in enumerate(rows):
        parts = row["part_bytes"]
        check(isinstance(parts, list) and parts and all(x is None or type(x) is int and x >= 0 for x in parts),
              "Unrecognized reference quantity")
        total = None if None in parts else sum(parts)
        check(canonical(total) == canonical(row["total_bytes"]), "Producer total differs from observed parts")
        label = "size_unknown" if total is None else ("within_budget" if total <= row["ceiling_bytes"] else "budget_exceeded")
        check(label == row["assessment"] == expected[row["id"]][0], "Producer native status mismatch")
        scope = {"subject":manifest["subject"], "revision":manifest["revision"], "stage":"reference-batch-bytes",
                 "unit":"byte", "attempt":row["id"]}
        coordinate = f"cases.json#/records/{i}/total_bytes"
        facts = [] if total is None else [{"kind":"OBSERVATION", "value":total, "scope":scope,
                                            "source": manifest["archive_sha256"] + "/" + coordinate}]
        case = {"abi":"cco.resource.v1", "profile":"byte-ceiling.v1",
                "resource":{"id":scope["subject"], "revision":scope["revision"], "stage":scope["stage"],
                            "unit":"byte", "ceiling":row["ceiling_bytes"]},
                "steps":[{"operation":"check_bytes", "attempt":scope["attempt"], "actor":"qualification-reviewer",
                          "authority":"GRANTED", "accepted_assumptions":[], "facts":facts}]}
        result = candidate_query(staged, case)
        outcome = result["outcomes"][0]
        check(outcome["disposition"] == expected[row["id"]][1], "Resource judgment mismatch")
        outcomes.append({"record":row["id"], "coordinate":coordinate, "ceiling_bytes":row["ceiling_bytes"],
                         "measured_bytes":total, "native_assessment":label, "resource_code":outcome["code"],
                         "resource_disposition":outcome["disposition"], "missing_premise":outcome["missing_premise"],
                         "resource_result_sha256":sha(canonical(result).encode("utf-8"))})
    return {"status":"PASS", "archive_sha256":manifest["archive_sha256"], "seed":manifest["seed"],
            "rebuilt_byte_identically":True, "scope":"Explicit translation to the existing resource ABI with a modeled grant.",
            "records":outcomes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--originals", type=Path, default=HERE.parent/"originals")
    parser.add_argument("--receiver", type=Path, help="Directory containing the exact Turn D files. Defaults to the included D snapshot.")
    args = parser.parse_args()
    originals = args.originals.resolve()
    report = {"abi":ABI, "standing":"INFORMATION_ONLY", "authority_effect":"NONE", "status":"FAIL"}
    try:
        with tempfile.TemporaryDirectory() as temp:
            tmp = Path(temp)
            if args.receiver:
                candidate = args.receiver.resolve()
            else:
                snapshot = HERE/"fixtures/receiver-turn-d.zip"
                frozen_bytes = snapshot.read_bytes()
                check(sha(frozen_bytes) == SNAPSHOT_SHA256, "Frozen candidate ZIP digest mismatch")
                with ZipFile(BytesIO(frozen_bytes)) as archive:
                    archive.extractall(tmp/"input")
                candidate = tmp/"input/cco-workbench"
            manifest = read(HERE/"challenge.json")
            archive_path = HERE/"fixtures"/manifest["archive"]
            cmd = [sys.executable,"-E","-s","-B",str(HERE/"run.py"),"--receiver",str(candidate),"--originals",str(originals),
                   "--challenge",str(archive_path)]
            proc = subprocess.run(cmd,capture_output=True)
            blackbox = json.loads(proc.stdout)
            report["receiver_qualification"] = blackbox
            check(proc.returncode == 0 and blackbox["status"] == "PASS", "Receiver qualification incomplete or failed")
            staged = tmp/"candidate"
            pins = stage_candidate(candidate,staged)
            report["candidate_commit"] = pins["commit"]
            report["source_readback"] = compare_native(staged,pins,originals,verified_json(HERE/"source-review.json",SOURCE_READBACK),
                                                      read(HERE/"crosswalk.json"))
            report["ledger_supplement"] = verify_supplement(pins,originals)
            report["native_corpus_recount"] = check_native_lanes(pins,originals)
            report["reserved_resource_cases"] = reference_challenge(staged,manifest,archive_path)
            report["outstanding"] = read(HERE/"outstanding.json")["obligations"]
            report["status"] = "PASS"
    except (ValueError, OSError, KeyError, IndexError, StopIteration, BadZipFile, subprocess.SubprocessError) as error:
        report["error"] = str(error)
    print(canonical(report))
    return 0 if report["status"] == "PASS" else 2


if __name__ == "__main__":
    sys.exit(main())
