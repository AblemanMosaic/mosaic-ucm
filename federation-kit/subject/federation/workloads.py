#!/usr/bin/env python3
"""Plan, run and verify the two private UCM federation workloads."""
import argparse
import copy
import json
import platform
import sys
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path

import lifecycle
import orchestrate
import provider_catalog
import provider_link
import ucm02 as u


ROOT = Path(__file__).resolve().parent
DIST = ROOT.parent
EDITION = "UCM02.T5.R001"
JOURNAL = "s4b-journal"
LINK = "link-frame"
BOUND = orchestrate.BOUND
SOURCE_PARENT = "e79a0009006f538e2d1593702647aa5092b09c07"


def write(path, value):
    with path.open("xb") as handle:
        handle.write(u.canonical(value))


def read(path):
    return u.decode(path.read_bytes())


def routes(distribution):
    return {**provider_catalog.catalog(distribution),
            "mcct.link-with-byte-ceiling": provider_link.provider_contract()}


class LinkProfile:
    execute = staticmethod(provider_link.execute)

    def plan(self, parameters):
        u.require(set(parameters) == {"framed_input_bytes_max"}, "Expected the framed-input ceiling")
        node = provider_link.make_node(parameters["framed_input_bytes_max"])
        u.require(orchestrate.exact(node["provider"], provider_link.provider_contract()), "Link route mismatch")
        return {"nodes": [node], "subject": node["subject"]}


class JournalProfile:
    def __init__(self, inputs, work, distribution):
        u.require(inputs is not None, "The journal needs the original pinned inputs directory")
        self.backend = lifecycle.Lifecycle(inputs, work)
        self.route_catalog = provider_catalog.catalog(distribution)

    def plan(self, parameters):
        u.require(parameters == {}, "The recorded journal has no variable parameters")
        inherited = self.backend.plan()
        predecessor = inherited.pop("plan_root")
        for node in inherited["nodes"]:
            node["provider"] = self.route_catalog[node["operation"]]
            node.pop("attempt_id")
            node["attempt_id"] = orchestrate.root("UCM02.T5.PLAN_SLOT.V1", node)
        inherited["journal_recipe_root"] = predecessor
        return inherited

    def execute(self, node, plan, out, recorded=None, prior=None):
        return self.backend.execute(node, plan, out, recorded, prior)


def profile_for(name, inputs, work, distribution):
    u.require(name in (JOURNAL, LINK), "Unknown workload")
    if name == JOURNAL:
        return JournalProfile(inputs, work, distribution)
    return LinkProfile()


def make_plan(profile, name, parameters):
    body = profile.plan(parameters)
    gates = [g["id"] for g in u.spec("release-gates.json")["gates"]]
    u.require(body.get("external_holds", gates) == gates, "Historical hold roster changed")
    body.update(schema="ucm02.workload.plan.v1", edition=EDITION, workload=name,
                parameters=parameters, external_holds=gates, source_parent=SOURCE_PARENT,
                source_manifest=orchestrate.source_manifest(), **BOUND)
    return {**body, "plan_root": orchestrate.root("UCM02.T5.PLAN.V1", body)}


def start_record(plan):
    return {"schema": "ucm02.workload.start.v1", "run_id": str(uuid.uuid4()),
            "plan_root": plan["plan_root"], "started_utc": datetime.now(timezone.utc).isoformat(),
            "host": {"system": platform.system(), "machine": platform.machine()},
            "execution_scope": "EXPLICIT_LOCAL_FIXTURE_ONLY", **BOUND}


def validate_start(start, plan):
    u.require(start["schema"] == "ucm02.workload.start.v1" and
              start["plan_root"] == plan["plan_root"], "Start record and plan differ")
    run_id = uuid.UUID(start["run_id"])
    u.require(run_id.version == 4 and str(run_id) == start["run_id"], "Invalid run identity")
    u.require(datetime.fromisoformat(start["started_utc"]).utcoffset() == timezone.utc.utcoffset(None),
              "Expected UTC start time")
    u.require(start.get("execution_scope") == "EXPLICIT_LOCAL_FIXTURE_ONLY" and
              all(start.get(k) == v for k, v in BOUND.items()), "Start exceeds evidence scope")


def invocation(run_id, slot):
    return orchestrate.root("UCM02.T5.INVOCATION.V1", {"run_id": run_id, "slot_id": slot})


