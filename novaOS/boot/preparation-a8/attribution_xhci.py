"""Attribue les écritures xHCI du candidat exact sous OVMF avec une seule banque."""
import argparse
import gzip
import re
from contextlib import contextmanager
from hashlib import sha256
import json
import mmap
from pathlib import Path
import struct
import uuid

from banc_a8 import NOVA, journal, live, verifier
from support_a8 import fat_files, geometry
from politique_ovmf import verifier_accord

CAPACITE = 4005560320
IMAGE = "134bcb6504d9fdb4bf31c9aead3d47928b5583258017d4e30d61fb6fa215c0e2"
PE = "61856c13511ddbe3e2d687274714daa44ccaa887436f962cc3855da0ed560f90"
MAGASIN = "ecb887da56099205b7b8d3a253f43cd7f605b25517976c378f31a608dc53cb72"
FW = Path("/opt/homebrew/share/qemu/edk2-x86_64-secure-code.fd")
FIRMWARE = "32807682a9e5c0e2d192ecb6077941d4be8bcfa6b9cd6e60830c3a9f48c0555a"
DEBUG_GUID = uuid.UUID("49152e77-1ada-4764-b7a2-7afefed95e8b").bytes_le


def extraire(image):
    if not image.is_file() or image.stat().st_size != CAPACITE:
        raise ValueError("Géométrie du candidat")
    with image.open("rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as data:
        verifier(sha256(data).hexdigest() == IMAGE, "Image exacte")
        partitions = geometry(data)
        esp = fat_files(data, partitions["NOVAOS"], "NOVAOS")
        logs = fat_files(data, partitions["NOVALOGS"], "NOVALOGS")
        pe = esp["EFI/BOOT/BOOTX64.EFI"]
        verifier(sha256(pe).hexdigest() == PE and len(logs) == 24
                 and not any(any(v) for v in logs.values()), "Contenu FAT32")
        return pe


def registres(d):
    return struct.unpack("<17Q", bytes.fromhex(d.command("g"))[:136])


def modules(d, st):
    """Table de débogage EFI et chemins FV. Toutes les adresses sont lues hors invité."""
    def entier(adresse, taille=8):
        return int.from_bytes(live.gmem(d, adresse, taille), "little")

    nombre, table = struct.unpack("<QQ", live.gmem(d, st + 104, 16))
    verifier(nombre < 256, "Tables de configuration")
    resultat = []
    for i in range(nombre):
        guid, header = struct.unpack("<16sQ", live.gmem(d, table + i*24, 24))
        if guid != DEBUG_GUID:
            continue
        maj, n, entries = struct.unpack("<IIQ", live.gmem(d, header, 16))
        verifier(not maj & 1 and n <= 2048, "Table de débogage indisponible")
        for j in range(n):
            info = entier(entries + j*8)
            if not info or entier(info, 4) != 1:
                continue
            loaded = entier(info+8)
            base, taille = struct.unpack("<QQ", live.gmem(d, loaded+64, 16))
            dp = entier(loaded+32)
            nom = None
            for _ in range(32):
                if not dp:
                    break
                typ, sous, lg = struct.unpack("<BBH", live.gmem(d, dp, 4))
                if typ == 127 or lg < 4:
                    break
                if (typ, sous, lg) == (4, 6, 20):
                    nom = str(uuid.UUID(bytes_le=live.gmem(d, dp+4, 16)))
                    break
                dp += lg
            resultat.append((base, taille, nom))
    return resultat


def bases_dxe(q, d, carte, dossier_modules):
    """Résoudre par GUID FV ou chercher une signature de code dans la RAM ordinaire."""
    from sonde import cpu_flatview
    attendus = {
        "XhciDxe": ("b7f50e91-a759-412c-ade4-dcd03e7f7c28", 0x2e30,
                    "0684878d0492687add995740a4f477b966f6a476374df85da3e2da9d4beaa777"),
        "PciBusDxe": ("93b80004-9fb3-11d4-9a3a-0090273fc14d", 0x7301,
                      "956559cfaf165e3be066e5f9545b5a5b3233ddd4054a0eff1130f04925a171c1"),
    }
    modules_pe = {n:(dossier_modules/(n+".efi")).read_bytes() for n in attendus}
    bases = {}
    for nom, (guid, rva, digest) in attendus.items():
        verifier(sha256(modules_pe[nom]).hexdigest() == digest, "Module DXE différent")
        trouve = [b for b, _, ident in carte if ident == guid]
        if len(trouve) == 1:
            bases[nom] = trouve[0]
    manque = set(attendus) - bases.keys()
    if manque:
        # Ces deux modules PE du firmware figé ont un offset fichier égal au RVA du code.
        ranges = re.findall(r"(?m)^\s*([0-9a-f]+)-([0-9a-f]+) \(prio -?\d+, ram\): pc\.ram(?: @[^\n]*)?$",
                            cpu_flatview(live.hmp(q,"info mtree -f")))
        trouves = {n:set() for n in manque}
        for debut, fin in ranges:
            bas, haut = max(1<<20,int(debut,16)), min(384<<20,int(fin,16)+1)
            if haut <= bas:
                continue
            fragment = Path("ram-dxe.bin")
            try:
                q.call("pmemsave",val=bas,size=haut-bas,filename=str(fragment))
                with fragment.open("rb") as f, mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as data:
                    for n in manque:
                        rva = attendus[n][1]
                        signature = modules_pe[n][rva:rva+48]
                        pos = data.find(signature)
                        while pos >= 0:
                            base = bas+pos-rva
                            if base % 4096 == 0:
                                trouves[n].add(base)
                            pos = data.find(signature,pos+1)
            finally:
                fragment.unlink(missing_ok=True)
        for n in manque:
            (bases[n],) = trouves[n]
    for nom, (_, rva, _) in attendus.items():
        verifier(live.gmem(d,bases[nom]+rva,48) == modules_pe[nom][rva:rva+48],
                 "Identification du code DXE en exécution")
    return bases, modules_pe


def observer(q, entree, dossier_modules, controle):
    from sonde import _register

    with sonde_debug() as d:
        live.atteindre(d, entree)
        st = registres(d)[3]
        verifier(live.gmem(d,st,8) == b"IBI SYST", "Table système")
        sata_efi = q.stats()
        etat = live.state(q)
        [(bdf, fonction)] = [(k,v) for k,v in etat["pci"].items() if v["classe_revision"] >> 8 == 0x0c0330]
        bus, sf = bdf.split(":")[1:]
        slot, fonction_id = sf.split(".")
        reg = (int(bus,16)<<20) + (int(slot,16)<<15) + (int(fonction_id,16)<<12) + 4
        fenetre, = etat["ecam"]
        addr = fenetre[0]+reg
        def u64(a):
            return int.from_bytes(live.gmem(d,a,8), "little")
        ebs = u64(u64(st+96)+24+26*8)
        live.atteindre(d, ebs)
        retour = u64(registres(d)[7])
        carte = modules(d, st)
        bases, images = bases_dxe(q, d, carte, dossier_modules)
        controle()
        lignes = []
        avant = _register(q, fenetre, reg, 2)
        for ev in live.TRACE:
            q.call("trace-event-set-state", name=ev, enable=True)
        def site(nom, rva):
            adresse = bases[nom]+rva
            verifier(live.gmem(d,adresse,12) == images[nom][rva:rva+12], "Code du site DXE")
            live.atteindre(d,adresse)
            return registres(d)

        site("XhciDxe", 0x2e30)
        appel = site("XhciDxe", 0x2eac)
        verifier(appel[3] == 1, "Restauration EFI PCI I/O par le callback xHCI")
        for rva, operation in ((0x7313,2),(0x733a,3)):
            params = site("PciBusDxe",rva)
            verifier(params[3] == operation and params[2] == appel[2], "Périphérique ou opération PCI")
            regs = site("PciBusDxe",0x3f1)
            valeur = int.from_bytes(live.gmem(d,u64(regs[7]+32),2),"little")
            verifier(regs[2] == appel[2] and regs[3] == 1 and regs[8:10] == (4,1),
                     "Pci.Write exige ici un seul UINT16 à l’offset 4")
            avant_cmd = _register(q,fenetre,reg,2)
            trace_avant = Path("transactions.log").read_text().splitlines()
            site("PciBusDxe",0x3f6)
            trace_apres = Path("transactions.log").read_text().splitlines()
            difference = trace_apres[len(trace_avant):]
            verifier(trace_apres[:len(trace_avant)] == trace_avant and
                     difference == [f"pci_cfg_write qemu-xhci {bdf[5:]} @0x4 <- {valeur:#x}"],
                     "Attribution indépendante du cycle matériel")
            lignes.append(dict(operation=operation, branche_rva=hex(rva), ecriture_rva="0x3f1",
                               masque=hex(params[8]), commande_avant=avant_cmd, valeur=valeur,
                               commande_apres=_register(q,fenetre,reg,2), trace=difference))
        live.atteindre(d,retour)
        verifier(registres(d)[0] == 0, "Retour réussi d’ExitBootServices")
        controle()
        apres = _register(q,fenetre,reg,2)
        trace = Path("transactions.log").read_text().splitlines()
        q.call("cont")
        log = journal(q)
        sata_fin = q.stats()
        final = live.state(q)
        total = Path("transactions.log").read_text().splitlines()
        pcaps = [Path(p).stat().st_size for p in ("intel.pcap","inconnu.pcap")]
        verifier(b"A8 VERDICT PASSIF OK" in log and b"A8 Secure Boot actif" in log
                 and "HLT=1" in live.hmp(q,"info registers"), "Admission et arrêt")
        verifier(etat == final and sata_efi == sata_fin and pcaps == [24,24], "Confinement")
        return dict(bdf=bdf, registre=hex(addr), commande_efi=fonction["cmd"],
                    commande_ebs=avant, commande_retour=apres, ecriture_observee=lignes,
                    modules_efi=len(carte), bases_dxe=bases, attributs_origine=hex(appel[8]), trace_ebs=trace, trace_arret=total,
                    sata_efi=sata_efi, sata_arret=sata_fin, pcap_octets=pcaps,
                    efi=hex(entree), ebs=hex(ebs), retour=hex(retour), halt=True,
                    verdict=[x for x in log.decode("ascii","replace").splitlines() if x.startswith("A8 ")])


@contextmanager
def sonde_debug():
    d = live.Debug()
    try:
        yield d
    finally:
        d.sock.close()


def refus(q):
    sata = live.digest(Path("interne.raw"))
    q.call("cont")
    log = journal(q)
    verifier(re.search(rb"USB[^\r\n]*(?:Access Denied|Security Violation)",log,re.I)
             and b"No bootable option" in log and b"NOVA8 EFI entree=" not in log,
             "Refus firmware du premier PE")
    stats = q.stats()
    verifier(stats["wr_operations"] == 0 and live.digest(Path("interne.raw")) == sata,
             "Écriture SATA lors du refus")
    return dict(refus="avant_entree_efi", sata=stats, sha256_sata=sata,
                journal=[x for x in log.decode("ascii","replace").splitlines()
                         if "USB" in x or "No bootable option" in x])


def alterer(pe, sortie):
    from pefile import PE as Executable
    from virt.peutils.pesign import pe_authenticode_hash
    compact = gzip.decompress((NOVA/"docs/validation/preparation-a8/novaos-a8-labo-68mio.img.gz").read_bytes())
    verifier(sha256(compact).hexdigest() == "e42c560e8a8ed844f6b1d842a8e485ff8687f79d5ee48cc68cccfc77f41c146e"
             and compact.count(pe) == 1 and pe.count(b"NOVA8 EFI entree=") == 1, "Témoin de substitution")
    off = pe.index(b"NOVA8 EFI entree=")
    mauvais = pe[:off]+bytes([pe[off]^1])+pe[off+1:]
    with Executable(data=mauvais) as e:
        auth = pe_authenticode_hash(e).hex()
    verifier(auth != "5205b7ad84ca2abee2ffe007fc68c80e8fc95fa588530a3b03ba2069e1d2380c",
             "Altération hors Authenticode")
    f = sortie.open("xb")
    try:
        with f:
            f.write(compact.replace(pe, mauvais))
        return dict(authenticode=auth, pe=sha256(mauvais).hexdigest(), image=live.digest(sortie))
    except BaseException:
        sortie.unlink()
        raise


def campagne(image, magasin, dossier, ordinaires, negatif=False):
    verifier(live.digest(FW) == FIRMWARE, "Firmware OVMF")
    pe = extraire(image)
    reference = json.loads((NOVA/"docs/validation/preparation-a8/capacite.json").read_text())
    verrou, suivi = {}, {}
    support = dossier.with_suffix(".img") if negatif else image
    from banque import controler, utilisation
    attendu = live.digest(magasin) if ordinaires else MAGASIN
    if ordinaires:
        verifier_accord("variables-ordinaires-a8", magasin, fichier=attendu,
                        firmware=FIRMWARE, image=IMAGE, essai=str(dossier))
    banque = utilisation(magasin, suivi, attendu=attendu, inscriptible=ordinaires)
    with live.qualification(NOVA.parent.parent/"OS-worktrees", verrou, action="Attribution xHCI OVMF"):
        variation = None
        try:
            variation = alterer(pe, support) if negatif else None
            with banque as fd, live.machine(dossier, support, FW, magasin, 384, 1, iommu=True,
                      profil_a8=True, tcg_threads="single", magasin_lecture_seule=not ordinaires,
                      banque_a8=fd) as q:
                avant = live.digest(Path("interne.raw"))
                if negatif:
                    mesures = refus(q)
                    mesures["substitution"] = variation
                else:
                    mesures = observer(q, reference["entree"], dossier.parent/"dxe",
                                       lambda: controler(magasin))
                verifier(live.digest(Path("interne.raw")) == avant, "Intégrité SATA")
        finally:
            if negatif and variation is not None:
                support.unlink()
            if suivi:
                with dossier.with_suffix(".politique.json").open("x") as f:
                    json.dump(suivi, f, indent=2)
    verifier(not (dossier/"variables.fd").exists(), "Magasin unique")
    mesures.update(img=IMAGE, firmware=FIRMWARE, magasin_avant_apres=suivi, sha256_sata=avant,
                   verrou_libere="liberation" in verrou)
    return mesures


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for nom in ("image", "magasin", "dossier"):
        p.add_argument(nom, type=Path)
    p.add_argument("--variables-ordinaires", action="store_true")
    p.add_argument("--refus-pe", action="store_true")
    a = p.parse_args()
    print(json.dumps(campagne(a.image.resolve(), a.magasin.resolve(), a.dossier.resolve(), a.variables_ordinaires, a.refus_pe), indent=2))
