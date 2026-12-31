"""A framed-link fixture with a governed, inclusive pre-dispatch byte ceiling."""
from io import BytesIO
from pathlib import Path
import platform
import struct
import subprocess
import sys
import tempfile
import time
from zipfile import ZipFile

import orchestrate as o
import ucm02 as u


FIXTURES = Path(__file__).resolve().parent / "fixtures" / "t5-link"
OPERATION = "mcct.link-with-byte-ceiling"
STAGE = "federation.link-adapter.before-native-stdin"
COMPILER = "a024f14fc08f195d978d163ae5e06cbdb8d9b957"
CCO = "251204019e4e618777cf3ae0b2a755f35f84cfb8"
CLOSURE = "f9089079496998ab190c46cebf9c4fff5d70135b76972d9264c680fc145d50dd"
BYTE_PROFILE = "96da6dd60953af87d55eb87c6e9d177d5268c47f81a46c7fb3d1c1b9efc446e7"
ELF = "c435db24d6e7936b97109edd0c229b11ab9b405a1ccd8668a905a23b5825d0cd"
LINKED = "6b2b83869459fb4dacbad6fa28fb2ccb05b7259b8696596bb57849bdc7e58013"
SUBJECT_BYTES = 1413
FILES = {
    "qty.hlir": "c5710e6af9069f88a9fa1e19a42bdfe238a064b93226cb4494e99a4d6a54a042",
    "qty-word.bin": '13cc92238df6066c90fb9e5adec44b9e5f5878f6286c35848e492c5dd1c8d1c8',
    "maturity4r3-abi.json": "a9d48bd10b5a526d9f5471f016df894b237f5317482529007b3b8fc417cf79bc",
    "compiler-t4-r003.bundle": "7b6a5a6bc67749cab4d2454d98919fb4e9dfaa8024f3c7391fbaff6d76b78d3d",
    "cco-turn-f.zip": "76285db99ae162f66ac94111ec0348e796834c2bceba949a516afc3bf907c5cd",
}


def pinned(name):
    raw = (FIXTURES / name).read_bytes()
    u.require(u.digest(raw) == FILES[name], "LINK_FIXTURE_IDENTITY " + name)
    return raw


def provider_contract():
    abi = u.decode(pinned("maturity4r3-abi.json"))
    native_ceiling = abi["lanes"]["link"]["limits"]["input_max"]
    u.require(native_ceiling == abi["limits"]["framed_link_input_bytes"] == 524288, "LINK_NATIVE_CEILING")
    return {
        "binding_status": "BOUND", "authority_effect": "NONE",
        "federation_adapter": {"entry": "provider_link.execute", "path": "provider_link.py",
                               **u.identity(Path(__file__).read_bytes())},
        "native_contracts": [
            {"owner": "CCO", "interface": "cco.resource.v1 / byte-ceiling.v1",
             "role": "Evaluate the attempt-bound framed-input byte property",
             "source": {"commit": CCO, "archive_sha256": FILES["cco-turn-f.zip"]},
             "profile_sha256": BYTE_PROFILE},
            {"owner": "MCCT", "interface": "mcct.general.x86.linux.direct.v1 / linker.main",
             "role": "Link an admitted framed request with the rebuilt native executable",
             "source": {"commit": COMPILER, "archive_sha256": FILES["compiler-t4-r003.bundle"]},
             "files": [{"path": "fixtures/t5-link/maturity4r3-abi.json",
                        **u.identity(pinned("maturity4r3-abi.json"))}]}],
        "effective_budget": {"framed_input_bytes_max": "Measured at the adapter before native dispatch, inclusive.",
                             "timeout_seconds": "Shared remaining time for the local evaluator, build and link commands.",
                             "excludes": ["Host peak memory", "Live authority", "Native result size"]},
        "adapter": "provider_link.execute",
        "adapter_sha256": u.digest(Path(__file__).read_bytes()),
        "operation": OPERATION,
        "admission": {"owner": "UCM federation linker adapter", "stage": STAGE,
                      "unit": "byte", "inclusive": True, "quantity": "length of exact framed request",
                      "response_to_excess": "REFUSE_BEFORE_NATIVE_DISPATCH"},
        "evaluator": {"owner": "CCO", "commit": CCO, "profile": "byte-ceiling.v1",
                      "abi": "cco.resource.v1", "profile_sha256": BYTE_PROFILE,
                      "source_zip_sha256": FILES["cco-turn-f.zip"], "closure_sha256": CLOSURE},
        "native": {"owner": "Constitutional Compiler", "commit": COMPILER,
                   "abi": "mcct.general.x86.linux.direct.v1", "entry": "linker.main",
                   "spec_sha256": FILES["maturity4r3-abi.json"], "elf_sha256": ELF,
                   "source_bundle_sha256": FILES["compiler-t4-r003.bundle"],
                   "framed_input_hard_ceiling_bytes": native_ceiling},
    }


