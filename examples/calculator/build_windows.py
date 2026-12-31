"""Reproduce the pinned OPT003 native example on Windows x64."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

kit = Path(__file__).resolve().parents[2] / "developer-kit"
record = json.loads((kit / "reference/Mosaic-Calculator-OPT003-SOURCE-BUILD-PROVENANCE.json").read_bytes())
compiler = record["compiler_provenance"]


def checked(data, expected):
    if sha256(data).hexdigest() != expected:
        raise ValueError("Calculator build digest mismatch")
    return data


def main():
    if os.name != "nt":
        raise SystemExit("Native example requires Windows x64")
    with TemporaryDirectory() as directory:
        work = Path(directory)
        tool = work / "bootstrap.exe"
        tool.write_bytes(checked((kit / "bootstrap/MosaicCompiler.exe").read_bytes(), compiler["predecessor_compiler_sha256"]))
        stages = [
            ("win64-app-compiler.hlir", compiler["r040_compiler_source_sha256"], "compiler.exe", compiler["reproduced_compiler_sha256"]),
            ("calculator.hlir", record["canonical_source"]["sha256"], "Mosaic Calculator.exe", record["application"]["sha256"]),
        ]
        for source, pin, name, expected in stages:
            data = checked((kit / "source" / source).read_bytes(), pin)
            result = subprocess.run([tool], input=data, stdout=subprocess.PIPE, cwd=work, check=True, timeout=90)
            tool = work / name
            tool.write_bytes(checked(result.stdout, expected))
        for row in record["sidecars"]:
            name = Path(row["path"]).name
            (work / name).write_bytes(checked((kit / "calculator-assets" / name).read_bytes(), row["sha256"]))
        subprocess.run([tool], cwd=work, env={**os.environ, "MOSAIC_CALCULATOR_SELF_TEST": "1"}, check=True, timeout=30)
        receipt = (work / "OPT003-SELF-TEST.txt").read_text().strip()
        if receipt != "OPT003_SELF_TEST_PASS 6/6":
            raise ValueError(receipt)
        print(receipt)


if __name__ == "__main__":
    main()
