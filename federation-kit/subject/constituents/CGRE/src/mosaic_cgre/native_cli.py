"""CLI for the native process ABI. No executable path comes from computational IR."""
import argparse,sys,subprocess
from pathlib import Path
from . import model, native_runtime as native

def main(argv=None):
    p=argparse.ArgumentParser(prog='cgre native',description=__doc__)
    p.add_argument('operation');p.add_argument('pins',nargs='*');p.add_argument('--binary');p.add_argument('--binary-sha256');p.add_argument('--checker');p.add_argument('--checker-sha256');p.add_argument('--store');p.add_argument('--input');p.add_argument('--contract',default='cli')
    a=p.parse_intermixed_args(argv)
    try:
        if a.operation=='contract':out=native.contract(a.contract)
        elif a.operation=='discover':out=native.invoke('discover')
        else:
            q=None
            if a.operation not in ('version','store-get'):
                model.need(a.input is not None,'INPUT_REQUIRED');limit=64*1024*1024
                if a.input=='-':raw=sys.stdin.buffer.read(limit+1)
                else:
                    with Path(a.input).open('rb') as f:raw=f.read(limit+1)
                model.need(len(raw)<=limit,'INPUT_LIMIT');q=model.strict_json(raw.decode('utf8'))
            model.need(a.binary is not None and a.binary_sha256 is not None,'BINARY_AND_PIN_REQUIRED')
            out=native.invoke(a.operation,q,binary=a.binary,binary_sha256=a.binary_sha256,pins=a.pins,checker=a.checker,checker_sha256=a.checker_sha256,store=a.store)
        sys.stdout.buffer.write(model.canonical(out)+b'\n');return 0
    except (ValueError,TypeError,KeyError,OSError,UnicodeError,subprocess.SubprocessError) as exc:
        # Transport refusal is distinct from a successful raw result with a semantic hold.
        out={'schema':'mosaic.cgre.native.transport-refusal.v1','standing':'REFUSED','reason':str(exc)[:256],'authority_effect':'NONE'}
        if isinstance(exc,native.NativeRefusal):
            out.update(native_exit=exc.returncode,native_detail=exc.detail)
        sys.stdout.buffer.write(model.canonical(out)+b'\n');return 2
