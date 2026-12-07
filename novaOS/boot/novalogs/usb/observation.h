// SPDX-License-Identifier: MIT
// Lecture par EFI_PCI_IO_PROTOCOL avant EBS, uniquement sur le BAR0 normalisé
// du contrôleur correspondant au chemin USB. Aucun registre W1C n'est acquitté.
static EFI_PCI_IO_PROTOCOL *nova_usb_io;
static void *nova_usb_controleur;
static uint64_t nova_usb_taille_bar;
static struct nova_origine_usb *nova_usb_obs;

void nova_usb_bar_validee(EFI_PCI_IO_PROTOCOL *io, uint64_t pci, uint64_t cpu, uint64_t octets, void *parent);
void nova_usb_bar_validee(EFI_PCI_IO_PROTOCOL *io, uint64_t pci, uint64_t cpu, uint64_t octets, void *parent) {
    if (io == nova_usb_io && nova_usb_obs) {
        nova_usb_pont = parent;
        nova_usb_taille_bar = octets;
        nova_usb_obs->pci_bar = pci;
        nova_usb_obs->cpu_bar = cpu;
        nova_usb_obs->taille_bar = octets;
    }
}

// Empreinte de nature/propriétaire, sans exporter de handle ou de pointeur.
void nova_usb_gcd(uint64_t, uint64_t, uint64_t, uint64_t, uint32_t, void *, void *);
void nova_usb_gcd(uint64_t base, uint64_t n, uint64_t caps, uint64_t attr,
                  uint32_t type, void *image, void *appareil) {
    if (!nova_usb_obs || !nova_usb_taille_bar || !n || base > UINT64_MAX-n) return;
    uint64_t bar = nova_usb_obs->cpu_bar;
    if (bar > UINT64_MAX-nova_usb_taille_bar || base >= bar+nova_usb_taille_bar || bar >= base+n) return;
    if (nova_usb_obs->gcd) { nova_usb_obs->gcd |= 128; return; }
    nova_usb_obs->gcd = 1u | ((base == bar && n == nova_usb_taille_bar) ? 2u : 0u) |
        (type == 3 ? 4u : 0u) | ((caps & 1) && !(attr & 0x800000000000201eull) ? 8u : 0u) |
        (image ? 16u : 0u) | (appareil ? 32u : 0u) |
        (appareil && appareil == nova_usb_controleur ? 64u : 0u);
}

static bool nova_usb_reg(uint64_t offset, uint32_t *val) {
    return !(offset & 3) && offset <= nova_usb_taille_bar && nova_usb_taille_bar-offset >= 4 &&
           !nova_usb_io->Mem.Read(nova_usb_io, EfiPciIoWidthUint32, 0, offset, 1, val) &&
           *val != UINT32_MAX;
}

void nova_usb_etat(bool ressources_attribuees);
void nova_usb_etat(bool ressources_attribuees) {
    if (!nova_usb_obs || !ressources_attribuees || !nova_usb_taille_bar || !nova_usb_io->Mem.Read) return;
    uint32_t controle, version, capacites, hcc, cmd, sts, legacy = 0, smi = 0;
    if (nova_usb_io->Pci.Read(nova_usb_io,EfiPciIoWidthUint32,4,1,&controle) || !(controle & 2) ||
        !nova_usb_reg(0,&version) || version >> 24 != 1 || (version & 255) < 0x20 || (version & 3) ||
        !nova_usb_reg(4,&capacites) || !(capacites >> 24) || !nova_usb_reg(16,&hcc)) return;
    uint64_t op = version & 255;
    if (!nova_usb_reg(op,&cmd) || !nova_usb_reg(op+4,&sts)) return;
    uint64_t ex = (hcc >> 16) * 4u;
    unsigned visitees = 0;
    // Le champ xECP est en DWORD. Chaque pointeur suivant est relatif et strictement croissant.
    while (ex) {
        uint32_t entete;
        if (++visitees > 1024 || ex < 0x20 || !nova_usb_reg(ex,&entete) || !(entete & 255)) return;
        uint32_t pas = ((entete >> 8) & 255) * 4;
        if ((entete & 255) == 1) {
            if (legacy || (pas && pas < 8) || !nova_usb_reg(ex+4,&smi)) return;
            legacy = entete;
        }
        if (!pas) break;
        ex += pas;
    }
    uint32_t controle2, version2;
    if (!nova_usb_reg(0,&version2) || version != version2 ||
        nova_usb_io->Pci.Read(nova_usb_io,EfiPciIoWidthUint32,4,1,&controle2) ||
        ((controle ^ controle2) & 7)) return;
    uint32_t valeurs[] = {1, version, capacites, cmd, sts, legacy, smi, visitees};
    memcpy(nova_usb_obs->etat,valeurs,sizeof(valeurs));
}
