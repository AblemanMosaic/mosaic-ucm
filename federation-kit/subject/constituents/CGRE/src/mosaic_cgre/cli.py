"""UTF-8 JSON command transport for the shared cognitive operation API."""
import argparse
import sys
from pathlib import Path
from . import api
from .model import Refusal, need, canonical, strict_json

MAX_BYTES = 4 * 1024 * 1024

class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Refusal('CLI_USAGE')


def read(path):
    need(path is not None, 'INPUT_REQUIRED')
    if path == '-':
        raw = sys.stdin.buffer.read(MAX_BYTES + 1)
    else:
        with Path(path).open('rb') as f:
            raw = f.read(MAX_BYTES + 1)
    need(len(raw) <= MAX_BYTES, 'INPUT_TOO_LARGE')
    return strict_json(raw.decode('utf-8'))


def main(argv=None):
    argv = sys.argv[1:] if argv is None else list(argv)
    if argv and argv[0] == 'native':
        from .native_cli import main as native_main
        return native_main(argv[1:])
    if argv and argv[0] == 'realizations':
        from .native_cli import main as native_main
        return native_main(['discover', *argv[1:]])
    if argv and argv[0] == 'optimize':
        from .optimization import main as optimize_main
        return optimize_main(argv[1:])
    op = 'cli'
    try:
        p = Parser(prog='cgre', description='Bounded relational computation. Use discover and describe for JSON contracts.')
        p.add_argument('operation'); p.add_argument('name', nargs='?')
        p.add_argument('--input'); p.add_argument('--model'); p.add_argument('--json', action='store_true')
        a = p.parse_args(argv); op = a.operation
        cat = api.catalogue(); need(op in cat, 'UNKNOWN_OPERATION')
        if cat[op]['status'] == 'RESERVED':
            r = api.invoke(op)
        elif op in api.DISCOVERY:
            need(a.input is None and a.model is None, 'CLI_USAGE')
            r = api.invoke(op, name=a.name)
        else:
            need(a.name is None and (op == 'check-plan' or a.model is None), 'CLI_USAGE')
            v = read(a.input)
            if op == 'check-plan':
                need(a.model is not None and not (a.model == '-' and a.input == '-'), 'MODEL_REQUIRED')
                r = api.invoke(op, v, model=read(a.model))
            else:
                r = api.invoke(op, v)
    except (Refusal, ValueError, TypeError, KeyError, OSError, UnicodeError, RecursionError) as exc:
        r = api.error_response(op, exc)
    sys.stdout.write(canonical(r).decode('ascii') + '\n')
    return api.EXIT_CODES[r['standing']]