def make_node(ceiling):
    u.require(type(ceiling) is int and 0 <= ceiling <= 524288, "LINK_ADAPTER_CEILING_RANGE")
    subject = pinned("qty-word.bin")
    u.require(len(subject) == SUBJECT_BYTES, "LINK_SUBJECT_LENGTH")
    projections = {r["key"]: r["address"] for r in u.spec("jurisdictions.json")["projections"]}
    node = {
        "id": "link/frame", "issuer": "UCM02.BUILDER.FIXTURE", "operation": OPERATION,
        "depends_on": [], "effect": "PURE_LOCAL_FIXTURE",
        "subject": {"type": "MCCTREQ1", "entry": "qty.word", "source_sha256": FILES["qty.hlir"], **u.identity(subject)},
        "provider": provider_contract(),
        "projections": {k: projections[k] for k in ("M-RES", "M-CMP", "M-EVI", "M-AUT")},
        "budget": {"framed_input_bytes_max": ceiling, "timeout_seconds": 60},
        "obligation": {"criterion": "APPLY_INCLUSIVE_FRAMED_INPUT_LIMIT",
                       "expected": {"within": {"outcome": "LINKED", "stdout_sha256": LINKED},
                                    "exceeds": {"outcome": "REFUSED_AT_ADAPTER", "native_dispatches": 0}}},
        **o.BOUND,
    }
    node["attempt_id"] = o.root("UCM02.T5.LINK.PLANNED_SLOT.V1", node)
    return node


def command(argv, deadline, cwd, data=None):
    remaining = deadline - time.monotonic()
    u.require(remaining > 0, "LINK_NODE_DEADLINE")
    return subprocess.run(argv, cwd=cwd, input=data, capture_output=True, timeout=remaining,
                          check=False, stdin=subprocess.DEVNULL if data is None else None)


def checked_command(argv, deadline, cwd, data=None):
    result = command(argv, deadline, cwd, data)
    if result.returncode != 0:
        raise ValueError("LINK_TOOL_FAILURE " + str(argv[0]) + " " +
                         result.stderr.decode(errors="replace")[-1000:])
    return result.stdout


def resource_case(subject, ceiling, invocation):
    resource = {"id": "mcct.link.request", "revision": u.digest(subject), "stage": STAGE,
                "unit": "byte", "ceiling": ceiling}
    scope = {"subject": resource["id"], "revision": resource["revision"], "stage": STAGE,
             "unit": "byte", "attempt": invocation}
    return {"abi": "cco.resource.v1", "profile": "byte-ceiling.v1", "resource": resource,
            "steps": [{"operation": "check_bytes", "actor": "federation-link-adapter",
                       "attempt": invocation, "authority": "UNKNOWN", "accepted_assumptions": [],
                       "facts": [{"kind": "OBSERVATION", "source": "adapter.exact-stdin-length",
                                  "scope": scope, "value": len(subject)}]}]}


def cco_evaluation(case, work, deadline):
    # The ZIP is a pinned donor release. Only its original Python evaluator runs.
    with ZipFile(BytesIO(pinned("cco-turn-f.zip"))) as archive:
        archive.extractall(work)
    raw = checked_command([sys.executable, "-B", "cco.py", "resource-evaluate", "-"],
                          deadline, work / "cco-workbench", u.canonical(case))
    result = u.decode(raw)
    u.require(result["profile_sha256"] == BYTE_PROFILE and result["closure_sha256"] == CLOSURE
              and result["authority_effect"] == "NONE", "CCO_LINK_RESOURCE_PROFILE")
    return result


def build_and_link(subject, work, deadline):
    u.require(sys.platform == "linux" and platform.machine() in ("x86_64", "amd64"),
              "LINK_NATIVE_HOST_REQUIRED")
    bundle = work / "compiler.bundle"
    bundle.write_bytes(pinned("compiler-t4-r003.bundle"))
    checkout = work / "compiler"
    checked_command(["git", "clone", "-q", "--no-checkout", str(bundle), str(checkout)], deadline, work)
    checked_command(["git", "checkout", "-q", "--detach", COMPILER], deadline, checkout)
    u.require(checked_command(["git", "rev-parse", "HEAD"], deadline, checkout).decode().strip()
              == COMPILER, "LINK_BUILD_REVISION")
    u.require((checkout / "spec/maturity4r3-abi.json").read_bytes() == pinned("maturity4r3-abi.json"),
              "LINK_BUILD_ABI")
    provenance = u.decode(checked_command([sys.executable, "-B", str(FIXTURES / "derive.py"),
                                            str(checkout)], deadline, checkout))
    u.require(provenance["source"] == u.identity(pinned("qty.hlir")) and
              provenance["request"] == u.identity(subject) and
              provenance["hosted_reference"]["sha256"] == LINKED, "LINK_SOURCE_CORRESPONDENCE")
    target = work / "build"
    checked_command([sys.executable, "-B", "tools/hlir-object-bootstrap.py", "build",
                     "--lane", "link", "--out", str(target)], deadline, checkout)
    executable = target / "direct/entry.elf"
    u.require(u.digest(executable.read_bytes()) == ELF, "FRESH_LINKER_IDENTITY")
    result = command([str(executable)], deadline, work, subject)
    return {"method": "SOURCE_REBUILD_AND_DIRECT_PROCESS", "source_commit": COMPILER,
            "elf_sha256": ELF, "stdin_sha256": u.digest(subject), "exit_code": result.returncode,
            "stdout_hex": result.stdout.hex(), "stderr_hex": result.stderr.hex()}


