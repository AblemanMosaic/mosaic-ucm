; MSS x86-64 EFI entry and bounded early-kernel device binding.
; The SH2 capsules embedded below are compiler output, not hand-written kernels.
bits 64
default rel

%define TEXT_RVA 0x1000
%define DATA_RVA 0x40000
%define RELOC_RVA 0x60000
%define MAP_CAPACITY 65536
%define ARENA_BYTES 33554432
%define ARENA_PAGES 8192
%define STACK_TOP  ARENA_BYTES
%define TABLE_BASE ARENA_BYTES-0x40000
%define MAX_CELLS 4000000
%define CASE_COUNT 11
%define RECEIPT_LBA 64
%define JOURNAL_LBA 16
%define JOURNAL_LENGTH 1768
%define REQUEST_MAGIC 0x313051455253534d
%define RECEIPT_MAGIC 0x315450435253534d
%define CAPSULE_MAGIC 0x314942414b53534d

section .header start=0 vstart=0
dw 0x5a4d
times 0x3c-($-$$) db 0
dd pe
times 0x80-($-$$) db 0
pe:
db 'PE',0,0
dw 0x8664,3
dd 0,0,0
dw optional_end-optional,0x22
optional:
dw 0x20b
db 0,0
dd text_file_size,data_file_size+reloc_file_size,0
dd efi_entry,TEXT_RVA
dq 0
dd 4096,512
dw 0,0,0,0,0,0
dd 0,RELOC_RVA+4096,512,0
dw 10,0
dq 1048576,4096,1048576,4096
dd 0,16
times 5 dq 0
dd RELOC_RVA,12
times 10 dq 0
optional_end:
db '.text',0,0,0
dd text_extent,TEXT_RVA,text_file_size,512,0,0
dw 0,0
dd 0x60000020
db '.data',0,0,0
dd data_extent,DATA_RVA,data_file_size,512+text_file_size,0,0
dw 0,0
dd 0xc0000040
db '.reloc',0,0
dd 12,RELOC_RVA,reloc_file_size,512+text_file_size+data_file_size,0,0
dw 0,0
dd 0x42000040
times 512-($-$$) db 0

section .text follows=.header vstart=TEXT_RVA align=512
efi_entry:
    sub rsp, 0x38
    mov [image_handle], rcx
    mov rax, [rdx+0x60]
    mov [boot_services], rax
    mov ecx, 1                   ; AllocateMaxAddress
    mov edx, 2                   ; EfiLoaderData
    mov r8d, ARENA_PAGES
    lea r9, [arena_address]
    mov eax, 0xffffffff
    mov [r9], rax
    mov rax, [boot_services]
    call [rax+0x28]
    test rax, rax
    jnz firmware_fail
    mov dword [attempts], 3
.map:
    mov qword [map_size], MAP_CAPACITY
    lea rcx, [map_size]
    lea rdx, [memory_map]
    lea r8, [map_key]
    lea r9, [descriptor_size]
    lea rax, [descriptor_version]
    mov [rsp+0x20], rax
    mov rax, [boot_services]
    call [rax+0x38]              ; GetMemoryMap
    test rax, rax
    jnz firmware_fail
    mov rcx, [image_handle]
    mov rdx, [map_key]
    mov rax, [boot_services]
    call [rax+0xe8]              ; no firmware entry after success
    test rax, rax
    jz kernel_entry
    mov rdx, 0x8000000000000002  ; EFI_INVALID_PARAMETER, map key changed
    cmp rax, rdx
    jne firmware_fail
    dec dword [attempts]
    jnz .map
firmware_fail:
    add rsp, 0x38
    mov rax, 0x8000000000000001
    ret

kernel_entry:
    cli
    cld
    mov rsp, [arena_address]
    add rsp, STACK_TOP
    xor ebp, ebp
    call uart_init
    lea rsi, [hello]
    call serial_text
    call take_address_space
    call install_segments
    call install_idt
    lea rsi, [memory_ready]
    call serial_text
    call start_clock
    lea rsi, [clock_ready]
    call serial_text
    mov qword [request_slot], 1
