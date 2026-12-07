/* SPDX-License-Identifier: MIT */
ENTRY(depart)
SECTIONS {
  . = 0xf0000;
  .text : { *(.text.depart) *(.text*) *(.rodata*) }
  . = 0xffff0;
  .reset : { KEEP(*(.reset)) }
  /DISCARD/ : { *(.eh_frame*) *(.comment*) *(.note*) }
}