class Dispatcher:
    """Attach a run-bound identity at entry to a provider, including on passive replay."""
    def __init__(self, profile, run_id):
        self.profile = profile
        self.run_id = run_id

    def execute(self, node, plan, out, recorded, prior):
        slot = node["attempt_id"]
        fresh_id = invocation(self.run_id, slot)
        if recorded is not None:
            u.require(recorded.get("invocation_id") == fresh_id, "Invocation identity differs")
        runtime_node = dict(node, invocation_id=fresh_id)
        result = self.profile.execute(runtime_node, plan, out, recorded, prior)
        u.require(result["id"] == node["id"] and result["attempt_id"] == slot, "Provider changed slot identity")
        result["invocation_id"] = fresh_id
        return result


def reconstruct(profile, plan, start, out, records=None):
    validate_start(start, plan)
    by_id = None if records is None else {r["id"]: r for r in records}
    if by_id is not None:
        u.require(len(by_id) == len(records) and set(by_id) == {n["id"] for n in plan["nodes"]},
                  "Recorded operation roster differs")
    rows = lifecycle.schedule(Dispatcher(profile, start["run_id"]), plan, out, by_id)
    nodes = {n["id"]: n for n in plan["nodes"]}
    expected_status = {}
    for row in rows:
        node = nodes[row["id"]]
        slot = node["attempt_id"]
        effect = node["effect"]
        expected_status[node["id"]] = {"EXTERNAL_AUTHORITY": "HELD",
                                       "EXTERNAL_EFFECT": "DEPENDENCY_HELD"}.get(effect, "MATCHED")
        row["slot_id"] = slot
        row["decision_id"] = orchestrate.root("UCM02.T5.DECISION.V1", [start["run_id"], slot])
        if row["status"] in ("HELD", "DEPENDENCY_HELD"):
            row.setdefault("invocation_id", None)
        elif row["status"] == "PROVIDER_FAILURE":
            row["invocation_id"] = invocation(start["run_id"], slot)
        u.require(row["id"] == node["id"] and row["attempt_id"] == slot, "Provider identity mismatch")
    passed = all(row["status"] == expected_status[row["id"]] for row in rows)
    body = {"schema": "ucm02.workload.occurrence.v1", "edition": EDITION, "workload": plan["workload"],
            "plan_root": plan["plan_root"], "start": start, "rows": rows, "external_holds": plan["external_holds"],
            "status": "MATCHED_WITH_EXTERNAL_HOLDS" if passed else "HELD_WORKLOAD", **BOUND}
    return {**body, "occurrence_root": orchestrate.root("UCM02.T5.OCCURRENCE.V1", body)}


def plan_from_file(path, inputs, work, distribution):
    document = read(path)
    profile = profile_for(document["workload"], inputs, work, distribution)
    plan = make_plan(profile, document["workload"], document["parameters"])
    u.require(path.read_bytes() == u.canonical(plan), "Plan differs from exact source reconstruction")
    return profile, plan


def run_occurrence(profile, plan, out):
    out.mkdir(parents=True, exist_ok=False)
    start = start_record(plan)
    write(out / "plan.json", plan)
    write(out / "start.json", start)
    result = reconstruct(profile, plan, start, out)
    write(out / "occurrence.json", result)
    lifecycle.seal(out)
    return result


def verify_occurrence(profile, plan, out, expected_root=None):
    files = lifecycle.exactfiles(out)
    u.verify_manifest(files)
    u.require(files["plan.json"] == u.canonical(plan), "Recorded plan differs")
    stored = u.decode(files["occurrence.json"])
    if expected_root is not None:
        u.require(stored["occurrence_root"] == expected_root, "External occurrence pin differs")
    evidence_files = {"plan.json", "start.json", "occurrence.json", "SHA256SUMS"}
    allowed = evidence_files | ({"rehearsal/" + n for n in lifecycle.exactfiles(out / "rehearsal")}
                                if plan["workload"] == JOURNAL else set())
    u.require(set(files) == allowed, "Unexpected file in the occurrence")
    result = reconstruct(profile, plan, u.decode(files["start.json"]), out, stored["rows"])
    u.require(files["occurrence.json"] == u.canonical(result), "Evidence replay disagreed")
    return result


def summary(result):
    return {key: result[key] for key in ("edition", "workload", "plan_root", "occurrence_root", "status",
                                         "authority_effect", "live_effect_grants", "obligations_discharged")} | {
        "run_id": result["start"]["run_id"], "nodes": len(result["rows"]),
        "matched": sum(row["status"] == "MATCHED" for row in result["rows"]),
        "external_holds": len(result["external_holds"])}


