# Freestanding capsule and media ABI

## Compiler capsule

All header words are unsigned 64-bit little-endian. The ten words are the bytes MSSKABI1, ABI version 1, header size 80, total capsule extent, entry offset from the capsule base, cell count, input byte capacity, output byte capacity, output arena byte offset, and fuel. The x86-64 text that follows uses relative calls and branches. The loader validates the extent, entry and arena bounds before use.

R12 holds the zeroed cell arena. The input uses one u64 cell per u8. R13 holds the actual input byte count and R14 holds the fuel budget. R15 points to the original return address so a nested refusal can unwind to the caller. The entry returns the output byte count in RAX. The 0xffffffffffffff00 range identifies a compiler-defined halt reason. The backend bounds stack use within the separate early kernel stack.

The boot-x64.recipe.json root has version 1, text records and data records. Record types are label (0), instruction or data bytes in hex (1), signed relative reference including width, symbol, trailing instruction bytes and addend (2), alignment (3), zero-fill (4), capsule inclusion (5), and the entry RVA plus matching PE relocation in writable data (6). The native linker measures the sections and resolves symbols before emitting the image.

## ATA media

The disposable 128-sector disk uses 512-byte sectors. LBA 1 through 11 contain MSSREQ01 frames. Each begins with the operation, payload byte length, and slot number as u64 little-endian, followed by its payload or the detached LBA. The data disk's four sectors at LBA 16 through 19 contain the detached R065 frame. The frame's first 1,768 bytes are bound to request 9. The other cases use inline payloads. Operation 5 binds the J* R048 scheduler fixture at 344 bytes in and 360 bytes out. Operation 6 binds the J* R048 modeled effect fixture at 200 bytes in and 128 bytes out.

LBA 65 through 75 contain MSSRCPT1 receipts. The fixed header lists slot, operation and result extent as u64 little-endian. The next 32 bytes contain the SHA-256 of the request sector and any detached payload. The result starts at offset 64. Unused bytes are zero and participate in the byte comparison. A cold run writes only empty receipt slots. Recognition and conflict handling leave the disk bytes in place.