.next:
    mov eax, dword [request_slot]
    lea rdi, [request_sector]
    call ata_read
    test eax, eax
    jnz device_fail
    mov rax, REQUEST_MAGIC
    cmp [request_sector], rax
    jne protocol_fail
    mov rax, [request_slot]
    cmp [request_sector+24], rax
    jne protocol_fail
    mov rax, [request_sector+8]
    cmp rax, 1
    je .preflight
    cmp rax, 2
    je .storage
    cmp rax, 4
    je .journal
    cmp rax, 5
    je .scheduler
    cmp rax, 6
    je .effect
    cmp rax, 3
    jne protocol_fail
    lea rbx, [head_cap]
    lea r10, [head_end]
    mov r13d, 112
    mov r11d, 1
    jmp .run
.journal:
    cmp qword [request_sector+16], JOURNAL_LENGTH
    jne protocol_fail
    cmp qword [request_sector+32], JOURNAL_LBA
    jne protocol_fail
    xor ebx, ebx
.journal_sector:
    mov eax, ebx
    add eax, JOURNAL_LBA
    mov edx, ebx
    shl edx, 9
    lea rdi, [journal_frame]
    add rdi, rdx
    call ata_read
    test eax, eax
    jnz device_fail
    inc ebx
    cmp ebx, 4
    jb .journal_sector
    lea rbx, [journal_cap]
    lea r10, [journal_end]
    mov r13d, JOURNAL_LENGTH
    mov r11d, 160
    jmp .run
.scheduler:
    lea rbx, [scheduler_cap]
    lea r10, [scheduler_end]
    mov r13d, 344
    mov r11d, 360
    jmp .run
.effect:
    lea rbx, [effect_cap]
    lea r10, [effect_end]
    mov r13d, 200
    mov r11d, 128
    jmp .run
.storage:
    lea rbx, [storage_cap]
    lea r10, [storage_end]
    mov r13d, 5
    mov r11d, 8
    jmp .run
.preflight:
    lea rbx, [preflight_cap]
    lea r10, [preflight_end]
    mov r13d, 64
    mov r11d, 8
.run:
    cmp [request_sector+16], r13
    jne protocol_fail
    mov [result_extent], r11
    lea rdi, [receipt_expected]
    xor eax, eax
    mov ecx, 64
    rep stosq
    mov rax, RECEIPT_MAGIC
    mov [receipt_expected], rax
    mov rax, [request_slot]
    mov [receipt_expected+8], rax
    mov rax, [request_sector+8]
    mov [receipt_expected+16], rax
    mov [receipt_expected+24], r11
    lea rsi, [request_sector+32]
    cmp qword [request_sector+8], 4
    jne .invoke
    lea rsi, [journal_frame]
.invoke:
    lea rdi, [receipt_expected+64]
    call capsule_invoke
    cmp rax, [result_extent]
    jne kernel_fail

    lea rdi, [hash_input]
    mov byte [rdi], 3            ; SHA-256 INITIAL | FINAL
    add rdi, 41
    lea rsi, [request_sector]
    mov ecx, 64
    rep movsq
    mov r13d, 553
    cmp qword [request_sector+8], 4
    jne .digest
    lea rsi, [journal_frame]
    mov ecx, JOURNAL_LENGTH
    rep movsb
    add r13d, JOURNAL_LENGTH
.digest:
    lea rbx, [digest_cap]
    lea r10, [digest_end]
    mov r11d, 32
    lea rsi, [hash_input]
    lea rdi, [receipt_expected+32]
    call capsule_invoke
    cmp rax, 32
    jne kernel_fail

    mov eax, dword [request_slot]
    add eax, RECEIPT_LBA
    lea rdi, [receipt_observed]
    call ata_read
    test eax, eax
    jnz device_fail
    lea rdi, [receipt_observed]
    xor eax, eax
    mov ecx, 64
    repe scasq
    jne .check_prior
    mov eax, dword [request_slot]
    add eax, RECEIPT_LBA
    lea rsi, [receipt_expected]
    call ata_write
    test eax, eax
    jnz device_fail
    mov eax, dword [request_slot]
    add eax, RECEIPT_LBA
    lea rdi, [receipt_observed]
    call ata_read
    test eax, eax
    jnz device_fail
    call compare_receipt
    jne readback_fail
    lea rsi, [stored]
    jmp .log
