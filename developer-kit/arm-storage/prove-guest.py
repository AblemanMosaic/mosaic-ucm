"""Exercise the exact build through disposable Pi 4 SD media."""

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from struct import pack
import json
import subprocess
import sys
from threading import Timer

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
KIT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "mss-r012-r1-cold"
KERNEL = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else HERE / "kernel8-dev.img"
OUT = Path(sys.argv[3]).resolve() if len(sys.argv) > 3 else ROOT / "mss-r013-guest-proof"
QEMU = Path("C:/Program Files/qemu/qemu-system-aarch64.exe")
BLAKE = KIT / "native-out/substrate/cogk-blake3-stream/product.exe"
CONTROLLER = sys.argv[4] if len(sys.argv) > 4 else "EMMC2"


def digest(data):
    return sha256(data).hexdigest()


def native(program, data):
    result = subprocess.run([program], input=data, capture_output=True, check=True)
    assert not result.stderr
    return result.stdout


def blake(data):
    envelope = pack("<3Q", 1, 3544424386361706827, 0) + bytes(1024) + data
    answer = native(BLAKE, envelope)
    assert len(answer) == 65 and answer.endswith(bytes([10]))
    return bytes.fromhex(answer.decode("ascii").strip())


def volume(path, records, action=0):
    disk = bytearray(2 * 1024 * 1024)
    fs = bytearray(1024)
    fs[:32] = pack("<8s3Q", b"MFSNS001", 1, len(records), 0)
    for i, (key, op, entity, edition, data) in enumerate(records):
        lba = 32 + 28 * i
        offset = 32 + 112 * i
        assert len(key) <= 32 and len(data) <= 16384
        fs[offset:offset + 112] = (
            pack("<6Q", op, lba, len(data), entity, edition, len(key))
            + key.ljust(32, b"\0") + blake(b"MFSOBJ01" + data)
        )
        disk[512 * lba:512 * lba + len(data)] = data
    root = blake(fs)
    disk[17 * 512:19 * 512] = fs
    request = pack("<8s3Q", b"MSSAOP01", len(path), action, 0) + root + path
    disk[16 * 512:16 * 512 + len(request)] = request
    return disk, root


