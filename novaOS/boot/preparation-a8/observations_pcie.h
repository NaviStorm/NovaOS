// SPDX-License-Identifier: MIT
// Annexe descriptive optionnelle. Aucune opération MMIO, MDIO, PCI.Write ou
// modification de la configuration du pont. Les valeurs sont antérieures à EBS.
struct nova_obs_pcie {
    uint16_t index, segment;
    uint8_t bus, devfn, etat, commande;
    uint8_t type_port, acs, disponibles, actifs;
    uint16_t acs_cap, acs_ctl;
};
_Static_assert(sizeof(struct nova_obs_pcie) == sizeof(struct nova_a8_pci), "observation PCIe");

static bool nova_cfg32(EFI_PCI_IO_PROTOCOL *io, unsigned pos, UINT32 *val) {
    return pos <= 4092 && !(pos & 3) &&
        !io->Pci.Read(io, EfiPciIoWidthUint32, pos, 1, val) && *val != UINT32_MAX;
}

static bool nova_relever_pcie(EFI_PCI_IO_PROTOCOL *io, struct nova_obs_pcie *o) {
    UINT32 cs, pos, tete;
    if (!nova_cfg32(io, 4, &cs)) return false;
    o->commande = cs & 7;
    o->etat = 1; // Configuration conventionnelle lue, PCIe non déclaré.
    if (!(cs & (1u << 20))) return true;
    if (!nova_cfg32(io, 0x34, &pos)) return false;
    pos &= 255;
    uint64_t vus = 0;
    while (pos) {
        if (pos < 0x40 || pos > 0xfc || (pos & 3) || (vus & (1ull << (pos / 4))) ||
            !nova_cfg32(io, pos, &tete)) return false;
        vus |= 1ull << (pos / 4);
        if ((tete & 255) == 0x10) {
            unsigned version = (tete >> 16) & 15;
            if (o->etat == 2 || (version != 1 && version != 2)) return false;
            o->etat = 2;
            o->type_port = (tete >> 20) & 15;
        }
        pos = (tete >> 8) & 255;
    }
    if (o->etat != 2) return true;
    pos = 0x100;
    do {
        if (!nova_cfg32(io, pos, &tete)) return false;
        if (!tete) return pos == 0x100;
        unsigned id = tete & 65535, bit = 0, fin = pos + 4;
        if (!id || id == 65535 || !((tete >> 16) & 15)) return false;
        if (id == 0x0d || id == 0x0f || id == 0x13 || id == 0x1b) {
            UINT32 v;
            if (((tete >> 16) & 15) != 1 || !nova_cfg32(io, pos + 4, &v)) return false;
            fin = pos + (id == 0x13 ? 16 : 8);
            if (fin > 4096) return false;
            if (id == 0x0d) {
                if (o->acs) return false;
                o->acs = 1;
                o->acs_cap = (uint16_t)v;
                o->acs_ctl = (uint16_t)(v >> 16);
            } else {
                bit = id == 0x0f ? 1 : id == 0x13 ? 2 : 4;
                if (o->disponibles & bit) return false;
                o->disponibles |= bit;
                if (v & (id == 0x0f ? 1u << 31 : id == 0x13 ? 1u : 1u << 16))
                    o->actifs |= bit;
            }
        }
        pos = tete >> 20;
        if (pos && (pos < fin || pos > 4092 || (pos & 3))) return false;
    } while (pos);
    return true;
}

static void nova_notation_pcie(EFI_PCI_IO_PROTOCOL *io, const struct nova_a8_pci *f,
                               unsigned index, void *destination) {
    struct nova_obs_pcie a = {0}, b = {0};
    if (!nova_relever_pcie(io, &a) || !nova_relever_pcie(io, &b) ||
        memcmp(&a, &b, sizeof(a))) memset(&a, 0, sizeof(a));
    a.index = index;
    a.segment = f->segment;
    a.bus = f->bus;
    a.devfn = f->devfn;
    memcpy(destination, &a, sizeof(a));
}