.check_prior:
    call compare_receipt
    jne conflict_fail
    lea rsi, [replayed]
.log:
    call serial_text
    mov eax, dword [request_slot]
    cmp eax, 10
    jb .last_digit
    push rax
    mov al, '1'
    call uart_char
    pop rax
    sub eax, 10
.last_digit:
    add al, '0'
    call uart_char
    mov al, ' '
    call uart_char
    mov al, [receipt_expected+64]
    call serial_hex
    lea rsi, [newline]
    call serial_text
    inc qword [request_slot]
    cmp qword [request_slot], CASE_COUNT
    jbe .next
    lea rsi, [done]
    call serial_text
    mov eax, 0x10
    jmp finish

; Convert bytes to SH2 cells and invoke the compiler-generated entry.
; RBX capsule start, R10 capsule end, R13 input length, R11 expected u8 output capacity.
; RSI input bytes, RDI destination. RAX returns the exact output count or a fault code.
capsule_invoke:
    push rdi
    push r11
    push rbx
    mov rax, CAPSULE_MAGIC
    cmp [rbx], rax
    jne kernel_fail
    cmp qword [rbx+8], 1
    jne kernel_fail
    cmp qword [rbx+16], 80
    jne kernel_fail
    sub r10, rbx
    cmp r10, [rbx+24]
    jne kernel_fail
    mov r9, [rbx+32]
    cmp r9, 80
    jb kernel_fail
    cmp r9, r10
    jae kernel_fail
    cmp r13, [rbx+48]
    ja kernel_fail
    cmp r11, [rbx+56]
    ja kernel_fail
    mov rcx, [rbx+40]
    cmp rcx, MAX_CELLS
    ja kernel_fail
    lea r8, [rcx*8]
    mov rdx, [rbx+64]
    test rdx, 7
    jnz kernel_fail
    mov rax, [rbx+48]
    cmp rax, MAX_CELLS
    ja kernel_fail
    shl rax, 3
    cmp rdx, rax                 ; input cells end at declared output base
    jne kernel_fail
    mov rax, [rbx+56]
    cmp rax, MAX_CELLS
    ja kernel_fail
    lea rax, [rdx+rax*8]
    cmp rax, r8
    ja kernel_fail
    mov r14, [rbx+72]
    test r14, r14
    jz kernel_fail
    mov r12, [arena_address]
    mov rdi, r12
    xor eax, eax
    rep stosq
    mov rdi, r12
    mov rcx, r13
    jrcxz .entry
.unpack:
    movzx eax, byte [rsi]
    stosq
    inc rsi
    dec rcx
    jnz .unpack
.entry:
    lea r15, [rsp-8]             ; target for a nested SH2 refusal
    add r9, rbx
    call r9
    pop rbx
    pop r11
    pop rdi
    cmp rax, -256
    jae runtime_fail
    cmp rax, r11
    ja kernel_fail
    mov rcx, rax
    mov rsi, [rbx+64]
    add rsi, r12
.pack:
    test rcx, rcx
    jz .ret
    mov dl, [rsi]
    mov [rdi], dl
    add rsi, 8
    inc rdi
    dec rcx
    jmp .pack
.ret:
    ret

compare_receipt:
    lea rsi, [receipt_expected]
    lea rdi, [receipt_observed]
    mov ecx, 64
    repe cmpsq
    ret

; Native 16550 UART, polled with a finite timeout.
uart_init:
    mov dx, 0x3f9
    xor al, al
    out dx, al
    mov dx, 0x3fb
    mov al, 0x80
    out dx, al
    mov dx, 0x3f8
    mov al, 1
    out dx, al
    inc dx
    xor al, al
    out dx, al
    mov dx, 0x3fb
    mov al, 3
    out dx, al
    mov dx, 0x3fa
    mov al, 0xc7
    out dx, al
    mov dx, 0x3fc
    mov al, 3
    out dx, al
    ret
uart_char:
    mov ah, al
    mov dx, 0x3fd
    mov ecx, 200000
.poll:
    in al, dx
    test al, 0x20
    jnz .send
    loop .poll
    ret
.send:
    mov dx, 0x3f8
    mov al, ah
    out dx, al
    ret
