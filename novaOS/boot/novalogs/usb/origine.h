// SPDX-License-Identifier: MIT
// Inclus dans le pilote de disque du chargeur, après resolve_boot_media().
// Ne conserve aucun pointeur firmware, n'ouvre aucun autre volume.
struct nova_origine_usb {
    uint8_t magic[8];
    uint16_t segment;
    uint8_t bus, devfn;
    uint32_t ident, classe, secteur;
    uint64_t dernier, dernier_esp;
    uint32_t media, media_esp;
    uint16_t longueur;
    uint8_t lecture_seule, reserve[5], chemin[96];
    uint32_t etat[8];
    uint64_t pci_bar, cpu_bar, taille_bar, gcd, producteur_base, producteur_taille;
    uint32_t nombre_pairs, etape_racine;
};
_Static_assert(sizeof(struct nova_origine_usb) == 240, "format NVUSB002");
_Static_assert(__builtin_offsetof(struct nova_origine_usb, chemin) == 56, "offset USB");

static EFI_HANDLE nova_usb_pont;
static struct nova_origine_usb nova_usb_initiale;
static uint32_t *nova_usb_pairs;
#include "nova_observation_usb.h"

EFI_HANDLE nova_usb_parent(uint64_t base,uint64_t taille);
EFI_HANDLE nova_usb_parent(uint64_t base,uint64_t taille) {
    if (!nova_usb_obs || !nova_usb_obs->taille_bar || taille>UINT64_MAX-base) return NULL;
    uint64_t bar=nova_usb_obs->cpu_bar, n=nova_usb_obs->taille_bar;
    return base<=bar && n<=UINT64_MAX-bar && bar+n<=base+taille ? nova_usb_pont : NULL;
}
void nova_usb_etape(unsigned etape);
void nova_usb_etape(unsigned etape) { nova_usb_obs->etape_racine=etape; }
void nova_usb_producteur(uint64_t base, uint64_t taille);
void nova_usb_producteur(uint64_t base, uint64_t taille) {
    nova_usb_obs->producteur_base=base; nova_usb_obs->producteur_taille=taille;
}
bool nova_usb_attend_pairs(void);
bool nova_usb_attend_pairs(void) { return nova_usb_obs && nova_usb_obs->taille_bar; }
void nova_usb_garder_pairs(uint32_t *data, size_t n);
void nova_usb_garder_pairs(uint32_t *data, size_t n) {
    nova_usb_pairs=data; nova_usb_obs->nombre_pairs=n;
}
void *nova_usb_final(void);
void *nova_usb_final(void) {
    size_t n=nova_usb_obs->nombre_pairs*14*sizeof(uint32_t);
    uint8_t *p=ext_mem_alloc(sizeof(*nova_usb_obs)+n);
    memcpy(p,nova_usb_obs,sizeof(*nova_usb_obs));
    if (nova_usb_pairs) { memcpy(p+sizeof(*nova_usb_obs),nova_usb_pairs,n); gBS->FreePool(nova_usb_pairs); }
    return p;
}

void *nova_origine_usb(uint64_t revision);
void *nova_origine_usb(uint64_t revision) {
    EFI_GUID pci_guid = EFI_PCI_IO_PROTOCOL_GUID, bloc_guid = BLOCK_IO_PROTOCOL;
    EFI_DEVICE_PATH_PROTOCOL *path = get_device_path(usb_partition), *reste = path;
    EFI_HANDLE controleur = NULL;
    EFI_PCI_IO_PROTOCOL *pci = NULL;
    EFI_BLOCK_IO *parent = NULL, *esp = NULL;
    UINTN seg, bus, dev, fn;
    struct nova_origine_usb o = {0};
    if (!usb_partition || !usb_disk || !path ||
        gBS->LocateDevicePath(&pci_guid, &reste, &controleur) || !controleur ||
        gBS->HandleProtocol(controleur, &pci_guid, (void **)&pci) || !pci ||
        !pci->GetLocation || !pci->Pci.Read ||
        pci->GetLocation(pci,&seg,&bus,&dev,&fn) || seg > 65535 || bus > 255 || dev > 31 || fn > 7 ||
        pci->Pci.Read(pci,EfiPciIoWidthUint32,0,1,&o.ident) ||
        pci->Pci.Read(pci,EfiPciIoWidthUint32,8,1,&o.classe) || o.classe >> 8 != 0x0c0330)
        return NULL;
    // Le curseur doit désigner le premier noeud USB concret après la racine ACPI et les ponts PCI.
    size_t off = 0, nb_pci = 0;
    while (path != reste) {
        size_t n = DevicePathNodeLength(path);
        if (n < 4 || off > 4096 - 4 || n > 4096 - off ||
            !(off == 0 ? path->Type == ACPI_DEVICE_PATH && path->SubType == 1 && n == 12 :
                         path->Type == HARDWARE_DEVICE_PATH && path->SubType == HW_PCI_DP && n == 6))
            return NULL;
        if (off) {
            uint8_t *p = (void *)path;
            if (p[4] > 7 || p[5] > 31 ||
                ((uint8_t *)path+n == (uint8_t *)reste && (p[4] != fn || p[5] != dev))) return NULL;
            nb_pci++;
        }
        off += n;
        path = (void *)((uint8_t *)path + n);
    }
    if (!nb_pci || path->Type != MESSAGING_DEVICE_PATH || path->SubType != MSG_USB_DP ||
        gBS->HandleProtocol(usb_disk, &bloc_guid, (void **)&parent) || !parent || !parent->Media ||
        gBS->HandleProtocol(usb_partition, &bloc_guid, (void **)&esp) || !esp || !esp->Media ||
        !parent->Media->MediaPresent || parent->Media->LogicalPartition ||
        !esp->Media->MediaPresent || !esp->Media->LogicalPartition ||
        parent->Media->BlockSize != esp->Media->BlockSize) return NULL;
    while (1) {
        size_t n = DevicePathNodeLength(path);
        if (n < 4 || n > sizeof(o.chemin) - o.longueur) return NULL;
        // Copier uniquement les types nécessaires (jamais de chaîne ou de numéro de série USB).
        if (!((path->Type == MESSAGING_DEVICE_PATH &&
               ((path->SubType == MSG_USB_DP && n == 6) || (path->SubType == 0x11 && n == 5))) ||
              (path->Type == MEDIA_DEVICE_PATH && path->SubType == MEDIA_HARDDRIVE_DP && n == 42) ||
              (path->Type == END_DEVICE_PATH_TYPE && path->SubType == END_ENTIRE_DEVICE_PATH_SUBTYPE && n == 4)))
            return NULL;
        memcpy(o.chemin + o.longueur,path,n);
        o.longueur += n;
        if (path->Type == END_DEVICE_PATH_TYPE) break;
        path = (void *)((uint8_t *)path + n);
    }
    memcpy(o.magic,revision == 1 ? "NVUSB002" : "NVUSB001",8);
    o.segment = seg; o.bus = bus; o.devfn = (dev << 3) | fn;
    o.secteur = parent->Media->BlockSize;
    o.dernier = parent->Media->LastBlock; o.dernier_esp = esp->Media->LastBlock;
    o.media = parent->Media->MediaId; o.media_esp = esp->Media->MediaId;
    o.lecture_seule = parent->Media->ReadOnly;
    void *resultat = &nova_usb_initiale;
    memcpy(resultat,&o,sizeof(o));
    nova_usb_controleur = controleur;
    nova_usb_io = pci;
    nova_usb_obs = resultat;
    return resultat;
}
