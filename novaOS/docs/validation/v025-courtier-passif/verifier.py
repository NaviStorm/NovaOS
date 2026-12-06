# SPDX-License-Identifier: MIT
"""Relire une image ordinaire hors ligne. Verify a regular image file offline."""
import argparse
import hashlib
import json
import mmap
from pathlib import Path
import re
import sys
from zipfile import ZipFile

ICI = Path(__file__).resolve().parent
PREUVES = ICI.parent / "v025-courtier-ethernet"
BOOT = ICI.parents[2] / "boot"
sys.path.insert(0, str(BOOT / "novalogs"))
from implantation import verifier as verifier_gpt
from verifier5n import geometry, fat_files
from support import notices

sys.path.insert(0, str(BOOT / "novalogs/usb"))
from pages_cpu import verifier as verifier_pages


def exiger(ok, motif):
    if not ok:
        raise ValueError(motif)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def image(p, q):
    exiger(p.is_file() and not p.is_symlink(), "Fichier image ordinaire requis")
    exiger(p.stat().st_size == q["taille"] == 4_005_560_320, "Taille")
    with p.open("rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as data:
        empreinte = sha(data)
        exiger(empreinte == q["image"] ==
               "965e8fccad6bb2cd871bb3cbdbc8c305162d7c0501d70cc99bf3aec3765ad50b", "SHA-256")
        emplacements = verifier_gpt(data)
        for slot in emplacements:
            for offset, taille in slot:
                exiger(data[offset:offset+taille] == bytes(taille), "NOVALOGS non vierge")
        volumes = geometry(data)
        esp = fat_files(data, volumes["NOVAOS"], "NOVAOS")
        exiger(set(esp) == {"EFI/BOOT/BOOTX64.EFI", "NOVAOS.ELF", "limine.conf", "TIERS.TXT",
                            "LICENCES.TXT"},
               "Fichiers ESP")
        licences = esp.pop("LICENCES.TXT")
        exiger(licences == notices(), "Licences 5E")
        fichiers = {Path(k).name: sha(v) for k, v in esp.items()}
        exiger(fichiers == q["stage"] == q["reconstruction"], "Contenu ESP")
        noyau = hashlib.blake2b(esp["NOVAOS.ELF"]).hexdigest()
        lignes = esp["limine.conf"].decode("ascii").splitlines()
        modes = ["smp-test sans-qr", "smp-test", "smp-test qr-brut"]
        exiger(lignes[:5] == ["timeout: 8", "editor_enabled: no", "remember_last_entry: no",
                             "serial: yes", "hash_mismatch_panic: yes"], "Options")
        exiger([s for s in lignes if s.startswith("/")] == [
            "/NovaOS diagnostic passif", "/NovaOS diagnostic passif + collecte QR",
            "/NovaOS diagnostic passif + QR brut sans compression"], "Menu")
        exiger([s for s in lignes if s.startswith("    ")] ==
               [s for mode in modes for s in ("    protocol: limine",
                 "    path: boot():/NOVAOS.ELF#" + noyau, "    cmdline: " + mode)], "Noyau ou mode")
        return dict(sha256=empreinte, octets=len(data), volumes=volumes, fichiers=fichiers, licences=sha(licences),
                    emplacements=len(emplacements), modes=modes, blake2b=noyau)


def rejouer(q):
    e = q["cas"]
    exiger("refus=R02" in " ".join(e["ancien_fragment"]["panique"]), "Témoin R02")
    pages = e["standard"]["pages_cpu"]
    verifier_pages(pages, pages["rtsoff"])
    exiger(len(e) == 11 and {"standard", "qr", "qr_brut"} <= set(e), "Matrice")
    resultats = {}
    with ZipFile(PREUVES / "traces.zip") as z:
        for nom, c in e.items():
            if nom == "ancien_fragment":
                continue
            s = c["serie"]
            exiger(c["image"] == q["image"] and c["pixels"]["divergents"] == 0, nom)
            exiger(s[-1] == "A8 VERDICT PASSIF OK | arret local | A8 ferme"
                   and "A8 Pilotes actifs 0 | DMA non attribue" in s, nom)
            masque = (1 << c["cpu"]) - 1
            cpu, = [v for v in s if v.startswith("A8 CPU en ligne ")]
            exiger(re.fullmatch(f"A8 CPU en ligne {masque:04x} / {c['cpu']} "
                                r"\| x2?APIC etape 5 erreur 0 IRQ [0-9]+", cpu)
                   and int(cpu.split()[-1]) >= 2, nom)
            retrait, = [v for v in s if "Retraits verifies RO/NX/UC" in v]
            exiger(retrait.endswith("retrait incertain 0"), nom)
            exiger(c["avant"] == c["terminal"] and set(c["terminal"]) ==
                   {"interne", "temoin_nvme", "media1"} and
                   all(v["wr_bytes"] == v["flush_operations"] == 0
                       for v in c["terminal"].values()), nom)
            for nic in ("intel", "inconnu"):
                exiger(len(z.read(f"{nom}/{nic}.pcap")) == 24, nom)
            resultats[nom] = dict(cpu=cpu, apic=c["apics"], retraits=retrait)
    return resultats


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("image", type=Path)
    q = json.loads((PREUVES / "qualification.json").read_bytes())
    print(json.dumps(dict(image=image(cli.parse_args().image, q), q35_archive=rejouer(q)),
                     indent=2, sort_keys=True))