serial_text:
.loop:
    lodsb
    test al, al
    jz .done
    call uart_char
    jmp .loop
.done:
    ret
serial_hex:
    mov bl, al
    shr al, 4
    lea rsi, [digits]
    movzx eax, al
    mov al, [rsi+rax]
    call uart_char
    movzx eax, bl
    and eax, 15
    mov al, [rsi+rax]
    jmp uart_char

; QEMU PC/PIIX IDE primary master. Only one-sector LBA28 operations are exposed.
; The private boot caller supplies the LBA and the exact 512-byte buffers.
ata_select:
    mov r8d, eax
    mov dx, 0x1f6
    shr eax, 24
    and al, 15
    or al, 0xe0
    out dx, al
    mov byte [ata_phase], 1
    call ata_ready
    test eax, eax
    jnz .ret
    mov dx, 0x1f2
    mov al, 1
    out dx, al
    inc dx
    mov eax, r8d
    out dx, al
    inc dx
    shr eax, 8
    out dx, al
    inc dx
    shr eax, 8
    out dx, al
    xor eax, eax
.ret:
    ret
ata_ready:
    xor r9d, r9d
    jmp ata_wait
ata_drq:
    mov r9d, 8
ata_wait:
    ; Sample alternate status first to give the device time to settle.
    mov dx, 0x3f6
    in al, dx
    in al, dx
    in al, dx
    in al, dx
    mov dx, 0x1f7
    mov ecx, 8000000
    mov r11, [kernel_ticks]
    add r11, 250
.poll:
    in al, dx
    mov byte [ata_status], al
    test al, 0x80
    jnz .retry
    test al, 0x21
    jnz .failed
    and al, 0x48
    mov r10b, r9b
    or r10b, 0x40
    cmp al, r10b
    je .pass
.retry:
    cmp [kernel_ticks], r11
    jae .failed
    loop .poll
.failed:
    mov eax, 1
    ret
.pass:
    xor eax, eax
    ret
ata_read:
    call ata_select
    test eax, eax
    jnz .ret
    mov dx, 0x1f7
    mov al, 0x20
    out dx, al
    mov byte [ata_phase], 2
    call ata_drq
    test eax, eax
    jnz .ret
    mov dx, 0x1f0
    mov ecx, 256
    rep insw
    mov byte [ata_phase], 3
    jmp ata_ready
.ret:
    ret
ata_write:
    call ata_select
    test eax, eax
    jnz .ret
    mov dx, 0x1f7
    mov al, 0x30
    out dx, al
    mov byte [ata_phase], 4
    call ata_drq
    test eax, eax
    jnz .ret
    mov dx, 0x1f0
    mov ecx, 256
    rep outsw
    mov byte [ata_phase], 5
    call ata_ready
    test eax, eax
    jnz .ret
    mov dx, 0x1f7
    mov al, 0xe7               ; ATA cache flush
    out dx, al
    mov byte [ata_phase], 6
    jmp ata_ready
.ret:
    ret

; Replace firmware translation and segmentation before using kernel devices.
; The 4 GiB identity map is writable and non-executable except for the
; page-aligned loaded .text extent. Split just the overlapping large pages.
take_address_space:
    mov rax, cr4
    test eax, 0x1000            ; LA57 is outside this profile
    jnz memory_fail
    lea r9, [memory_map_end]
    mov edx, 0xffffffff
    cmp r9, rdx
    ja memory_fail
    cmp rsp, rdx
    ja memory_fail
    mov eax, 0x80000000
    cpuid
    cmp eax, 0x80000001
    jb memory_fail
    mov eax, 0x80000001
    cpuid
    test edx, 1 << 20           ; execute-disable support
    jz memory_fail
    lea r9, [efi_entry]
    lea r10, [text_end]
    test r9d, 4095
    jnz memory_fail
    mov r8, [arena_address]
    add r8, TABLE_BASE
    test r8d, 4095
    jnz memory_fail
    mov rdi, r8
    xor eax, eax
    mov ecx, 4096               ; six base tables and up to two split tables
    rep stosq
    lea rax, [r8+4096]
    or rax, 3
    mov [r8], rax               ; PML4 entry for lower canonical region
    lea rdi, [r8+4096]
    lea rax, [r8+8192]
    or rax, 3
    mov ecx, 4