def expected_frame(request):
    """Derive the single-object link frame from the actual exported entry, without running MCCT."""
    u.require(request[:8] == b"MCCTREQ1" and len(request) >= 176, "SUBJECT_FRAME")
    module, function, count, object_size = struct.unpack_from("<32s32sQQ", request, 8)
    u.require(count == 1 and len(request) == 88 + object_size, "SUBJECT_OBJECT_COUNT")
    magic, declared_module, _, num_rows, source_bytes, *_ = struct.unpack_from("<8s32s6Q", request, 88)
    offset = 176 + num_rows * 240
    u.require(request[offset:offset + source_bytes] == pinned("qty.hlir"), "SUBJECT_EXACT_SOURCE")
    u.require(magic == b"MCCTOBJ1" and declared_module == module, "SUBJECT_OBJECT_HEADER")
    tokens = []
    for i in range(num_rows):
        row = struct.unpack_from("<32s32s22Q", request, 176 + i * 240)
        u.require(row[2] != 2, "SUBJECT_IMPORT_PRESENT")
        if row[:4] == (module, function, 1, 1):
            tokens.append(row[7])
    u.require(len(tokens) == 1, "SUBJECT_EXPORTED_ENTRY")
    result = struct.pack("<8sQQQQ", b"MCCTLNK1", 1, tokens[0], 0, len(request)) + request
    u.require(u.digest(result) == LINKED, "SUBJECT_EXPECTED_FRAME")
    return result


def verify_native(capture, subject):
    expected = expected_frame(subject)
    actual = {"method": "SOURCE_REBUILD_AND_DIRECT_PROCESS", "source_commit": COMPILER,
              "elf_sha256": ELF, "stdin_sha256": u.digest(subject), "exit_code": 0,
              "stdout_hex": expected.hex(), "stderr_hex": ""}
    return o.exact(capture, actual)


def execute(node, plan, out, recorded=None, prior=None):
    """Apply CCO's byte judgment. With recorded evidence, reconstruct without a native process."""
    invocation = node["invocation_id"]
    u.require(type(invocation) is str and invocation, "LINK_INVOCATION_REQUIRED")
    ceiling = node["budget"]["framed_input_bytes_max"]
    expected_node = make_node(ceiling)
    u.require(all(o.exact(node.get(k), v) for k, v in expected_node.items()), "LINK_PLAN_CHANGED")
    subject = pinned("qty-word.bin")
    case = resource_case(subject, ceiling, invocation)
    deadline = time.monotonic() + node["budget"]["timeout_seconds"]
    with tempfile.TemporaryDirectory(prefix="ucm02-link-") as tmp:
        work = Path(tmp)
        evaluation = cco_evaluation(case, work, deadline)
        byte = evaluation["outcomes"][0]["byte_decision"]
        admitted = byte["disposition"] == "SATISFIED"
        # Confirm the donor decision independently against the received payload and the frozen rule.
        within = len(subject) <= ceiling
        code = "WITHIN_BYTE_LIMIT" if within else "BYTE_LIMIT_EXCEEDED"
        u.require(byte["code"] == code and admitted == within, "LINK_BYTE_DECISION_DISAGREES")
        if recorded is None:
            capture = build_and_link(subject, work, deadline) if admitted else None
        else:
            capture = recorded["details"]["native_capture"]
    if admitted:
        valid = verify_native(capture, subject)
        outcome = "LINKED" if valid else "NATIVE_RESULT_DISAGREED"
    else:
        valid = capture is None
        outcome = "REFUSED_AT_ADAPTER" if valid else "UNEXPECTED_NATIVE_CAPTURE"
    details = {"dispatch_scope": "EXPLICIT_LOCAL_FIXTURE_ONLY",
               "cco_combined_disposition": evaluation["outcomes"][0]["disposition"],
               "invocation_id": invocation, "measurement": {"stage": STAGE, "unit": "byte",
               "bytes": len(subject), "sha256": u.digest(subject)}, "cco_case": case,
               "cco_evaluation": evaluation, "native_capture": capture,
               "native_dispatch": "ATTEMPTED" if capture is not None else "SKIPPED_BEFORE_LAUNCH"}
    value = {"resource_decision": byte["disposition"], "outcome": outcome,
             "input_bytes": len(subject), "output_bytes": len(bytes.fromhex(capture["stdout_hex"])) if capture else 0,
             "native_dispatches": int(capture is not None)}
    row = {"id": node["id"], "attempt_id": node["attempt_id"], "status": "MATCHED" if valid else "DISAGREED",
           "value": value, "details": details, "authorization": "NOT_ESTABLISHED", **o.BOUND}
    return row
