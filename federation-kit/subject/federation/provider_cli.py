"""Common provider CLI for UCM v0.2 federation providers."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cco_provider


PROVIDERS = {"CCO": cco_provider}


def read(path: Path):
    return json.loads(path.read_bytes())


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--distribution", type=Path, default=cco_provider.DEFAULT_DISTRIBUTION)
    parser.add_argument("--provider", choices=tuple(PROVIDERS), required=True)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("discover")
    closure = commands.add_parser("closure")
    closure.add_argument("--inventory", action="store_true")
    commands.add_parser("reconstruct")
    run = commands.add_parser("run")
    run.add_argument("--request", type=Path, required=True)
    verify = commands.add_parser("verify")
    verify.add_argument("--request", type=Path, required=True)
    verify.add_argument("--result", type=Path, required=True)
    compare = commands.add_parser("compare")
    compare.add_argument("--left", type=Path, required=True)
    compare.add_argument("--right", type=Path, required=True)
    args = parser.parse_args(argv)
    provider = PROVIDERS[args.provider]
    if args.command == "discover":
        result = provider.discover(args.distribution)
    elif args.command == "closure":
        result = provider.closure(args.distribution, inventory=args.inventory)
    elif args.command == "reconstruct":
        result = provider.reconstruct(args.distribution)
    elif args.command == "run":
        result = provider.run(args.distribution, read(args.request))
    elif args.command == "verify":
        result = provider.verify(args.distribution, read(args.request), read(args.result))
    else:
        result = provider.compare(read(args.left), read(args.right))
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, OSError, KeyError, TypeError, ImportError) as error:
        print("HELD:", str(error), file=sys.stderr)
        raise SystemExit(2)