.pdpt:
    stosq
    add rax, 4096
    loop .pdpt
    lea rdi, [r8+8192]
    mov rax, 0x8000000000000083 ; 2 MiB, present, writable, execute disabled
    mov ecx, 2048
.pd:
    stosq
    add rax, 0x200000
    loop .pd
    mov rbx, r9
    and rbx, -0x200000
    lea r11, [r8+24576]
.split_page:
    mov rdi, rbx
    shr rdi, 21
    lea rax, [r11+3]
    mov [r8+rdi*8+8192], rax
    mov rdi, r11
    mov rdx, rbx
    mov ecx, 512
.pte:
    mov rax, rdx
    or rax, 1
    cmp rdx, r9
    jb .data_page
    cmp rdx, r10
    jb .put_page
.data_page:
    or rax, 2
    bts rax, 63
.put_page:
    stosq
    add rdx, 4096
    loop .pte
    add r11, 4096
    add rbx, 0x200000
    cmp rbx, r10
    jb .split_page
    mov ecx, 0xc0000080
    rdmsr
    bts eax, 11                 ; EFER.NXE
    wrmsr
    mov rax, cr4
    and rax, -129              ; clear PGE to invalidate global firmware mappings
    mov cr4, rax
    mov cr3, r8
    mov rax, cr0
    bts rax, 16                 ; CR0.WP also protects text in supervisor mode
    mov cr0, rax
    ret

install_segments:
    lea rax, [gdt]
    mov [gdtr+2], rax
    lgdt [gdtr]
    push qword 8
    lea rax, [.switched]
    push rax
    retfq
.switched:
    mov eax, 16
    mov ds, ax
    mov es, ax
    mov ss, ax
    ret

install_idt:
    lea rdi, [idt]
    lea r8, [trap_entry]
    mov ecx, 256
    mov ax, cs
.row:
    cmp ecx, 224
    jne .check_fault
    lea r8, [timer_entry]
    jmp .write_gate
.check_fault:
    cmp ecx, 242
    jne .write_gate
    lea r8, [page_fault_entry]
.write_gate:
    mov [rdi], r8w
    mov [rdi+2], ax
    mov word [rdi+4], 0x8e00
    mov rdx, r8
    shr rdx, 16
    mov [rdi+6], dx
    shr rdx, 16
    mov [rdi+8], edx
    mov dword [rdi+12], 0
    lea r8, [trap_entry]
    add rdi, 16
    loop .row
    lea rax, [idt]
    mov [idtr+2], rax
    lidt [idtr]
    ret

; The QEMU PC route uses the primary 8259 PIC and PIT channel 0.
; Keep every IRQ but IRQ0 masked. Two actual interrupts qualify the clock
; before the ATA driver can use it as a separate timeout.
start_clock:
    mov al, 0xff
    out 0x21, al
    out 0xa1, al
    mov al, 0x11
    out 0x20, al
    out 0xa0, al
    mov al, 0x20
    out 0x21, al
    mov al, 0x28
    out 0xa1, al
    mov al, 4
    out 0x21, al
    mov al, 2
    out 0xa1, al
    mov al, 1
    out 0x21, al
    out 0xa1, al
    mov al, 0xff
    out 0xa1, al
    mov al, 0x34
    out 0x43, al
    mov ax, 11932              ; approximately 100 Hz
    out 0x40, al
    mov al, ah
    out 0x40, al
    mov al, 0xfe
    out 0x21, al
    sti
    mov ecx, 16000000
.await_ticks:
    cmp qword [kernel_ticks], 2
    jae .ret
    pause
    loop .await_ticks
    lea rsi, [bad_clock]
    jmp fatal
.ret:
    ret

timer_entry:
    push rax
    inc qword [kernel_ticks]
    mov al, 0x20
    out 0x20, al
    pop rax
    iretq

trap_entry:
    lea rsi, [bad_trap]
    jmp fatal
page_fault_entry:
    lea rsi, [bad_page]
    call serial_text
    mov al, [rsp]
    call serial_hex
    lea rsi, [newline]
    jmp fatal
