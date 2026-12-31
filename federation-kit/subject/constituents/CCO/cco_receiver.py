"""File-based compiler evidence receiver ABI and its command-line bindings."""
import receiver_native
import receiver_views


ABI = "cco.receiver.v1"
DEFAULT_EDITION = "r002"
DEFAULT_EXPORT = "receipt-investigation.v1"
COMMANDS = {"ingest": "ingest", "receiver-explain": "explain", "receiver-trace": "trace",
            "receiver-export": "export", "receiver-profiles": "profiles"}


def add_commands(commands):
    help_lines = {
        "ingest": "Interpret an original compiler evidence ZIP under its exact registered adapter.",
        "receiver-explain": "Bind one judgment to original compiler observations.",
        "receiver-trace": "Find judgments from an observation ID or native member and coordinate.",
        "receiver-export": "Export verified findings under the receipt investigation profile.",
        "receiver-profiles": "List supported compiler packet bindings.",
    }
    for name, op in COMMANDS.items():
        cmd = commands.add_parser(name, help=help_lines[name])
        if op == "profiles":
            continue
        cmd.add_argument("packet", help="Local path to the original evidence ZIP.")
        cmd.add_argument("--edition", default=DEFAULT_EDITION, help="Workbench judgment edition ID or digest.")
        if op in ("explain", "trace"):
            cmd.add_argument("target")
        if op == "trace":
            cmd.add_argument("--coordinate", help="Exact JSON pointer or line:NUMBER:START for an exact member.")
        if op == "export":
            cmd.add_argument("--profile", default=DEFAULT_EXPORT)


def from_args(args):
    # The pre-existing explain command can also select an original packet via --packet.
    op = "explain" if args.command == "explain" else COMMANDS[args.command]
    req = {"abi": ABI, "op": op}
    for key in ("packet", "edition", "target", "coordinate", "profile"):
        value = getattr(args, key, None)
        if value is not None:
            req[key] = value
    return req


def run(root, req):
    if not isinstance(req, dict) or req.get("abi") != ABI:
        raise ValueError("expected a cco.receiver.v1 request")
    op = req.get("op")
    if not isinstance(op, str) or op not in COMMANDS.values():
        raise ValueError(f"unknown receiver operation {op!r}")
    required = {"abi", "op"}
    optional = set()
    if op != "profiles":
        required.add("packet")
        optional.add("edition")
    if op in ("explain", "trace"):
        required.add("target")
    if op == "trace":
        optional.add("coordinate")
    if op == "export":
        required.add("profile")
    if not required <= set(req) <= required | optional:
        raise ValueError(f"{op} requires {sorted(required)} and accepts optional fields {sorted(optional)}")
    for key, value in req.items():
        # The RFC 6901 root pointer is a legitimate native lookup coordinate.
        if not isinstance(value, str) or (key != "coordinate" and not value.strip()):
            raise ValueError(f"receiver field {key!r} must contain text")
    if op == "profiles":
        catalog = receiver_native.adapter_catalog(root)
        return dict(catalog, op=op, status="AVAILABLE", exports=[DEFAULT_EXPORT])
    if op == "export" and req["profile"] != DEFAULT_EXPORT:
        raise ValueError(f"unknown receiver export profile: {req['profile']!r}")

    receipt = receiver_native.ingest(root, req["packet"], req.get("edition", DEFAULT_EDITION))
    if op == "explain":
        return receiver_views.explain(receipt, req["target"])
    if op == "trace":
        return receiver_views.trace(receipt, req["target"], req.get("coordinate"))
    if op == "export":
        return receiver_views.export(receipt, req["profile"])
    return receipt


def exit_code(reply):
    if reply.get("status") in ("SOURCE_UNAVAILABLE", "REJECTED_SOURCE_INTEGRITY"):
        return 2
    return 0
