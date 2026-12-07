/* SPDX-License-Identifier: MIT
 * ROM témoin du banc Q35, sans firmware UEFI, périphérique de boot ni pilote.
 * La réservation basse est privée à cette VM. La ROM ne fait aucune E/S PCI.
 */
.section .text.depart,"ax"
.code16
.global depart
depart:
    cli
    lgdtl %cs:(gdtr-depart)
    mov %cr0,%eax
    or $1,%eax
    mov %eax,%cr0
    ljmpl $8,$protege
.balign 8
gdt:
    .quad 0,0x00cf9a000000ffff,0x00cf92000000ffff,0x00af9a000000ffff
gdtr: .word .-gdt-1
      .long gdt
.code32
protege:
    mov $16,%eax
    mov %eax,%ds
    mov %eax,%es
    mov %eax,%ss
    movl $0xa003,0x9000
    mov $0xa000,%edi
    mov $0xb003,%eax
    mov $4,%ecx
1:  mov %eax,(%edi)
    add $4096,%eax
    add $8,%edi
    loop 1b
    mov $0xb000,%edi
    mov $0x83,%eax
    mov $2048,%ecx
2:  cmp $0x200083,%eax
    jne 6f
    or $24,%eax
6:  cmp $0xc0000000,%eax
    jb 3f
    or $24,%eax
3:  mov %eax,(%edi)
    and $0xffffffe7,%eax
    add $0x200000,%eax
    add $8,%edi
    loop 2b
    mov %cr4,%eax
    or $0x20,%eax
    mov %eax,%cr4
    mov $0x9000,%eax
    mov %eax,%cr3
    mov $0xc0000080,%ecx
    rdmsr
    or $0x100,%eax
    wrmsr
    mov %cr0,%eax
    or $0x80000000,%eax
    mov %eax,%cr0
    ljmpl $24,$longue
.code64
longue:
    mov $0x80000,%esp
    mov 0x5000,%rdi
    call relever
    mov $0x10000+0x54*16,%edi
    mov $traiter,%eax
    mov %ax,(%rdi)
    movw $24,2(%rdi)
    movb $0x8e,5(%rdi)
    shr $16,%eax
    mov %ax,6(%rdi)
    lidt idtr(%rip)
    cmpl $0,0x5008
    je classique
    mov $0x1b,%ecx
    rdmsr
    or $0x400,%eax
    wrmsr
    mov $0x80f,%ecx
    xor %edx,%edx
    mov $0x1ff,%eax
    wrmsr
    jmp pret
classique:
    mov $0xfee000f0,%eax
    movl $0x1ff,(%rax)
pret:
    movl $1,0x6040
    sti
4:  mov 0x6050,%eax
    cmp 0x6054,%eax
    je 5f
    call retirer
5:  pause
    jmp 4b
traiter:
    push %rax
    push %rcx
    push %rdx
    incl 0x6044
    cmpl $0,0x5008
    je eoi_classique
    xor %eax,%eax
    xor %edx,%edx
    mov $0x80b,%ecx
    wrmsr
    jmp retour
eoi_classique:
    mov $0xfee000b0,%eax
    movl $0,(%rax)
retour:
    incl 0x6048
    pop %rdx
    pop %rcx
    pop %rax
    iretq
idtr: .word 4095
      .quad 0x10000
.section .reset,"ax"
.code16
    ljmp $0xf000,$0
    .fill 11,1,0xff
