# SPDX-License-Identifier: MIT
"""Forcer une frontière de type avant la copie, sans modifier une PTE."""
from pathlib import Path
import sys

p = Path(sys.argv[1])
source = p.read_text()
i = source.index("    // Map 0->4GiB range to HHDM", source.index("static pagemap_t build_pagemap("))
# Un module factice d’une page empêche la fusion de la prochaine allocation
# BOOTLOADER_RECLAIMABLE avec son voisin supérieur. Même placement A et B.
allocation = """    volatile uint64_t *temoin = ext_mem_alloc_type(4096, MEMMAP_KERNEL_AND_MODULES);
    temoin[0] = 0x5445535448444d32;
    temoin[1] = memmap_entries;
    temoin[2] = memmap[memmap_entries - 1].base;
"""
fin = source.index("    // Map all free memory regions", i)
constat = """    temoin[3] = memmap_entries;
    temoin[4] = memmap[memmap_entries - 1].base;
    temoin[5] = _memmap_entries;
    temoin[6] = _memmap[_memmap_entries - 1].base;
"""
p.write_text(source[:i] + allocation + source[i:fin] + constat + source[fin:])