protocol_fail:
    lea rsi, [bad_protocol]
    jmp fatal
device_fail:
    lea rsi, [bad_device]
    call serial_text
    mov al, [ata_phase]
    call serial_hex
    mov al, ' '
    call uart_char
    mov al, [ata_status]
    call serial_hex
    lea rsi, [newline]
    jmp fatal
readback_fail:
    lea rsi, [bad_readback]
    jmp fatal
kernel_fail:
    lea rsi, [bad_kernel]
    jmp fatal
runtime_fail:
    lea rsi, [runtime_refusal]
    jmp fatal
memory_fail:
    lea rsi, [bad_memory]
fatal:
    call serial_text
    mov eax, 0x11
    jmp finish
conflict_fail:
    lea rsi, [conflict]
    call serial_text
    mov eax, 0x12
finish:
    mov dx, 0xf4
    out dx, eax
    cli
.freeze:
    hlt
    jmp .freeze

hello: db 'MSS R010 X64 EXIT_BOOT_SERVICES PASS',13,10,0
memory_ready: db 'MSS KERNEL CR3 GDT IDT WX PASS',13,10,0
clock_ready: db 'MSS KERNEL PIT IRQ0 PASS',13,10,0
done: db 'MSS TERMINAL PASS',13,10,0
stored: db 'MSS STORE ',0
replayed: db 'MSS REPLAY ',0
conflict: db 'MSS HOLD RECEIPT_CONFLICT',13,10,0
bad_protocol: db 'MSS HOLD REQUEST_FRAME',13,10,0
bad_device: db 'MSS HOLD ATA_IO phase/status ',0
bad_readback: db 'MSS HOLD ATA_READBACK_MISMATCH',13,10,0
bad_kernel: db 'MSS HOLD KERNEL_ABI',13,10,0
runtime_refusal: db 'MSS HOLD RUNTIME_REFUSAL',13,10,0
bad_memory: db 'MSS HOLD MEMORY_PROFILE',13,10,0
bad_trap: db 'MSS HOLD CPU_TRAP',13,10,0
bad_page: db 'MSS HOLD PAGE_FAULT ',0
bad_clock: db 'MSS HOLD CLOCK_PROFILE',13,10,0
digits: db '0123456789abcdef'
newline: db 13,10,0

align 16, db 0
preflight_cap: incbin "preflight.cap"
preflight_end:
align 16, db 0
storage_cap: incbin "storage.cap"
storage_end:
align 16, db 0
head_cap: incbin "head.cap"
head_end:
align 16, db 0
digest_cap: incbin "digest.cap"
digest_end:
align 16, db 0
journal_cap: incbin "journal.cap"
journal_end:
align 16, db 0
scheduler_cap: incbin "scheduler.cap"
scheduler_end:
align 16, db 0
effect_cap: incbin "effect.cap"
effect_end:
text_end:
text_extent equ $-$$
times (-($-$$)) & 511 db 0
text_file_size equ $-$$

section .data follows=.text vstart=DATA_RVA align=512
relocation_target: dq efi_entry
image_handle: dq 0
boot_services: dq 0
arena_address: dq 0
map_size: dq 0
map_key: dq 0
descriptor_size: dq 0
descriptor_version: dq 0
attempts: dd 0
ata_phase: db 0
ata_status: db 0
align 16, db 0
request_slot: dq 0
kernel_ticks: dq 0
result_extent: dq 0
idtr: dw 4095
      dq 0
gdtr: dw 23
      dq 0
gdt: dq 0,0x00af9a000000ffff,0x00cf92000000ffff
align 16, db 0
idt: times 4096 db 0
request_sector: times 512 db 0
receipt_expected: times 512 db 0
receipt_observed: times 512 db 0
hash_input: times 2321 db 0
journal_frame: times 2048 db 0
align 16, db 0
memory_map: times MAP_CAPACITY db 0
memory_map_end:
data_extent equ $-$$
times (-($-$$)) & 511 db 0
data_file_size equ $-$$

section .reloc follows=.data vstart=RELOC_RVA align=512
dd DATA_RVA,12
dw 0xa000,0                 ; one DIR64 on the relocation_target word
times (-($-$$)) & 511 db 0
reloc_file_size equ $-$$
