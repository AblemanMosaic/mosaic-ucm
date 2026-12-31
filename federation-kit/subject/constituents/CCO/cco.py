"""Query the Constitutional Computing Ontology and evaluate resource contracts. Python 3.9+."""
import argparse
import json
from pathlib import Path
import sys
from zipfile import BadZipFile

import cco_receiver
import cco_resources
from cco_editions import check_edition_sources, load_edition
from cco_queries import ABI, query


ROOT = Path(__file__).resolve().parent
DEFAULT_EDITION = "r002"


class Arguments(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError(message)


def parse_arguments(argv):
    parser = Arguments(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    help_text = {
        "discover": "List editions, ontology objects, projections, and judgments.",
        "inspect": "Read an ontology object by key or address, or a judgment by ID.",
        "project": "Read the objects and judgments associated with one projection.",
        "explain": "Read a judgment, its sources, and any missing premise.",
    }
    for verb, help_line in help_text.items():
        cmd = commands.add_parser(verb, help=help_line)
        if verb != "discover":
            cmd.add_argument("target")
        cmd.add_argument("--edition", default=DEFAULT_EDITION, help="Edition ID or SHA-256.")
        if verb == "explain":
            cmd.add_argument("--packet", help="Verify the original compiler ZIP before explaining this judgment.")
    cco_receiver.add_commands(commands)
    commands.add_parser("resource-profiles", help="List resource profiles, ontology bindings and profile digests.")
    commands.add_parser("resource-cases", help="List frozen resource replay cases.")
    cmd = commands.add_parser("resource-evaluate", help="Evaluate a reference case from stdin or a file.")
    cmd.add_argument("file", nargs="?", default="-")
    cmd = commands.add_parser("resource-replay", help="Reproduce one named resource case.")
    cmd.add_argument("case")
    cmd = commands.add_parser("resource-check-sources", help="Compare the byte annotations to the T4 and T6 archives.")
    cmd.add_argument("directory", type=Path)
    cmd = commands.add_parser("request", help="Read a query, resource, or evidence receiver ABI request from stdin or a file.")
    cmd.add_argument("file", nargs="?", default="-", help="UTF-8 request file, or - for stdin.")
    cmd = commands.add_parser("check-sources", help="Compare one edition with the original compiler archives.")
    cmd.add_argument("directory", type=Path)
    cmd.add_argument("--edition", default=DEFAULT_EDITION, help="Edition ID or SHA-256.")
    return parser.parse_args(argv)


def unique_keys(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError(f"Duplicate JSON key: {key!r}")
        value[key] = item
    return value


def reject_constant(token):
    raise ValueError(f"Unsupported JSON constant: {token}")


def read_request(filename):
    contents = sys.stdin.buffer.read() if filename == "-" else Path(filename).read_bytes()
    return json.loads(contents.decode("utf-8"), object_pairs_hook=unique_keys, parse_constant=reject_constant)


def main(argv=None):
    tokens = sys.argv[1:] if argv is None else argv
    error_abi = ABI
    if tokens and (tokens[0] in cco_receiver.COMMANDS or (tokens[0] == "explain" and "--packet" in tokens)):
        error_abi = cco_receiver.ABI
    elif tokens and tokens[0].startswith("resource-"):
        error_abi = cco_resources.ABI
    try:
        args = parse_arguments(tokens)
        if args.command in cco_receiver.COMMANDS or (args.command == "explain" and args.packet is not None):
            error_abi = cco_receiver.ABI
            result = cco_receiver.run(ROOT, cco_receiver.from_args(args))
        elif args.command == "resource-profiles":
            result = cco_resources.profiles(ROOT)
        elif args.command == "resource-cases":
            result = cco_resources.cases(ROOT)
        elif args.command == "resource-evaluate":
            result = cco_resources.evaluate(ROOT, read_request(args.file))
        elif args.command == "resource-replay":
            result = cco_resources.replay(ROOT, args.case)
        elif args.command == "resource-check-sources":
            result = cco_resources.check_compiler_anchors(ROOT, args.directory)
        elif args.command == "check-sources":
            edition = load_edition(ROOT, args.edition)
            matched = check_edition_sources(ROOT, edition["digest"], args.directory)
            result = {
                "check": "original_source_comparison",
                "status": "PASS",
                "edition": edition["id"],
                "edition_digest": edition["digest"],
                "closure_sha256": edition["closure_sha256"],
                "evidence_sha256": edition["evidence_sha256"],
                "coordinates_matched": matched,
            }
        else:
            if args.command == "request":
                request = read_request(args.file)
            else:
                request = {"abi": ABI, "op": args.command, "edition": args.edition}
                if args.command != "discover":
                    request["target"] = args.target
            request_abi = request.get("abi") if isinstance(request, dict) else None
            if request_abi == cco_receiver.ABI:
                error_abi = cco_receiver.ABI
                result = cco_receiver.run(ROOT, request)
            elif request_abi == cco_resources.ABI:
                error_abi = cco_resources.ABI
                result = cco_resources.evaluate(ROOT, request)
            else:
                result = query(ROOT, request)
        status = cco_receiver.exit_code(result) if error_abi == cco_receiver.ABI else 0
    except (ValueError, OSError, BadZipFile) as exc:
        errors = {cco_receiver.ABI: "RECEIVER_ERROR", cco_resources.ABI: "RESOURCE_ERROR", ABI: "QUERY_ERROR"}
        result = {"abi": error_abi, "error": {"code": errors[error_abi], "message": str(exc)}}
        status = 2

    # Identical requests emit identical UTF-8 bytes across the human and machine entry points.
    wire = json.dumps(result, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    sys.stdout.buffer.write(wire.encode("utf-8") + b"\n")
    return status


if __name__ == "__main__":
    sys.exit(main())