def boot(name, disk, image):
    occurrence = OUT / name
    occurrence.mkdir()
    card = occurrence / "sd.img"
    card.write_bytes(disk)
    cmd = [QEMU, "-M", "raspi4b", "-display", "none", "-monitor", "none", "-nic", "none",
           "-no-reboot", "-serial", "stdio", "-kernel", image]
    if CONTROLLER == "EMMC2":
        cmd += ["-drive", "if=none,id=card,format=raw,file=sd.img,cache=writethrough",
                "-device", "sd-card,drive=card,bus=/generic-sdhci/sd-bus"]
    else:
        assert CONTROLLER == "ARASAN"
        cmd += ["-drive", "if=sd,format=raw,file=sd.img,cache=writethrough"]
    with subprocess.Popen(cmd, cwd=occurrence, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as child:
        def stop():
            if child.poll() is None:
                child.kill()

        deadline = Timer(12, stop)
        deadline.start()
        observed = bytearray()
        try:
            for line in child.stdout:
                observed.extend(line)
                if line.startswith((b"MSS TERMINAL PASS", b"MSS CUT ", b"MSS HOLD ")):
                    break
        finally:
            deadline.cancel()
            stop()
            _, stderr = child.communicate()
        stdout = bytes(observed)
    (occurrence / "serial.log").write_bytes(stdout)
    (occurrence / "stderr.log").write_bytes(stderr)
    assert not stderr, (name, stderr)
    lines = stdout.decode("ascii").splitlines()
    assert lines[:3] == ["MSS R014 AARCH64 NATIVE STORAGE", "MSS SDHCI " + CONTROLLER, "MSS SDHCI CARD READY"], (name, lines[:3])
    return lines, card.read_bytes(), occurrence


def result_from(lines):
    return bytes.fromhex(next(line[11:] for line in lines if line.startswith("MSS RESULT ")))


def guest(name, path, records, expected, hold=None, kind=None):
    disk, root = volume(path, records)
    if kind == "root":
        disk[17*512 + 511] ^= 1
    if kind == "object":
        disk[32*512] ^= 1
    lines, after, occurrence = boot(name, disk, KERNEL)
    assert after == disk, name
    if hold:
        assert lines[-1].startswith(hold), (name, lines[-1])
        assert not any(line.startswith("MSS RESULT ") for line in lines)
    else:
        assert lines[-1] == "MSS TERMINAL PASS", (name, lines[-1])
        got = result_from(lines)
        assert got == expected, (name, got[:32].hex(), expected[:32].hex())
        _, _, entity, edition, _ = next(r for r in records if r[0] == path)
        assert lines[3] == f"MSS ENTITY {entity:016x} EDITION {edition:016x}"
        (occurrence / "result.bin").write_bytes(got)
    print(name, lines[-1], flush=True)
    return {"case": name, "query": path.decode("ascii"), "disk_sha256": digest(disk),
            "root": root.hex(), "terminal": lines[-1], "result_sha256": digest(expected) if expected is not None else None}


def stage_cases(records, payload):
    write = KERNEL.with_name("kernel8-stage.img")
    interrupt = KERNEL.with_name("kernel8-interrupt.img")
    path = records[4][0]
    entity, edition = records[4][2:4]
    initial, root = volume(path, records, 1)
    cut_disk = initial.copy()
    cut_disk[320*512:321*512] = payload[:512]
    fully_staged = initial.copy()
    receipt = (pack("<8s3Q", b"MSSRCV01", len(payload), entity, edition) + root + blake(b"MFSRSL01" + payload))
    fully_staged[319*512:319*512 + len(receipt)] = receipt
    fully_staged[320*512:320*512 + len(payload)] = payload
    evidence = []

    def check(name, before, image, expected_disk, marker, outputs=False):
        lines, after, _ = boot(name, before, image)
        assert marker in lines, (name, lines[-1])
        assert after == expected_disk, name
        if outputs:
            assert lines[-1] == "MSS TERMINAL PASS" and result_from(lines) == payload, name
        else:
            assert not any(line.startswith("MSS RESULT ") for line in lines), name
        evidence.append({"case": name, "kernel_sha256": digest(image.read_bytes()),
                         "before_sha256": digest(before), "after_sha256": digest(after), "terminal": lines[-1],
                         "namespace_root": root.hex()})
        print(name, marker, flush=True)
        return after

    check("restore-denied-readonly", initial, KERNEL, initial, "MSS HOLD RECOVERY_READ_ONLY")
    stopped = check("restore-interrupted", initial, interrupt, cut_disk, "MSS CUT RESTORE_BEFORE_RECEIPT")
    completed = check("restore-resumed", stopped, write, fully_staged, "MSS RESTORE STAGED", True)
    check("restore-replayed", completed, write, completed, "MSS RESTORE STAGED REPLAY", True)
    damaged_receipt = bytearray(completed); damaged_receipt[319*512 + 200] ^= 1
    check("restore-foreign-receipt", damaged_receipt, write, damaged_receipt, "MSS HOLD RECOVERY_WORKSPACE")
    damaged_file = bytearray(completed); damaged_file[322*512 + 12] ^= 1
    check("restore-damaged-staged-file", damaged_file, write, damaged_file, "MSS HOLD RECOVERY_WORKSPACE")
    unrelated = initial.copy(); unrelated[325*512 + 12] = 1
    check("restore-occupied-workspace", unrelated, write, unrelated, "MSS HOLD RECOVERY_WORKSPACE")
    return evidence


def main():
    assert digest(QEMU.read_bytes()) == "f4ccb59031c56e5f5e8beb1c4f247db4ccfcd1b70f7c75a8cf7f01f0db027efd"
    OUT.mkdir()
    fixture = KIT / "fixture"
    backup = fixture / "mss-sources/semcrys"
    prepared_index = bytes.fromhex("d4aa3f42e79a8468c707639bd3558ad58aa8ef7d3e9a4025f8adfff8b23af34d")
    head = (fixture / "head-absence.prefix").read_bytes() + prepared_index + (fixture / "head-zero.root").read_bytes()
    journal = (fixture / "terminal.frame").read_bytes()
    archive = (backup / "expected.crys").read_bytes()
    verify = (backup / "verify.prefix").read_bytes() + archive
    restore = (backup / "restore.prefix").read_bytes() + archive
    records = [
        (b"/mfs/head", 1, 100, 15, head),
        (b"/r065/journal", 2, 101, 8, journal),
        (b"/r065/append", 3, 102, 3, (fixture / "terminal.request").read_bytes()),
        (b"/backup/verify", 4, 103, 9, verify),
        (b"/backup/restore", 5, 104, 7, restore),
        (b"/backup/pack", 6, 105, 2, (backup / "pack.request").read_bytes()),
        (b"/pi/semantic-kernel", 7, 106, 3, b"PI-R3"),
    ]
    results = [
        ("mfs-head", records[0][0], records, (fixture / "head-absence.result").read_bytes()),
        ("r065-journal", records[1][0], records, (fixture / "terminal.summary").read_bytes()),
        ("r065-append", records[2][0], records, journal),
        ("spv2-verify", records[3][0], records, (backup / "expected.digest").read_bytes()),
        ("spv2-restore", records[4][0], records, (backup / "expected.txt").read_bytes()),
        ("spv2-pack", records[5][0], records, archive),
        ("pi-r3-semantic-kernel", records[6][0], records, bytes(8)),
        ("root-tear", records[0][0], records, None, "MSS HOLD NAMESPACE_ROOT", "root"),
        ("object-tear", records[0][0], records, None, "MSS HOLD OBJECT_IDENTITY", "object"),
        ("unknown-path", b"/mfs/missing", records, None, "MSS HOLD CAPSULE_REFUSAL"),
        ("duplicate-path", records[0][0], records + [records[0]], None, "MSS HOLD CAPSULE_REFUSAL"),
    ]
    for label, index in (("invalid-r065", 1), ("invalid-spv2", 4)):
        bad = list(records)
        row = list(bad[index])
        data = bytearray(row[-1]); data[-1] ^= 1
        row[-1] = data; bad[index] = tuple(row)
        results.append((label, row[0], bad, None, "MSS HOLD CAPSULE_REFUSAL"))
    with ThreadPoolExecutor(max_workers=2) as threads:
        observations = list(threads.map(lambda args: guest(*args), results))
    stages = stage_cases(records, (backup / "expected.txt").read_bytes())
    (OUT / "RECEIPT.json").write_text(json.dumps({"authority_effect": "NONE", "kernel_sha256": digest(KERNEL.read_bytes()),
        "qemu": "raspi4b " + CONTROLLER, "observations": observations, "staged_recovery": stages}, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
