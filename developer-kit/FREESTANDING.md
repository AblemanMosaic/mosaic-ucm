# R010 freestanding x86-64 boot and runtime

Extract into a fresh Windows directory. Double-click [Build Freestanding](BUILD-FREESTANDING.cmd). It builds the native kit, prepares the local journal fixture, then generates BOOTX64.EFI, the FAT16 boot image, and the disposable request disk under **freestanding-out**. Double-click [Rehearse Freestanding](REHEARSE-FREESTANDING.cmd) to run five QEMU boots and produce the rehearsal receipt and serial logs.

The build uses the carried Mosaic bootstrap and Windows PowerShell for byte transport. MoMeCom reconstructs the freestanding compiler from the pinned Win64 compiler source and its target overlay. The backend emits relocatable x86-64 bounded-stream capsules with a register and memory ABI. MoMeCom reconstructs the EFI linker and FAT16 packer. The linker consumes the [native boot recipe](freestanding/boot-x64.recipe.json), resolves its symbols and relocations, attaches the seven live compiler outputs, and emits the EFI application. The original [mnemonic reference](freestanding/boot-x64.asm) documents the opcode recipes. The build has no NASM, Python, LLVM, or Linux dependency.

## Boot and device boundary

The QEMU PC starts this EFI application through the pinned EDK II firmware. The application allocates a bounded workspace, uses the final memory map key to leave Boot Services, and then replaces CR3, GDT, IDT and the stack before accessing the devices. Its four-level x86-64 identity map uses 2 MiB pages except where it splits the loaded image into 4 KiB pages. Code is read-only and executable. Data and the workspace are writable with execution disabled. The guest configures the 8259 PIC and PIT, observes real IRQ0 ticks, and uses the tick count with a poll-count ceiling to bound ATA waits. The profile has one CPU, a terminating trap handler, polled 16550 UART, and a one-sector LBA28 IDE primary-master transfer. General memory management, interrupt routing, scheduling, driver discovery and physical-device qualification remain open.

The QEMU rehearsal checks the exact installed QEMU and firmware provider identities already used by the Hosted workbench. Those files remain external dependencies for the rehearsal. The boot medium is read-only and the ATA request and receipt disk is a writable copy in the fresh occurrence. The guest issues ATA cache flush and verifies each new receipt by readback. ATA status polling is bounded and reports the operation phase and last status on failure. A readback mismatch has its own diagnostic. A separate QEMU process starts on the same data disk and recognizes all eleven receipts. The host compares the entire disk across restart. Other boots exercise a conflicting receipt, a malformed request, and an invalid R065 journal chain. Each holds without changing its disk.

## Native runtime bindings

| Capsule | Exact exercised surface |
| --- | --- |
| R059 | Valid, expired and wrong-generation preflight inputs. The verification flag, time and generation are supplied fixture values. |
| R065/R072 | Linked lifecycle transition and append-shape decisions from the existing MCCT project. |
| MFS head | Absence and committed-head observations derived by the existing journal rehearsal. |
| Mosaic SHA-256 | A digest over the actual request sector, plus the detached journal bytes when present. |
| R065 paired journal reader | Reads the 1,768-byte coordinator and custody frame over four ATA sectors, verifies the journal and returns the exact 160-byte terminal summary. |
| UCM J* R048 scheduler | Returns the complete logical schedule for the owner's sequential-visibility fixture. Both tasks observe 21. |
| UCM J* R048 modeled effect | Returns the full trace for the owner's in-memory file round-trip. The final value is the byte 01. |

The receipt area uses fixed slots. An empty slot takes a new result. A byte-identical prior result is recognized and the ATA write path is skipped. A conflicting prior result causes a hold. The on-disk receipt binds the request hash, operation, slot and result. This is a disposable early-runtime custody format with local fixtures. The R048 scheduler reports logical steps and the R048 effects operate on an in-memory model. Their fixture frames and full expected bytes were captured offline from the owner preparation route and verified against its reference. Live P/PPI dispatch, authenticated current-use UCM authority, AOK/CCO/CBAS orchestration, general filesystem services and power-loss qualification have separate requirements. [R048 fixture provenance](freestanding/jstar-fixtures/ORIGIN.json)

See the [capsule and disk ABI](freestanding/ABI.md) and [remaining system scope](profiles/REMAINING-MSS.md).
