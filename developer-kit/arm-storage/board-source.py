"""Readable authoring source for boot-a64.recipe.json.

The kit's native assembler consumes the typed JSON recipe directly.
This file is the optional shorthand for editing and regenerating that recipe.
"""

import json
from pathlib import Path


rows = []


def label(name):
    rows.append([0, name])


def ins(name, base, *fields):
    rows.append([1, name, base, [list(field) for field in fields]])


def rel(name, kind, base, target):
    rows.append([2, name, kind, base, target])


def blob(data):
    rows.append([3, list(data)])


def space(name, count, alignment=16):
    rows.append([4, alignment])
    label(name)
    rows.append([5, count])


def g(dst, left, right, opcode, name):
    ins(name, opcode, (dst, 0, 5), (left, 5, 5), (right, 16, 5))


def add(dst, left, value, shift=0):
    ins("add immediate", 0x91000000, (dst, 0, 5), (left, 5, 5), (value, 10, 12), (shift, 22, 1))


def sub(dst, left, value, set_flags=False):
    ins("subs immediate" if set_flags else "sub immediate", 0xF1000000 if set_flags else 0xD1000000,
        (dst, 0, 5), (left, 5, 5), (value, 10, 12))


def cmp(left, right):
    g(31, left, right, 0xEB000000, "subs register")


def cmpi(left, value):
    sub(31, left, value, True)


def add_reg(dst, left, right):
    g(dst, left, right, 0x8B000000, "add register")


def mul(dst, left, right):
    g(dst, left, right, 0x9B007C00, "madd with zero accumulator")


def mov(dst, src):
    g(dst, 31, src, 0xAA000000, "orr register")


def imm(dst, value):
    for i in range(4):
        part = (value >> (i * 16)) & 0xFFFF
        if i == 0 or part:
            ins("movz" if i == 0 else "movk", 0xD2800000 if i == 0 else 0xF2800000,
                (dst, 0, 5), (part, 5, 16), (i, 21, 2))


def lsr(dst, src, shift):
    ins("ubfm lsr", 0xD340FC00, (dst, 0, 5), (src, 5, 5), (shift, 16, 6))


def lsl(dst, src, shift):
    ins("ubfm lsl", 0xD3400000, (dst, 0, 5), (src, 5, 5), (64 - shift, 16, 6), (63 - shift, 10, 6))


def bit_and(dst, left, right):
    g(dst, left, right, 0x8A000000, "and register")


def bit_or(dst, left, right):
    g(dst, left, right, 0xAA000000, "orr register")


def eor(dst, left, right):
    g(dst, left, right, 0xCA000000, "eor register")


