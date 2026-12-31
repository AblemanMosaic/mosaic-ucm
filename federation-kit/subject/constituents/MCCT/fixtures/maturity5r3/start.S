.text
.globl _start
.type _start, %function
_start:
#if defined(__aarch64__)
    bl run
    mov x8, #93
    svc #0
    brk #0
#elif defined(__riscv) && __riscv_xlen == 64
    call run
    li a7, 93
    ecall
    ebreak
#else
#error Unsupported receiver target
#endif
.size _start, .-_start
.section .note.GNU-stack,"",%progbits
