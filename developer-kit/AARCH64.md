# AArch64 boot and SD recovery

On Windows, extract into a fresh folder and run [Build AArch64](BUILD-AARCH64.cmd). Then run [Rehearse AArch64](REHEARSE-AARCH64.cmd). The first command reconstructs the native toolchain when needed and builds the AArch64 assembler and recovery-sector formatter through MoMeCom. The native owner JSON importer produces a typed tape from [the boot recipe](aarch64/boot-a64.recipe.json). The assembler checks fields and resolves PC-relative branches and addresses. The two raw BCM2711 images are emitted under **aarch64-out**. [The optional recipe authoring shorthand](aarch64/author-boot.py) regenerates the same JSON; the normal build consumes the JSON directly.

## Device profile

QEMU loads the raw AArch64 image with its Raspberry Pi 4 machine. The guest parks secondary cores, establishes its own stack, initializes the BCM2711 PL011 and issues SD card commands and single-sector PIO transfers. It waits for the card's transfer-ready status after writing and verifies written sectors by reading them back. The board route checks the Pi baseline's EMMC2 address first and then the Arasan address. The rehearsal attaches the disposable card to each emulated controller separately and checks which controller the guest actually used. Physical EMMC2 clock, power, reset and boot handoff still require the owner board integration. The pinned Pi 4 R3 baseline is the hardware comparator. [QEMU BCM2838 controller model](https://github.com/qemu/qemu/blob/v10.1.0/hw/arm/bcm2838_peripherals.c)

The rehearsal uses the pinned QEMU executable, no guest network, and disposable 2 MiB SD images. The default **kernel8.img** only recovers, even if the card carries a pending write intent. **kernel8-commit.img** enables writes on this disposable format. Both images come from the same typed source, with a single profile byte selected by the assembler. Keep the test images and the write-enabled boot image with the emulator rehearsal.

## Recovery protocol

| LBA | Purpose |
| --- | --- |
| 16 | Checked intent with file identity, operation, expected base generation, transaction, payload length and payload checksum |
| 17 | Proposed payload |
| 64–65 | Generation A commit and file data |
| 66–67 | Generation B commit and file data |

Each slot holds one file of 1–512 bytes. A commit covers the generation, transaction, file key, logical length and full padded payload. The commit sector and intent sector each have their own checksum across bytes 0–503. The FNV-1a checksums detect accidental corruption in this local format.

The guest selects the newest valid generation and returns its file bytes over serial. When the newest slot is torn, it can read the prior valid file. An equal-generation disagreement or the absence of a valid head produces a hold. To publish, the guest invalidates and reads back the inactive commit first, stages and verifies the new payload, then writes and verifies the new commit sector. This order prevents old metadata from becoming valid again against a newly written payload. An exact repeat of an already committed request returns the committed file and skips all writes.

The rehearsal runs fourteen cases on each controller, for twenty-eight boots. It stops the commit guest after invalidation and after payload staging, then boots the recovery image on byte-identical copies of the stopped card. It checks both file contents and the entire disk. It also injects a torn commit and a torn payload, tests a replay disagreement, and checks corrupt and foreign media refusal.

The format is a single-file recovery profile. General MFS namespace, authenticated intents, canonical R065 journal and SemCrys backup binding, physical SD power-loss behavior, and the production Pi firmware, controller and peripheral paths remain open. See [remaining MSS work](profiles/REMAINING-MSS.md).
