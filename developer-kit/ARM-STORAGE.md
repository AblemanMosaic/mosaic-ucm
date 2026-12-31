# AArch64 compiler and Pi storage recovery

Extract the kit on Windows and run [Build ARM Storage](BUILD-ARM-STORAGE.cmd). The command rebuilds the carried Mosaic toolchain when needed. MoMeCom combines the pinned compiler front end and typed lowering with the new AArch64 emitter. It generates native ARM64 instructions from the carried HLIR sources for each build. The build uses Windows PowerShell for byte transport and the Mosaic owner JSON importer for the early boot recipe.

The backend covers the inherited bounded-stream SH2 profile with integer operations, comparisons, typed arenas, calls, branches, loops, checked stack frames and explicit fault returns. It emits position-independent **MSSAABI1** modules for the Pi guest. The ten little-endian header words are magic, version, header length, total extent, entry, arena cell count, input capacity, output capacity, output arena offset and fuel. The caller supplies the cell arena, input length and fuel in x12, x13 and x14. The module returns output length in x0 or a typed refusal in the reserved upper range. Hosted formats, external imports, dynamic large arenas and the complete MCCT/Pi provider roster remain separate build work.

The assembler links nine source-built modules into three raw Pi images. The exact MCCT semantic kernel carried by the proven Pi R3 baseline now passes through the native MCCT front end and the AArch64 backend. The guest resolves it at /pi/semantic-kernel and runs its existing transition checks. The backend raises the native compiler's local-slot capacity within a checked 4 KiB frame limit and gives the MCCT runtime a bounded, caller-owned arena.

**kernel8.img** permits read-only work. **kernel8-stage.img** can stage a recovered file on the disposable media layout. **kernel8-interrupt.img** is the test image that stops after writing the first restored sector. The QEMU profile uses the BCM2711 PL011 and Arasan or EMMC2 SDHCI. The physical Pi firmware, board power and clock and peripheral handoff remain open.

## MFS namespace projection

The research brief specifies namespace, edition and representation semantics. This kit instantiates a bounded read-only projection of that design. A query sector at LBA 16 carries an expected namespace root, an operation mode and an absolute path with up to 32 bytes. The two-sector directory record at LBA 17 starts with the versioned **MFSNS001** domain. It has a generation and up to eight distinct entries. Each entry records a stable entity ID, edition, path, operation, content extent, and a BLAKE3 commitment. A separate **MFSOBJ01** domain binds the selected input bytes. Every input extent is within LBA 32–255.

The guest computes BLAKE3 through the existing source-built implementation before resolving and again before opening an entity edition. The profile checks lowercase ASCII paths and refuses ambiguous or unknown paths, damaged roots and changed bytes. It takes its expected root from the test query on the same image. Authentication, general directories and links, ACLs, ordinary filesystem APIs, resource leases, and canonical namespace publication remain open.

## R065 and SemCrys

The guest invokes the original R065 paired-journal reader and append source through the AArch64 compiler. It reproduces the exact 160-byte summary and 1,768-byte appended frame from the carried owner fixtures. Journal appends in this profile return their canonical frames. Publishing one into a live journal still requires its owner transaction boundary.

The same namespace opens the SemCrys SPV2 pack, verify and restore inputs. The guest reproduces the existing exact archive, digest and 6,500-byte restore result. It can stage the verified result at LBA 320 onward and publish a separate **MSSRCV01** staging receipt at LBA 319 after readback. A restart on the exact stopped disk fills only blank sectors and publishes the receipt. Repeating a completed restore recognizes the receipt and identical data. A conflicting sector, receipt or completed workspace holds before writing. The staging receipt binds the namespace root, entity, edition, length and domain-separated restored byte identity. It records local fixture continuity. Snapshot-wide dependency closure and independent recovery of a retained CPC backup remain open.

## Rehearsal

From the kit root after building, run these commands with Python 3 and the pinned local QEMU provider. Python runs the test harness. The build and Pi guest execute independently of it.

    python -B arm-storage/prove-guest.py . arm-storage-out/kernel8.img arm-storage-emmc2 EMMC2
    python -B arm-storage/prove-guest.py . arm-storage-out/kernel8.img arm-storage-arasan ARASAN

The test uses disposable SD images. It verifies the exact owner outputs, damage and ambiguity holds, and the writable restore interruption, resume and replay cases. The MFS and Mosaic Backup technical briefs arrived as proposed designs. CH014's P003 lifecycle and system-lock records are hosted receiving references. The Pi R3 archive supplies the physical baseline comparator and the exact semantic kernel source. [CH014 and Pi R3 source pins](arm-storage/CH014-PI-INPUTS.json) · [Remaining MSS work](profiles/REMAINING-MSS.md)