def compare(left, right, distribution):
    plans, receipts = [], []
    for folder in (left, right):
        with tempfile.TemporaryDirectory() as tmp:
            path = folder / "plan.json"
            u.require(read(path)["workload"] == LINK, "Paired check expects link-frame")
            profile, plan = plan_from_file(path, None, Path(tmp), distribution)
            receipt = verify_occurrence(profile, plan, folder)
            u.require(receipt["status"] == "MATCHED_WITH_EXTERNAL_HOLDS", "Unexpected workload result")
            plans.append(plan)
            receipts.append(receipt)
    low, high = sorted(range(2), key=lambda i: plans[i]["parameters"]["framed_input_bytes_max"])
    rows = [r["rows"][0] for r in receipts]
    def controls(p):
        # The only exogenous parameter is the inclusive framed-input ceiling. These fields
        # are consequences of that setting; all other plan bytes must be equivalent.
        q = copy.deepcopy(p)
        q.pop("plan_root")
        q["parameters"].pop("framed_input_bytes_max")
        q["nodes"][0].pop("attempt_id")
        q["nodes"][0]["budget"].pop("framed_input_bytes_max")
        return q
    u.require(orchestrate.exact(controls(plans[0]), controls(plans[1])), "Paired controls differ")
    u.require(receipts[0]["start"]["run_id"] != receipts[1]["start"]["run_id"] and
              rows[0]["invocation_id"] != rows[1]["invocation_id"], "Paired runs need distinct invocations")
    u.require(rows[low]["value"]["resource_decision"] == "REFUSED" and
              rows[high]["value"]["resource_decision"] == "SATISFIED", "No refusal-to-admission change")
    return {"status": "VERIFIED_CEILING_CHANGES_DECISION", "sole_control": "framed_input_bytes_max",
            "cases": [{"ceiling_bytes": plans[i]["parameters"]["framed_input_bytes_max"],
                       "invocation_id": rows[i]["invocation_id"], "occurrence_root": receipts[i]["occurrence_root"],
                       "observed": rows[i]["value"]} for i in (low, high)], **BOUND}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--distribution", type=Path, default=DIST, help="Expanded distribution containing constituents/")
    commands = cli.add_subparsers(dest="command", required=True)
    commands.add_parser("discover")
    p = commands.add_parser("plan")
    p.add_argument("--profile", choices=(LINK, JOURNAL), required=True)
    p.add_argument("--ceiling", type=int)
    p.add_argument("--inputs", type=Path)
    p.add_argument("--out", type=Path, required=True)
    for name in ("run", "verify"):
        p = commands.add_parser(name)
        p.add_argument("--plan", type=Path, required=True)
        p.add_argument("--out", type=Path, required=True)
        p.add_argument("--inputs", type=Path)
        if name == "run":
            p.add_argument("--authorize-fixture-execution", action="store_true")
        else:
            p.add_argument("--occurrence-root")
    p = commands.add_parser("compare")
    p.add_argument("--left", type=Path, required=True)
    p.add_argument("--right", type=Path, required=True)
    args = cli.parse_args()
    if args.command == "discover":
        result = {"abi": u.spec("workloads-abi.json"), "providers": routes(args.distribution), **BOUND}
    elif args.command == "compare":
        result = compare(args.left, args.right, args.distribution)
    else:
        with tempfile.TemporaryDirectory(prefix="ucm02-workloads-") as tmp:
            work = Path(tmp)
            if args.command == "plan":
                u.require((args.profile == LINK) == (args.ceiling is not None),
                          "Supply --ceiling for link-frame only")
                params = {} if args.ceiling is None else {"framed_input_bytes_max": args.ceiling}
                profile = profile_for(args.profile, args.inputs, work, args.distribution)
                plan = make_plan(profile, args.profile, params)
                write(args.out, plan)
                result = {"plan_root": plan["plan_root"], "workload": plan["workload"], **BOUND}
            else:
                if args.command == "run":
                    u.require(args.authorize_fixture_execution, "Explicit local fixture authorization required")
                profile, plan = plan_from_file(args.plan, args.inputs, work, args.distribution)
                occurrence = (run_occurrence(profile, plan, args.out) if args.command == "run"
                              else verify_occurrence(profile, plan, args.out, args.occurrence_root))
                result = summary(occurrence)
    print(json.dumps(result, sort_keys=True, indent=2))
    return int(result.get("status") == "HELD_WORKLOAD")


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, TypeError, KeyError, OSError, IndexError) as error:
        print("HELD:", error, file=sys.stderr)
        sys.exit(2)
