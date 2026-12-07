"""Observations indépendantes de la chaîne firmware, du noyau et de CPL3 sur Q35."""

from collections import Counter
import importlib.util
import struct
from hashlib import sha256
from pathlib import Path
import re
import sys
import time

NOVA = Path(__file__).resolve().parents[2]
base = NOVA / "boot/live-5z"
sys.path.insert(0, str(base))
spec = importlib.util.spec_from_file_location("live5z", base / "banc.py")
live = importlib.util.module_from_spec(spec)
spec.loader.exec_module(live)


def boot(out, image, var):
    fw = Path("/opt/homebrew/share/qemu/edk2-x86_64-secure-code.fd")
    connus = {
        "bf41a49e08223f8e0a0192371d8fb79602faf56e4c0a58a5ad79624a54f2ed8f",
        "ecb887da56099205b7b8d3a253f43cd7f605b25517976c378f31a608dc53cb72",
        "5d2ac383371b408398accee7ec27c8c09ea5b74a0de0ceea6513388b15be5d1e",
    }
    if (not var.is_file() or var.is_symlink() or live.digest(var) not in connus
            or live.digest(fw) != "32807682a9e5c0e2d192ecb6077941d4be8bcfa6b9cd6e60830c3a9f48c0555a"):
        raise ValueError("Politique de confiance ou firmware hors du profil A8")
    # Les anciennes campagnes demandaient une nouvelle banque inscriptible par VM.
    # L’autorisation de fabriquer la banque de référence ne couvre aucune de ces copies.
    from politique_ovmf import verifier_accord
    verifier_accord("copie-execution-a8", out / "variables.fd", magasin=live.digest(var),
                    firmware=live.digest(fw), image=live.digest(image))
    return live.machine(
        out, image, fw, var, 384, 1, iommu=True, profil_a8=True, tcg_threads="single"
    )


def lire_serie():
    return re.sub(rb"\x1b\[[0-?]*[ -/]*[@-~]", b"", Path("serie.log").read_bytes())


def journal(q, secondes=70):
    fin = time.monotonic() + secondes
    while time.monotonic() < fin:
        serie = lire_serie()
        if any(
            s in serie
            for s in (
                b"A8 VERDICT",
                b"A8 REFUS",
                b"System halted.",
                b"Panique du noyau",
                b"No bootable option",
            )
        ):
            time.sleep(0.25)
            q.call("stop")
            q.call("screendump", filename="ecran.ppm")
            return lire_serie()
        time.sleep(0.2)
    raise ValueError("Jalon terminal absent : " + repr(serie[-300:]))


def calibration(out, image, var):
    with boot(out, image, var) as q:
        q.call("cont")
        log = journal(q)
        print(log[-2200:].decode("ascii", "replace"), flush=True)
        return log


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    for nom in ("sortie", "image", "magasin"):
        parser.add_argument(nom, type=Path)
    a = parser.parse_args()
    with live.qualification(
        NOVA.parent.parent / "OS-worktrees", {}, action="Diagnostic A8 Q35"
    ):
        calibration(a.sortie.resolve(), a.image.resolve(), a.magasin.resolve())


def verifier(test, explication):
    if not test:
        raise ValueError(explication)


def programme(elf):
    raw = elf.read_bytes()
    entree = struct.unpack_from("<Q", raw, 24)[0]
    offset = struct.unpack_from("<Q", raw, 32)[0]
    stride, n = struct.unpack_from("<HH", raw, 54)
    for i in range(n):
        typ, flags, off, va, _, taille, _, _ = struct.unpack_from(
            "<II6Q", raw, offset + stride * i
        )
        if typ == 1 and flags == 5 and va <= entree < va + taille:
            return entree, va, raw[off : off + taille]
    raise ValueError("Segment exécutable ELF absent")


def observer_acteur(d, q, elf):
    entree, va, code = programme(elf)
    live.atteindre(d, entree)
    regs = live.hmp(q, "info registers")
    verifier("CPL=3" in regs, "Droits CPU de l'acteur")
    # Vérifier tout le segment exécutable, en fractions compatibles avec GDB.
    charge = b"".join(
        live.gmem(d, va + i, min(1024, len(code) - i))
        for i in range(0, len(code), 1024)
    )
    verifier(charge == code, "Code exécuté différent de l'ELF attendu")
    return dict(
        cpl=3,
        entree=entree,
        code_octets=len(code),
        texte_sha256=sha256(code).hexdigest(),
        elf_sha256=live.digest(elf),
    )