def load(dst, src, off=0, width=8):
    assert off % width == 0
    ins("load " + str(width), {1: 0x39400000, 4: 0xB9400000, 8: 0xF9400000}[width],
        (dst, 0, 5), (src, 5, 5), (off // width, 10, 12))


def store(src, dst, off=0, width=8):
    assert off % width == 0
    ins("store " + str(width), {1: 0x39000000, 4: 0xB9000000, 8: 0xF9000000}[width],
        (src, 0, 5), (dst, 5, 5), (off // width, 10, 12))


def b(dst, cond=None):
    if cond is None:
        rel("b", 0, 0x14000000, dst)
    else:
        rel("b." + cond, 1, 0x54000000 | {"eq": 0, "ne": 1, "hs": 2, "lo": 3, "hi": 8}[cond], dst)


def bl(dst):
    rel("bl", 0, 0x94000000, dst)


def cb(reg, dst, nz=False):
    rel("cbnz" if nz else "cbz", 1, (0xB5000000 if nz else 0xB4000000) | reg, dst)


def tb(reg, bit, dst, nz=False):
    opcode = (0x37000000 if nz else 0x36000000) | ((bit & 31) << 19) | ((bit >> 5) << 31) | reg
    rel("tbnz" if nz else "tbz", 2, opcode, dst)


def adr(dst, target):
    rel("adr", 3, 0x10000000 | dst, target)


def call_message(name):
    adr(0, name)
    bl("print")


def enter():
    sub(31, 31, 16)
    store(30, 31, 8)


def leave():
    load(30, 31, 8)
    add(31, 31, 16)
    ins("ret", 0xD65F03C0)


def read_lba(lba, buffer):
    imm(0, lba)
    adr(1, buffer)
    bl("read_sector")


def hash_sector(buffer, length):
    adr(0, buffer)
    imm(1, length)
    bl("checksum")


INTENT = int.from_bytes(b"MSSFS001", "little")
COMMIT = int.from_bytes(b"MSSGEN01", "little")
FILE_KEY = int.from_bytes(b"MSS.FILE", "little")
HASH_OFFSET = 504

def ret():
    ins("ret", 0xD65F03C0)


label("start")
ins("msr daifset 15", 0xD5034FDF)
ins("mrs x0 mpidr_el1", 0xD53800A0)
imm(1, 255)
bit_and(0, 0, 1)
cb(0, "park", True)
adr(0, "stack_top")
add(31, 0, 0)
imm(20, 0xFE201000)
imm(0, 0)
store(0, 20, 0x30, 4)
imm(0, 26)
store(0, 20, 0x24, 4)
imm(0, 3)
store(0, 20, 0x28, 4)
imm(0, 0x70)
store(0, 20, 0x2C, 4)
imm(0, 0x301)
store(0, 20, 0x30, 4)
call_message("boot_msg")
bl("card_init")
call_message("sd_msg")
b("filesystem")

label("park")
ins("wfe", 0xD503205F)
b("park")

label("print")
mov(2, 0)
label("print_byte")
load(3, 2, 0, 1)
cb(3, "print_done")
imm(5, 4000000)
label("print_ready")
load(4, 20, 0x18, 4)
tb(4, 5, "print_send")
sub(5, 5, 1, True)
b("print_ready", "ne")
b("park")
label("print_send")
store(3, 20, 0, 4)
add(2, 2, 1)
b("print_byte")
label("print_done")
ret()


def card_command(cmd, argument=0):
    imm(0, cmd)
    imm(1, argument)
    bl("sd_command")


label("card_init")
enter()
# The Pi baseline declares EMMC2 at FE340000. The emulator may attach an SD
# card to the Arasan interface. Only an explicitly present card is selected.
imm(19, 0xFE340000)
load(4, 19, 0x24, 4)
tb(4, 16, "emmc2", True)
imm(19, 0xFE300000)
load(4, 19, 0x24, 4)
tb(4, 16, "device_hold")
call_message("arasan_msg")
b("card_present")
label("emmc2")
call_message("emmc2_msg")
label("card_present")
imm(4, 1 << 24)
store(4, 19, 0x2C, 4)
imm(5, 4000000)
label("sd_reset_wait")
load(4, 19, 0x2C, 4)
tb(4, 24, "sd_clock")
sub(5, 5, 1, True)
b("sd_reset_wait", "ne")
b("device_hold")
label("sd_clock")
imm(4, 0xF00)
store(4, 19, 0x28, 4)
imm(4, 0x000E8001)
store(4, 19, 0x2C, 4)
imm(5, 4000000)
label("sd_clock_wait")
load(4, 19, 0x2C, 4)
tb(4, 1, "sd_clock_on", True)
sub(5, 5, 1, True)
b("sd_clock_wait", "ne")
b("device_hold")
label("sd_clock_on")
imm(4, 0x000E8005)
store(4, 19, 0x2C, 4)
imm(4, 0xFFFFFFFF)
store(4, 19, 0x34, 4)
store(31, 19, 0x38, 4)
card_command(0)
card_command(0x081A0000, 0x1AA)
imm(21, 1024)
label("sd_ocr")
card_command(0x371A0000)
card_command(0x29020000, 0x40FF8000)
tb(0, 31, "sd_configure", True)
sub(21, 21, 1, True)
b("sd_ocr", "ne")
b("device_hold")
label("sd_configure")
lsr(21, 0, 30)
imm(4, 1)
bit_and(21, 21, 4)  # Is sector-addressed.
card_command(0x02090000)
card_command(0x031A0000)
lsr(22, 0, 16)
lsl(22, 22, 16)
cb(22, "device_hold")
imm(0, 0x071B0000)
mov(1, 22)
bl("sd_command")
cb(21, "sd_selected", True)
card_command(0x101A0000, 512)
label("sd_selected")
leave()

# x0 is command/transfer mode, x1 is argument. x0 receives response.
label("sd_command")
enter()
store(0, 31, 0)
imm(6, 4000000)
label("sd_command_idle")
load(7, 19, 0x24, 4)
tb(7, 0, "sd_command_issue")
sub(6, 6, 1, True)
b("sd_command_idle", "ne")
b("device_hold")
label("sd_command_issue")
imm(4, 0xFFFFFFFF)
store(4, 19, 0x30, 4)
store(1, 19, 8, 4)
load(0, 31)
store(0, 19, 0x0C, 4)
imm(0, 1)
bl("sd_event")
load(0, 19, 0x10, 4)
leave()

# Poll and clear exactly the requested write-one-to-clear status.
label("sd_event")
imm(6, 8000000)
label("sd_event_poll")
load(7, 19, 0x30, 4)
tb(7, 15, "device_hold", True)
bit_and(7, 7, 0)
cb(7, "sd_event_ack", True)
sub(6, 6, 1, True)
b("sd_event_poll", "ne")
b("device_hold")
label("sd_event_ack")
store(0, 19, 0x30, 4)
ret()

# x0 LBA, x1 512-byte buffer. One PIO sector, no storage DMA.
label("read_sector")
imm(2, 0)
b("sector")
label("write_sector")
adr(2, "boot_policy")
load(2, 2)
cb(2, "write_profile_hold")
imm(2, 1)
label("sector")
sub(31, 31, 32)
store(30, 31, 24)
store(1, 31)
store(2, 31, 8)
mov(1, 0)
cb(21, "sector_address", True)
lsl(1, 1, 9)
label("sector_address")
imm(4, 0x00010200)
store(4, 19, 4, 4)
cb(2, "sector_read_command")
imm(0, 0x183A0000)
b("sector_issue")
label("sector_read_command")
imm(0, 0x113A0010)
label("sector_issue")
bl("sd_command")
load(2, 31, 8)
imm(0, 0x20)
cb(2, "sector_wait")
imm(0, 0x10)
label("sector_wait")
bl("sd_event")
load(3, 31)
load(2, 31, 8)
imm(5, 128)
cb(2, "sector_read_word")
label("sector_write_word")
load(4, 3, 0, 4)
store(4, 19, 0x20, 4)
add(3, 3, 4)
sub(5, 5, 1, True)
b("sector_write_word", "ne")
b("sector_done")
label("sector_read_word")
load(4, 19, 0x20, 4)
store(4, 3, 0, 4)
add(3, 3, 4)
sub(5, 5, 1, True)
b("sector_read_word", "ne")
label("sector_done")
imm(0, 2)
bl("sd_event")
load(2, 31, 8)
cb(2, "sector_return")
imm(9, 1024)
label("sd_ready_status")
imm(0, 0x0D1A0000)
mov(1, 22)
bl("sd_command")
imm(4, 0x1F00)
bit_and(0, 0, 4)
cmpi(0, 0x900)
b("sector_return", "eq")
sub(9, 9, 1, True)
b("sd_ready_status", "ne")
b("device_hold")
label("sector_return")
load(30, 31, 24)
add(31, 31, 32)
ret()

label("device_hold")
call_message("device_msg")
b("park")

label("filesystem")
read_lba(16, "intent")
hash_sector("intent", HASH_OFFSET)
adr(1, "intent")
load(2, 1, HASH_OFFSET)
cmp(0, 2)
b("fixture_hold", "ne")
load(0, 1)
imm(2, INTENT)
cmp(0, 2)
b("fixture_hold", "ne")
load(0, 1, 32)
imm(2, FILE_KEY)
cmp(0, 2)
b("fixture_hold", "ne")
load(0, 1, 8)
cmpi(0, 3)
b("fixture_hold", "hi")
imm(0, 64)
adr(1, "header_a")
adr(2, "file_a")
bl("scan_slot")
mov(23, 0)
imm(0, 66)
adr(1, "header_b")
adr(2, "file_b")
bl("scan_slot")
cmp(23, 0)
b("select_a", "hi")
b("select_b", "lo")
cb(0, "no_head")
adr(0, "header_a")
adr(1, "header_b")
bl("equal_sector")
cb(0, "conflict_hold")
adr(0, "file_a")
adr(1, "file_b")
bl("equal_sector")
cb(0, "conflict_hold")
b("select_a")

label("select_b")
mov(23, 0)
imm(24, 66)
adr(25, "header_b")
adr(26, "file_b")
b("head_selected")
label("select_a")
imm(24, 64)
adr(25, "header_a")
adr(26, "file_a")
label("head_selected")
adr(0, "boot_policy")
load(1, 0)
cb(1, "report_recovery")
adr(0, "intent")
load(1, 0, 8)
cb(1, "report_recovery")
load(1, 0, 16)
cb(1, "conflict_hold")
add(27, 1, 1)
tb(27, 63, "conflict_hold", True)
cmp(23, 27)
b("compare_replay", "eq")
cmp(23, 1)
b("conflict_hold", "ne")
load(2, 0, 24)
cb(2, "fixture_hold")
load(2, 0, 40)
cb(2, "fixture_hold")
cmpi(2, 512)
b("fixture_hold", "hi")
read_lba(17, "proposed_file")
hash_sector("proposed_file", 512)
adr(1, "intent")
load(2, 1, 48)
cmp(0, 2)
b("fixture_hold", "ne")
imm(28, 130)
g(28, 28, 24, 0xCB000000, "sub register")

# Invalidate the old inactive slot before replacing its payload. Replacing
# data first could otherwise make a previously invalid commit valid again.
mov(0, 28)
adr(1, "blank")
bl("write_sector")
mov(0, 28)
adr(1, "readback")
bl("read_sector")
adr(0, "readback")
adr(1, "blank")
bl("equal_sector")
cb(0, "readback_hold")
adr(0, "intent")
load(1, 0, 8)
cmpi(1, 3)
b("cut_after_invalidate", "eq")
add(0, 28, 1)
adr(1, "proposed_file")
bl("write_sector")
add(0, 28, 1)
adr(1, "readback")
bl("read_sector")
adr(0, "readback")
adr(1, "proposed_file")
bl("equal_sector")
cb(0, "readback_hold")
adr(0, "intent")
load(1, 0, 8)
cmpi(1, 2)
b("cut_after_payload", "eq")

# Publish the commit after both the invalidation and payload have been verified.
adr(25, "new_header")
imm(1, COMMIT)
store(1, 25)
store(27, 25, 8)
for offset in (24, 32, 40, 48):
    load(1, 0, offset)
    store(1, 25, offset - 8)
hash_sector("new_header", HASH_OFFSET)
store(0, 25, HASH_OFFSET)
mov(0, 28)
mov(1, 25)
bl("write_sector")
mov(0, 28)
adr(1, "readback")
adr(2, "checked_file")
bl("scan_slot")
cmp(0, 27)
b("readback_hold", "ne")
adr(0, "readback")
mov(1, 25)
bl("equal_sector")
cb(0, "readback_hold")
adr(0, "checked_file")
adr(1, "proposed_file")
bl("equal_sector")
cb(0, "readback_hold")
mov(23, 27)
adr(26, "checked_file")
call_message("commit_msg")
b("report_head")

label("compare_replay")
for offset in (24, 40, 48):
    load(1, 0, offset)
    load(2, 25, offset - 8)
    cmp(1, 2)
    b("conflict_hold", "ne")
call_message("replay_msg")
b("report_head")

label("report_recovery")
call_message("recovery_msg")
label("report_head")
call_message("head_prefix")
mov(0, 23)
bl("show_word")
call_message("newline")
call_message("file_prefix")
load(27, 25, 32)
label("report_byte")
load(0, 26, 0, 1)
bl("show_byte")
add(26, 26, 1)
sub(27, 27, 1, True)
b("report_byte", "ne")
call_message("newline")
call_message("done_msg")
b("park")

# Scan an on-disk generation. A bad commit or payload yields generation 0.
# Device I/O failure is a distinct hold and does not look like corruption.
label("scan_slot")
sub(31, 31, 32)
store(30, 31, 24)
store(0, 31)
store(1, 31, 8)
store(2, 31, 16)
bl("read_sector")
load(0, 31, 8)
load(1, 0)
imm(2, COMMIT)
cmp(1, 2)
b("invalid_slot", "ne")
load(1, 0, 8)
cb(1, "invalid_slot")
tb(1, 63, "invalid_slot", True)
load(1, 0, 16)
cb(1, "invalid_slot")
load(1, 0, 24)
imm(2, FILE_KEY)
cmp(1, 2)
b("invalid_slot", "ne")
load(1, 0, 32)
cb(1, "invalid_slot")
cmpi(1, 512)
b("invalid_slot", "hi")
imm(1, HASH_OFFSET)
bl("checksum")
load(2, 31, 8)
load(1, 2, HASH_OFFSET)
cmp(0, 1)
b("invalid_slot", "ne")
load(0, 31)
add(0, 0, 1)
load(1, 31, 16)
bl("read_sector")
load(0, 31, 16)
imm(1, 512)
bl("checksum")
load(2, 31, 8)
load(1, 2, 40)
cmp(0, 1)
b("invalid_slot", "ne")
load(0, 2, 8)
b("scan_done")
label("invalid_slot")
imm(0, 0)
label("scan_done")
load(30, 31, 24)
add(31, 31, 32)
ret()

# FNV-1a protects against accidental tears in this disposable local format.
# It provides neither authentication nor an adversarial collision boundary.
label("checksum")
imm(2, 14695981039346656037)
imm(3, 1099511628211)
label("checksum_byte")
load(4, 0, 0, 1)
eor(2, 2, 4)
mul(2, 2, 3)
add(0, 0, 1)
sub(1, 1, 1, True)
b("checksum_byte", "ne")
mov(0, 2)
ret()

label("equal_sector")
imm(4, 64)
label("compare_word")
load(2, 0)
load(3, 1)
cmp(2, 3)
b("sectors_differ", "ne")
add(0, 0, 8)
add(1, 1, 8)
sub(4, 4, 1, True)
b("compare_word", "ne")
imm(0, 1)
ret()
label("sectors_differ")
imm(0, 0)
ret()

label("show_word")
sub(31, 31, 32)
store(30, 31, 24)
store(0, 31)
imm(1, 8)
store(1, 31, 8)
label("show_word_byte")
load(0, 31)
lsr(0, 0, 56)
bl("show_byte")
load(0, 31)
lsl(0, 0, 8)
store(0, 31)
load(1, 31, 8)
sub(1, 1, 1, True)
store(1, 31, 8)
b("show_word_byte", "ne")
load(30, 31, 24)
add(31, 31, 32)
ret()

label("show_byte")
adr(1, "hex_digits")
lsr(2, 0, 4)
imm(3, 15)
bit_and(0, 0, 3)
add_reg(2, 1, 2)
add_reg(0, 1, 0)
load(2, 2, 0, 1)
load(3, 0, 0, 1)
adr(0, "hex_pair")
store(2, 0, 0, 1)
store(3, 0, 1, 1)
b("print")

label("cut_after_invalidate")
call_message("invalidated_msg")
b("park")
label("cut_after_payload")
call_message("staged_msg")
b("park")
label("no_head")
call_message("no_head_msg")
b("park")
label("conflict_hold")
call_message("conflict_msg")
b("park")
label("readback_hold")
call_message("readback_msg")
b("park")
label("write_profile_hold")
call_message("write_profile_msg")
b("park")
label("fixture_hold")
call_message("fixture_msg")
b("park")

for name, message in (
    ("boot_msg", "MSS R011 AARCH64 BCM2711 PL011 PASS"),
    ("sd_msg", "MSS SDHCI CARD READY"),
    ("emmc2_msg", "MSS SDHCI EMMC2"),
    ("arasan_msg", "MSS SDHCI ARASAN"),
    ("device_msg", "MSS HOLD SD_IO"),
    ("fixture_msg", "MSS HOLD MEDIA_IDENTITY"),
    ("no_head_msg", "MSS HOLD NO_RECOVERABLE_HEAD"),
    ("conflict_msg", "MSS HOLD GENERATION_CONFLICT"),
    ("readback_msg", "MSS HOLD SD_READBACK"),
    ("write_profile_msg", "MSS HOLD RECOVERY_READ_ONLY"),
    ("invalidated_msg", "MSS CUT BEFORE_PAYLOAD"),
    ("staged_msg", "MSS CUT BEFORE_COMMIT"),
    ("commit_msg", "MSS COMMIT VERIFIED"),
    ("replay_msg", "MSS REPLAY VERIFIED"),
    ("recovery_msg", "MSS RECOVER VERIFIED"),
    ("done_msg", "MSS TERMINAL PASS"),
):
    label(name)
    blob(message.encode("ascii") + b"\r\n\0")
for name, text in (
    ("head_prefix", b"MSS HEAD "),
    ("file_prefix", b"MSS FILE "),
    ("newline", b"\r\n"),
    ("hex_digits", b"0123456789abcdef"),
):
    label(name)
    blob(text + b"\0")
space("hex_pair", 3)
rows.append([4, 8])
label("boot_policy")
rows.append([6, 0])
space("intent", 512)
for name in ("blank", "header_a", "header_b", "file_a", "file_b",
             "proposed_file", "new_header", "readback", "checked_file"):
    space(name, 512)
space("stack", 4096)
label("stack_top")

if __name__ == "__main__":
    output = Path(__file__).with_name("boot-a64.recipe.json")
    output.write_text("[\n" + ",\n".join(json.dumps(row, separators=(",", ":")) for row in rows) + "\n]\n",
                      encoding="ascii", newline="\n")
