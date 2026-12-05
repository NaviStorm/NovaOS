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

// Le chemin du handle enfant sélectionne son pont racine. Vérifier également
// segment, BDF et identité conventionnelle avant de lui adresser un offset étendu.
struct nova_cfg {
    EFI_PCI_IO_PROTOCOL *io;
    EFI_PCI_ROOT_BRIDGE_IO_PROTOCOL *racine;
    uint64_t adresse;
};
static bool nova_cfg_etendue(struct nova_cfg *c, unsigned pos, UINT32 *v) {
    if (pos < 256 || pos > 4092 || (pos & 3)) return false;
    bool ok = nova_cfg32(c->io, pos, v);
    if (!c->racine) return ok;
    UINT32 second;
    if (c->racine->Pci.Read(c->racine, EfiPciIoWidthUint32,
            c->adresse | ((uint64_t)pos << 32), 1, &second) || second == UINT32_MAX)
        return ok;
    if (ok && *v != second) return false;
    *v = second;
    return true;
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
// Veto seuls, identiques aux intervalles négatifs du lecteur natif.
// Un lien antérieur mensonger ne doit pas atteindre le journal ou le
// corps propriétaire avant même la découverte de la capacité.
static bool nova_opaque(UINT32 ident, unsigned pos) {
    // Garde avant tout suivi de lien, y compris une révision non qualifiée.
    // Même ensemble que PORTS_DPC_INTEL. Cette liste ne donne aucun droit.
    static const uint16_t ports_dpc_intel[] = {
        0x461f, 0x462f, 0x463f, 0x466e, 0x8a1d, 0x8a1f, 0x8a21, 0x8a23,
        0x9a23, 0x9a25, 0x9a27, 0x9a29, 0x9a2b, 0x9a2d, 0x9a2f, 0x9a31,
        0xa72f, 0xa73f, 0xa76e,
    };
    if ((uint16_t)ident == 0x8086 && pos >= 0xa08)
        for (unsigned i=0; i<sizeof ports_dpc_intel / sizeof ports_dpc_intel[0]; ++i)
            if ((ident >> 16) == ports_dpc_intel[i]) return true;
    return ident==0x139b10de && pos>=0x608 && pos<0x624;
}

// Le contrôle ACS de ces ports Intel est un DWORD distinct.
// Attendre le parcours ECAM borné, sans avancer la lecture EFI à +8.
static bool nova_acs_separe(UINT32 id) {
    unsigned d=id>>16;
    return (uint16_t)id==0x8086 &&
        ((d>=0xa110 && d<=0xa11f) || (d>=0xa167 && d<=0xa16a) ||
         (d>=0xa290 && d<=0xa29f) || (d>=0xa2e7 && d<=0xa2ee) ||
         (d>=0x9d10 && d<=0x9d1b));
}

static unsigned nova_relever_etendu(struct nova_cfg *cfg, struct nova_obs_pcie *o, UINT32 ident) {
    unsigned pos = 0x100;
    uint64_t occupes[16] = {0}; // Un bit par DWORD de l'espace de configuration PCIe.
    while (pos) {
        UINT32 tete, v;
        if (pos < 0x100 || pos > 4092 || (pos & 3)) return 4;
        unsigned mot = pos / 4;
        if (occupes[mot / 64] & (1ull << (mot % 64))) return 4;
        if (nova_opaque(ident,pos)) return 6;
        if (!nova_cfg_etendue(cfg, pos, &tete)) return 3;
        // PCI-SIG ID 0000h : en-tête seul, toute version est licite, y compris zéro.
        unsigned id = tete & 65535, version = (tete >> 16) & 15;
        if (id == 65535 || (id && !version)) return 4;
        // Cette annexe facultative ne sait pas borner ces corps.
        // Ne jamais suivre leur lien en EFI. Le noyau refait sa preuve.
        if ((id==0x1d || id==0x0b || id==0x23) && (tete>>20)) return 6;
        // Le numéro de série (DSN) occupe trois mots. Sa valeur reste privée.
        unsigned mots = id==3 && version==1 ? 3 : 1;
        if (id == 0x0d || id == 0x0f || id == 0x13 || id == 0x1b) {
            if (id == 0x0d && nova_acs_separe(ident)) return 6;
            mots = id == 0x13 ? 4 : 2;
            if (version != 1) return 6; // Format connu dans une révision non prise en charge.
            if (mots > 1024 - mot) return 4;
            if (nova_opaque(ident,pos+4)) return 6;
            if (!nova_cfg_etendue(cfg, pos + 4, &v)) return 3;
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

static void nova_notation_pcie(struct nova_cfg cfg, const struct nova_a8_pci *f,
                               unsigned index, void *destination) {
    struct nova_obs_pcie a = {0}, b = {0};
    bool ok = nova_relever_pcie(cfg.io, &a);
    struct nova_obs_pcie ext_a = a;
    unsigned ea = ok && a.etat == 2 ? nova_relever_etendu(&cfg, &ext_a, f->ident) : 0;
    if (!ok || !nova_relever_pcie(cfg.io, &b) || memcmp(&a, &b, sizeof(a))) {
        memset(&a, 0, sizeof(a));
    } else if (a.etat == 2) {
        unsigned eb = nova_relever_etendu(&cfg, &b, f->ident);
        if (ea == 2 && eb == 2 && !memcmp(&ext_a, &b, sizeof(b))) a = b;
        else a.etat = (ea == eb && ea != 2) ? ea : 5;
    }
    a.index = index;
    a.segment = f->segment;
    a.bus = f->bus;
    a.devfn = f->devfn;
    memcpy(destination, &a, sizeof(a));
}