def observer(out, media, image, var, entree, attendu, *, ouvrir=boot, verifier_efi=None):
    pe = (media / "stage/BOOTX64.EFI").read_bytes()
    pe_header = struct.unpack_from("<I", pe, 60)[0]
    opt = pe_header + 24
    rva = struct.unpack_from("<I", pe, opt + 16)[0]
    table = opt + struct.unpack_from("<H", pe, pe_header + 20)[0]
    # Les octets de l'entrée EFI doivent appartenir au fichier qualifié.
    for i in range(struct.unpack_from("<H", pe, pe_header + 6)[0]):
        virt, raw_size, off = struct.unpack_from("<III", pe, table + 40 * i + 12)
        if virt <= rva and rva + 16 <= virt + raw_size:
            octets = pe[off + rva - virt : off + rva - virt + 16]
            break
    else:
        raise ValueError("Point d'entrée PE hors section")
    release = media / "cargo/x86_64-unknown-none/release"
    syms = live.symboles(
        release / "novaos", ("nova_a8_terminal", "nova_a8_identifier_pilote")
    )
    with ouvrir(out, image, var) as q:
        d = live.Debug()
        try:
            stats = {"reset": q.stats()}
            avant = live.digest(Path("interne.raw"))
            if isinstance(entree, tuple):
                for adresse in entree:
                    d.watch(adresse)
                d.resume()
                adresse = d.pc()
                verifier(adresse in entree, "Entrée du PE hors des points observés")
                for point in entree:
                    d.remove(point)
                entree = adresse
            else:
                live.atteindre(d, entree)
            regs = bytes.fromhex(d.command("g"))
            st = struct.unpack_from("<Q", regs, 24)[0]
            verifier(
                live.gmem(d, st, 8) == b"IBI SYST"
                and live.gmem(d, entree, 16) == octets,
                "Entrée réelle du premier EFI",
            )
            stats["efi"] = q.stats()
            etat = live.state(q)
            xhci = [
                bdf
                for bdf, info in etat["pci"].items()
                if info["classe_revision"] >> 8 == 0x0C0330
            ]
            verifier(len(xhci) == 1, "Contrôleur USB du profil Q35")
            bdf = xhci[0]

            def trace():
                return Path("transactions.log").read_text().splitlines()

            jalons = {"efi": trace()}
            u64 = lambda a: struct.unpack("<Q", live.gmem(d, a, 8))[0]
            if verifier_efi:
                verifier_efi()
                rt = u64(st + 88)
                verifier(live.gmem(d, rt, 8) == b"RUNTSERV", "Signature EFI_RUNTIME_SERVICES")
                setter = u64(rt + 24 + 8 * 8)
                verifier(setter != 0, "SetVariable absent")
                d.watch(setter)
            ebs = u64(u64(st + 96) + 24 + 26 * 8)
            for ev in live.TRACE:
                q.call("trace-event-set-state", name=ev, enable=True)
            live.atteindre(d, ebs)
            stats["exit_boot_services"] = q.stats()
            jalons["appel_ebs"] = trace()
            rsp = struct.unpack_from("<Q", bytes.fromhex(d.command("g")), 56)[0]
            live.atteindre(d, u64(rsp))
            verifier(
                bytes.fromhex(d.command("g"))[:8] == bytes(8), "ExitBootServices refusé"
            )
            jalons["retour_ebs"] = trace()
            live.atteindre(d, syms["nova_start"])
            jalons["noyau"] = trace()
            carte = live.relais_memoire(d, syms, media / "stage/NOVAOS.ELF")
            stats["noyau"] = q.stats()
            live.atteindre(d, syms["novaos::main_thread"])
            pages = live.controle_pages(q, syms, 384, carte)
            gestion = observer_acteur(d, q, release / "inventaire")
            live.atteindre(d, syms["nova_a8_identifier_pilote"])
            pilote = observer_acteur(d, q, media / "paquets/e1000e.elf")
            stats["pilote"] = q.stats()
            live.atteindre(d, syms["nova_a8_terminal"])
            q.call("cont")
            log = journal(q)
            regs = live.hmp(q, "info registers")
            verifier(
                "HLT=1" in regs and attendu in log and b"R05" not in log,
                "Verdict ou arrêt local",
            )
            stats["arret"] = q.stats()
            for ev in live.TRACE:
                q.call("trace-event-set-state", name=ev, enable=False)
            jalons["arret"] = trace()
            verifier(etat == live.state(q), "État PCI ou VT-d différent")
            for k, v in stats.items():
                if k != "reset":
                    verifier(v == stats["efi"], "E/S interne pendant " + k)
            verifier(avant == live.digest(Path("interne.raw")), "Témoin SATA modifié")
            for p in ("intel.pcap", "inconnu.pcap"):
                verifier(Path(p).stat().st_size == 24, "Trame Ethernet observée")
            for m in (
                b"Q35 temoin passif",
                b"8086:10d3 e1000e 82574L",
                b"8086:100e aucun",
                b"1 DRHD declares",
                b"Ring 3 : 1 | actifs : 0",
            ):
                verifier(m in log, "Diagnostic incomplet " + repr(m))
            mesures = dict(
                entree=entree,
                ebs=ebs,
                adresse_noyau=syms["nova_start"],
                pages_noyau=pages,
                gestionnaire=gestion,
                pilote=pilote,
                sata=stats,
                sha256_sata=avant,
                pci_inchange=True,
                vtd=etat["unites"],
                pci=etat["pci"],
                traces_cumulatives=jalons,
                halt=True,
                octets_pcap=[24, 24],
                journal=[
                    l
                    for l in log.decode("ascii", "replace").splitlines()
                    if l.startswith(("A8 ", "PROC "))
                ],
            )
            if verifier_efi:
                mesures["surveillance_set_variable"] = dict(adresse=setter, appels=0, fin="HLT")
        finally:
            d.sock.close()
    lignes = (out / "transactions.log").read_text().splitlines()
    mesures["evenements"] = dict(Counter(l.split()[0] for l in lignes if l.strip()))
    # Toute écriture reste visible. Une réécriture PCI du xHCI hérité est un
    # écart au zéro écriture global, même si sa valeur finale est identique.
    mesures["zero_ecriture_pci_vtd_sata"] = not lignes
    reemission = (
        f"pci_cfg_write qemu-xhci {bdf[5:]} @0x4 <- {etat['pci'][bdf]['cmd']:#x}"
    )
    verifier(
        all(l == reemission for l in lignes)
        and not jalons["appel_ebs"]
        and jalons["retour_ebs"] == jalons["noyau"] == lignes,
        "Écriture hors de l'appel ExitBootServices ou commande USB différente",
    )
    return mesures
