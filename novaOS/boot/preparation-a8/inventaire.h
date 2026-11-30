// SPDX-License-Identifier: MIT
// Extension privée du chargeur USB Limine. Aucune adresse de périphérique transmise.
// Le consommateur n'obtient qu'une copie de champs descriptifs.
#include <efi.h>

struct nova_a8_pci {
    uint16_t segment;
    uint8_t bus, devfn;
    uint32_t ident, classe;
    uint8_t header, primaire, secondaire, dernier;
};
struct nova_a8_rapport {
    uint8_t magic[8], confiance, complet;
    uint16_t nombre;
    char modele[64];
    uint32_t reserve;
    struct nova_a8_pci pci[251];
};
_Static_assert(sizeof(struct nova_a8_rapport) == 4096, "page de transfert");

static bool nova_flag(CHAR16 *nom, uint8_t attendu, bool optionnel) {
    EFI_GUID global = EFI_GLOBAL_VARIABLE;
    uint8_t valeur = 0xff;
    UINTN n = sizeof(valeur);
    EFI_STATUS s = gRT->GetVariable(nom, &global, NULL, &n, &valeur);
    return (s == EFI_NOT_FOUND && optionnel) || (!s && n == 1 && valeur == attendu);
}

// Le protocole PI SMBIOS fournit un enregistrement de type 1, nom de produit à l'index 5.
// Vérifier aussi la borne du descripteur RAM UEFI avant de parcourir les chaînes.
typedef struct nova_smbios nova_smbios;
typedef EFI_STATUS (EFIAPI *nova_next)(nova_smbios *, UINT16 *, UINT8 *, void **, EFI_HANDLE *);
struct nova_smbios { void *add, *update, *remove; nova_next next; };

static void nova_modele(char sortie[64]) {
    EFI_GUID guid = {0x03583ff6,0xcb36,0x4940,{0x94,0x7e,0xb9,0xb3,0x9f,0x4a,0xfa,0xf7}};
    nova_smbios *s = NULL;
    uint16_t handle = 0xfffe;
    uint8_t type = 1, *p = NULL;
    if (gBS->LocateProtocol(&guid, NULL, (void **)&s) || !s || !s->next ||
        s->next(s, &handle, &type, (void **)&p, NULL) || !p) return;
    UINTN n = 0, stride = 0, cle = 0;
    UINT32 version = 0;
    if (gBS->GetMemoryMap(&n, NULL, &cle, &stride, &version) != EFI_BUFFER_TOO_SMALL ||
        stride < sizeof(EFI_MEMORY_DESCRIPTOR) || stride > 1024 || n > 1024*1024) return;
    UINTN taille = n + 4*stride;
    void *carte = NULL;
    if (gBS->AllocatePool(EfiLoaderData, taille, &carte)) return;
    n = taille;
    if (!gBS->GetMemoryMap(&n, carte, &cle, &stride, &version) && n <= taille &&
        stride >= sizeof(EFI_MEMORY_DESCRIPTOR) && n % stride == 0) {
        for (UINTN i = 0; i < n; i += stride) {
            EFI_MEMORY_DESCRIPTOR *d = (void *)((uint8_t *)carte+i);
            if ((d->Type != EfiBootServicesData && d->Type != EfiRuntimeServicesData &&
                 d->Type != EfiACPIReclaimMemory && d->Type != EfiACPIMemoryNVS) ||
                (d->Attribute & EFI_MEMORY_RP) || (uintptr_t)p < d->PhysicalStart ||
                d->NumberOfPages > (UINT64_MAX-d->PhysicalStart)/4096) continue;
            uint64_t end = d->PhysicalStart + d->NumberOfPages*4096;
            if ((uintptr_t)p >= end) continue;
            size_t lim = end-(uintptr_t)p;
            if (lim > 65535) lim = 65535;
            if (lim < 6 || p[0] != 1 || p[1] < 6 || p[1] >= lim || !p[5]) break;
            size_t off = p[1];
            for (unsigned index = 1; off < lim && p[off]; index++) {
                size_t start = off;
                while (off < lim && p[off]) off++;
                if (off == lim) break;
                if (index == p[5]) {
                    size_t l = off-start;
                    if (l > 0 && l < 64) {
                        bool ok = true;
                        for (size_t j=start; j<off; j++) if (p[j]<32 || p[j]>126) ok=false;
                        if (ok) memcpy(sortie, p+start, l);
                    }
                    break;
                }
                off++;
            }
            break;
        }
    }
    gBS->FreePool(carte);
}

static void nova_inventaire(struct nova_a8_rapport *r) {
    memset(r, 0, sizeof(*r));
    memcpy(r->magic, "NOVA8PCI", 8);
    if (nova_flag(L"SecureBoot",1,false) && nova_flag(L"SetupMode",0,false) &&
        nova_flag(L"AuditMode",0,true)) r->confiance = 1;
    else if (nova_flag(L"SecureBoot",0,false) &&
             (nova_flag(L"SetupMode",0,false) || nova_flag(L"SetupMode",1,false))) r->confiance = 2;
    else return;
    nova_modele(r->modele);
    EFI_GUID pci = EFI_PCI_IO_PROTOCOL_GUID;
    EFI_HANDLE *handles = NULL;
    UINTN count = 0;
    if (gBS->LocateHandleBuffer(ByProtocol, &pci, NULL, &count, &handles)) return;
    if (handles && count && count <= sizeof(r->pci)/sizeof(r->pci[0])) {
        for (UINTN i=0; i<count; i++) {
            EFI_PCI_IO_PROTOCOL *io = NULL;
            UINTN seg, bus, dev, fn;
            UINT32 id, classe, hdr, pont = 0;
            if (gBS->HandleProtocol(handles[i], &pci, (void **)&io) || !io ||
                io->GetLocation(io,&seg,&bus,&dev,&fn) || seg>65535 || bus>255 || dev>31 || fn>7 ||
                io->Pci.Read(io,EfiPciIoWidthUint32,0,1,&id) || (id&65535)==65535 ||
                io->Pci.Read(io,EfiPciIoWidthUint32,8,1,&classe) ||
                io->Pci.Read(io,EfiPciIoWidthUint32,12,1,&hdr)) break;
            uint8_t kind=(hdr>>16)&127;
            if (kind==1 && io->Pci.Read(io,EfiPciIoWidthUint32,24,1,&pont)) break;
            r->pci[i]=(struct nova_a8_pci){seg,bus,dev*8+fn,id,classe,kind,pont,pont>>8,pont>>16};
            r->nombre++;
        }
        r->complet = r->nombre == count;
    }
    if (handles) gBS->FreePool(handles);
}
