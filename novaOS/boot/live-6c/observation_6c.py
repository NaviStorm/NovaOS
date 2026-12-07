"""Observation CPU du banc arrêté. Les IOVA sont traduites dans les seuls prêts 5Q vérifiés."""
import struct


def traduire(prets, iova, longueur, alignement, role, droits):
    if iova <= 0 or iova % alignement or not 0 < longueur <= 65536:
        raise ValueError("Étendue DMA non attribuable")
    candidats = [p for p in prets if p["role"] == role and p["droits"] == droits
                 and 0 <= iova - p["iova"] <= p["octets"] - longueur]
    if len(candidats) != 1:
        raise ValueError("Adresse hors du prêt de rôle et de direction attendus")
    p = candidats[0]
    return p["gpa"] + iova - p["iova"]


def observer(q, hw, prets, pci_usb, etat, registre):
    """N'accède au BAR que si le décodage mémoire est effectivement ouvert."""
    b, d, f = (pci_usb[k] for k in ("bus", "slot", "function"))
    pci = etat["pci"][f"0000:{b:02x}:{d:02x}.{f}"]
    bar, = [r for r in pci_usb["regions"] if r["bar"] == 0 and r["type"] == "memory"]
    sortie = dict(bme=bool(pci["cmd"] & 4), decode=bool(pci["cmd"] & 2), slots=[])
    if not sortie["decode"] or bar["address"] <= 0:
        return sortie
    fenetre = (bar["address"], bar["address"] + bar["size"] - 1)

    def mot(off):
        return registre(q, fenetre, off, 4)

    def paire(off):
        return mot(off) | (mot(off + 4) << 32)

    def lire(iova, n, align, role, droits):
        return hw.octets(traduire(prets, iova, n, align, role, droits), n)

    op = mot(0) & 255
    if not 32 <= op <= 256:
        raise ValueError("CAPLENGTH xHCI")
    hcs = mot(4)
    slots = mot(op + 0x38) & 255
    ports = hcs >> 24
    if slots > hcs & 255 or not ports:
        raise ValueError("Capacités slots/ports incohérentes")
    largeur = 64 if mot(0x10) & 4 else 32
    runtime = mot(0x18) & ~31
    dcbaa = paire(op + 0x30) & ~63
    sortie.update(actif=bool(mot(op) & 1), arrete=bool(mot(op + 4) & 1), nb_slots=slots,
                  interruptions_controleur=bool(mot(op) & 4), interrupteur=mot(runtime+0x20),
                  ports=[i+1 for i in range(ports) if mot(op+0x400+16*i) & 1])
    if slots == 0:
        return sortie
    entrees = lire(dcbaa, (slots+1)*8, 64, 1, 1)
    nombre = mot(runtime + 0x28) & 65535
    if not 0 < nombre <= 16:
        raise ValueError("Nombre de segments d'événements hors preuve")
    segments = lire(paire(runtime + 0x30) & ~63, 16*nombre, 64, 3, 1)
    erdp=paire(runtime+0x38) & ~15
    sortie["evenements"]=[]
    sortie.update(bar=bar["address"],bar_octets=bar["size"],op=op,doorbell=mot(0x14) & ~3,runtime=runtime)
    for p, taille, _ in struct.iter_unpack("<QII", segments):
        traduire(prets, p, 16*taille, 64, 2, 2)
        if p <= erdp < p+16*taille:
            evt,=struct.unpack_from("<I",lire(erdp,16,16,2,2),12)
            sortie["evenements"].append(dict(index=(erdp-p)//16,places=taille,base=p,erdp=erdp,
                                                 type=(evt>>10)&63,cycle=evt&1))
    if len(sortie["evenements"])!=1:
        raise ValueError("Position ERDP hors de son segment")
    crcr=paire(op+0x18)
    sortie["crcr"] = crcr
    # CRCR est le pointeur programmé. Le curseur vivant des commandes est privé au xHC.
    sortie["etat_commande_visible"] = bool(crcr & 8)
    for i in range(1, slots+1):
        pointeur, = struct.unpack_from("<Q", entrees, 8*i)
        if not pointeur:
            continue
        ctx = lire(pointeur, largeur*32, 64, 6, 3)
        a, b, _, c = struct.unpack_from("<IIII", ctx)
        if not c >> 27:
            continue
        eps = []
        for ep in range(1, 1+(a >> 27)):
            w0, w1, ptr = struct.unpack_from("<IIQ", ctx, ep*largeur)
            if not w0 & 7:
                continue
            if (w0 >> 10) & 31:
                raise ValueError("Streams non attribués")
            trb,=struct.unpack_from("<I",lire(ptr & ~15, 16, 16, 4, 1),12)
            eps.append(dict(dci=ep, type=w1 >> 3 & 7, etat=w0 & 7,
                            dcs=ptr & 1, prochain_cycle=trb & 1, prochain_type=trb >> 10 & 63,
                            dequeue=ptr & ~15))
        sortie["slots"].append(dict(slot=i, port=b >> 16 & 255, route=a & 0xfffff,
                                    adresse=c & 255, etat=c >> 27, endpoints=eps))
    return sortie
