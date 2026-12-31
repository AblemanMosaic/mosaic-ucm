.text
.globl call_checked
.type call_checked,@function
call_checked:
 push %rbx
 push %rbp
 push %rdi
 push %rsi
 push %r12
 push %r13
 push %r14
 push %r15
 sub $56,%rsp
 mov %r8,32(%rsp)
 mov %rdi,%r11
 mov %rcx,%r8
 mov %rsi,%rcx
 mov $1192960,%rbx
 mov $1192961,%rbp
 mov $1192962,%rdi
 mov $1192963,%rsi
 mov $1192964,%r12
 mov $1192965,%r13
 mov $1192966,%r14
 mov $1192967,%r15
 mov $6636294,%eax
 movq %rax,%xmm6
 mov $6636295,%eax
 movq %rax,%xmm7
 mov $6636296,%eax
 movq %rax,%xmm8
 mov $6636297,%eax
 movq %rax,%xmm9
 mov $6636298,%eax
 movq %rax,%xmm10
 mov $6636299,%eax
 movq %rax,%xmm11
 mov $6636300,%eax
 movq %rax,%xmm12
 mov $6636301,%eax
 movq %rax,%xmm13
 mov $6636302,%eax
 movq %rax,%xmm14
 mov $6636303,%eax
 movq %rax,%xmm15
 call *%r11
 xor %r10d,%r10d
 cmp $1192960,%rbx
 je .Lreg0
 or $1,%r10d
.Lreg0:
 cmp $1192961,%rbp
 je .Lreg1
 or $2,%r10d
.Lreg1:
 cmp $1192962,%rdi
 je .Lreg2
 or $4,%r10d
.Lreg2:
 cmp $1192963,%rsi
 je .Lreg3
 or $8,%r10d
.Lreg3:
 cmp $1192964,%r12
 je .Lreg4
 or $16,%r10d
.Lreg4:
 cmp $1192965,%r13
 je .Lreg5
 or $32,%r10d
.Lreg5:
 cmp $1192966,%r14
 je .Lreg6
 or $64,%r10d
.Lreg6:
 cmp $1192967,%r15
 je .Lreg7
 or $128,%r10d
.Lreg7:
 movdqu %xmm6,40(%rsp)
 cmpq $6636294,40(%rsp)
 jne .Lbad6
 cmpq $0,48(%rsp)
 je .Lxmm6
.Lbad6:
 or $256,%r10d
.Lxmm6:
 movdqu %xmm7,40(%rsp)
 cmpq $6636295,40(%rsp)
 jne .Lbad7
 cmpq $0,48(%rsp)
 je .Lxmm7
.Lbad7:
 or $512,%r10d
.Lxmm7:
 movdqu %xmm8,40(%rsp)
 cmpq $6636296,40(%rsp)
 jne .Lbad8
 cmpq $0,48(%rsp)
 je .Lxmm8
.Lbad8:
 or $1024,%r10d
.Lxmm8:
 movdqu %xmm9,40(%rsp)
 cmpq $6636297,40(%rsp)
 jne .Lbad9
 cmpq $0,48(%rsp)
 je .Lxmm9
.Lbad9:
 or $2048,%r10d
.Lxmm9:
 movdqu %xmm10,40(%rsp)
 cmpq $6636298,40(%rsp)
 jne .Lbad10
 cmpq $0,48(%rsp)
 je .Lxmm10
.Lbad10:
 or $4096,%r10d
.Lxmm10:
 movdqu %xmm11,40(%rsp)
 cmpq $6636299,40(%rsp)
 jne .Lbad11
 cmpq $0,48(%rsp)
 je .Lxmm11
.Lbad11:
 or $8192,%r10d
.Lxmm11:
 movdqu %xmm12,40(%rsp)
 cmpq $6636300,40(%rsp)
 jne .Lbad12
 cmpq $0,48(%rsp)
 je .Lxmm12
.Lbad12:
 or $16384,%r10d
.Lxmm12:
 movdqu %xmm13,40(%rsp)
 cmpq $6636301,40(%rsp)
 jne .Lbad13
 cmpq $0,48(%rsp)
 je .Lxmm13
.Lbad13:
 or $32768,%r10d
.Lxmm13:
 movdqu %xmm14,40(%rsp)
 cmpq $6636302,40(%rsp)
 jne .Lbad14
 cmpq $0,48(%rsp)
 je .Lxmm14
.Lbad14:
 or $65536,%r10d
.Lxmm14:
 movdqu %xmm15,40(%rsp)
 cmpq $6636303,40(%rsp)
 jne .Lbad15
 cmpq $0,48(%rsp)
 je .Lxmm15
.Lbad15:
 or $131072,%r10d
.Lxmm15:
 mov 32(%rsp),%r11
 mov %r10,(%r11)
 add $56,%rsp
 pop %r15
 pop %r14
 pop %r13
 pop %r12
 pop %rsi
 pop %rdi
 pop %rbp
 pop %rbx
 ret
.size call_checked,.-call_checked
.section .note.GNU-stack,"",@progbits
