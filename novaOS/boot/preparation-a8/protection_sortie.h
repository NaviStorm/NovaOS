// SPDX-License-Identifier: MIT
// Tables x86_64 futures du chargeur, révision 3, avant le premier AP.
// Ne modifie ni le CR3 du firmware ni un registre de périphérique.
static bool nova_feuille(pagemap_t p, uint64_t va, uint64_t pa, uint64_t droits) {
    uint64_t *table = p.top_level;
    if (p.levels != 4 && p.levels != 5) return false;
    for (int n = p.levels - 1; n >= 0; --n) {
        uint64_t e = table[(va >> (12 + n * 9)) & 511];
        if (!(e & 1)) return false;
        uint64_t adresse = e & UINT64_C(0x000ffffffffff000);
        if (!n)
            return adresse == pa && (e & (VMM_FLAG_NOEXEC | VMM_FLAG_WRITE | 4 | 8 | 16 | 128)) == droits;
        if ((e & 128) || !adresse) return false;
        table = (uint64_t *)(uintptr_t)adresse;
    }
    return false;
}

// Les segments ELF gardent leurs permissions d'exécution à leur adresse
// canonique. Aucune seconde vue HHDM exécutable ou plus inscriptible.
static bool nova_proteger(pagemap_t p, uint64_t hhdm, uint64_t phys, uint64_t virt,
                          const struct mem_range *r, size_t n, uint64_t copie, size_t taille) {
    if (!n || n == SIZE_MAX || !taille || copie > UINT64_MAX - taille || ((copie | taille | hhdm | phys | virt) & 4095)) return false;
    // Deux passes. Relire toutes les feuilles après la dernière subdivision.
    for (int passe = 0; passe < 2; ++passe) {
        for (size_t i = 0; i <= n; ++i) {
            uint64_t base = copie, longueur = taille, droits = VMM_FLAG_NOEXEC;
            if (i < n) {
                if (r[i].base < virt || __builtin_add_overflow(phys, r[i].base - virt, &base))
                    return false;
                longueur = r[i].length;
                if (r[i].permissions & MEM_RANGE_W) {
                    if (r[i].permissions & MEM_RANGE_X) return false;
                    droits |= VMM_FLAG_WRITE;
                }
            }
            if (!longueur || (base & 4095) || longueur > UINT64_MAX - 4095) return false;
            longueur = (longueur + 4095) & ~UINT64_C(4095);
            if (base > UINT64_MAX - longueur || hhdm > UINT64_MAX - (base + longueur - 1))
                return false;
            if (i < n && base < copie + taille && copie < base + longueur) return false;
            for (uint64_t a = base; a < base + longueur; a += 4096) {
                if (!passe) map_page(p, hhdm + a, a, droits, Size4KiB);
                else if (!nova_feuille(p, hhdm + a, a, droits)) return false;
            }
        }
    }
    return true;
}
