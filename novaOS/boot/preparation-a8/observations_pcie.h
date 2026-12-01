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
    return true;
}

// 2 : complet, 3 : lecture inaccessible, 4 : structure invalide.
// Les bits partiels ne sortent jamais du relevé privé.
static unsigned nova_relever_etendu(EFI_PCI_IO_PROTOCOL *io, struct nova_obs_pcie *o) {
    unsigned pos = 0x100;
    uint64_t occupes[16] = {0}; // Un bit par DWORD de l'espace de configuration PCIe.
    while (pos) {
        UINT32 tete, v;
        if (pos < 0x100 || pos > 4092 || (pos & 3)) return 4;
        unsigned mot = pos / 4;
        if (occupes[mot / 64] & (1ull << (mot % 64))) return 4;
        if (!nova_cfg32(io, pos, &tete)) return 3;
        if (!tete) return pos == 0x100 ? 2 : 4;
        unsigned id = tete & 65535, version = (tete >> 16) & 15;
        if (!id || id == 65535 || !version) return 4;
        unsigned mots = 1;
        if (id == 0x0d || id == 0x0f || id == 0x13 || id == 0x1b) {
            mots = id == 0x13 ? 4 : 2;
            if (version != 1 || mots > 1024 - mot) return 4;
            if (!nova_cfg32(io, pos + 4, &v)) return 3;
            if (id == 0x0d) {
                if (o->acs) return 4;
                o->acs = 1;
                o->acs_cap = (uint16_t)v;
                o->acs_ctl = (uint16_t)(v >> 16);
                if (v & (1u << 5)) {
                    unsigned bits = (v >> 8) & 255;
                    mots += ((bits ? bits : 256) + 31) / 32;
                }
            } else {
                unsigned bit = id == 0x0f ? 1 : id == 0x13 ? 2 : 4;
                if (o->disponibles & bit) return 4;
                o->disponibles |= bit;
                if (v & (id == 0x0f ? 1u << 31 : id == 0x13 ? 1u : 1u << 16))
                    o->actifs |= bit;
            }
        }
        if (mots > 1024 - mot) return 4;
        for (unsigned i = mot; i < mot + mots; ++i) {
            uint64_t masque = 1ull << (i % 64);
            if (occupes[i / 64] & masque) return 4;
            occupes[i / 64] |= masque;
        }
        pos = tete >> 20;
    }
    return 2;
}

static void nova_notation_pcie(EFI_PCI_IO_PROTOCOL *io, const struct nova_a8_pci *f,
                               unsigned index, void *destination) {
    struct nova_obs_pcie a = {0}, b = {0};
    bool ok = nova_relever_pcie(io, &a);
    struct nova_obs_pcie ext_a = a;
    unsigned ea = ok && a.etat == 2 ? nova_relever_etendu(io, &ext_a) : 0;
    if (!ok || !nova_relever_pcie(io, &b) || memcmp(&a, &b, sizeof(a))) {
        memset(&a, 0, sizeof(a));
    } else if (a.etat == 2) {
        unsigned eb = nova_relever_etendu(io, &b);
        if (ea == 2 && eb == 2 && !memcmp(&ext_a, &b, sizeof(b))) a = b;
        else a.etat = (ea == eb && ea != 2) ? ea : 5;
    }
    a.index = index;
    a.segment = f->segment;
    a.bus = f->bus;
    a.devfn = f->devfn;
    memcpy(destination, &a, sizeof(a));
}
