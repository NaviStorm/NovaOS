"""Reconstitue la même ESP à la capacité exacte, exclusivement en fichier ordinaire neuf."""

import argparse
import gzip
from hashlib import sha256
from pathlib import Path
import tempfile
from support_a8 import NOVA, ROLES, construire, fat_files, geometry, require

REFERENCE = "e42c560e8a8ed844f6b1d842a8e485ff8687f79d5ee48cc68cccfc77f41c146e"
LIVRAISON = NOVA / "docs/validation/preparation-a8/novaos-a8-labo-68mio.img.gz"


REFERENCE_DEV = "e16202e5e8fe65509b9db590a80100bd91e597f7e9899b1072b4b988d5801c59"
LIVRAISON_DEV = NOVA / "docs/validation/a8-developpement-physique/novaos-developpement-68mio.img.gz"
REFERENCE_SMP = "63819cceb81a81d98c96c575c2f80b424e20c08472142f639816c8564ea228cf"
LIVRAISON_SMP = NOVA / "docs/validation/correction-regression-dynabook/novaos-passif-68mio.img.gz"
REFERENCE_DMA = "a7340c1de3967c13dea5a207a6c66fa351e239105decb48bc79b1cbbe8ff8ddc"
LIVRAISON_DMA = NOVA / "docs/validation/ethernet-confinement-natif/novaos-passif-68mio.img.gz"
REFERENCE_VTD = "eee8f8a131f96d7459ad4adfb9b8ba6cb7c43bbc15148aaae7b79647f2690797"
LIVRAISON_VTD = NOVA / "docs/validation/ethernet-vtd-physique/novaos-passif-68mio.img.gz"
REFERENCE_MULTI = "9a832f46b727dfae73931aa21533433585a5eb3579720980e5150b9647cd3355"
LIVRAISON_MULTI = NOVA / "docs/validation/vtd-multidomaines-physiques/novaos-passif-68mio.img.gz"
REFERENCE_REMISE = "de07cca0fa64e9c280825916820cfe6d03d2f8f89a50e5b0c65c6e98395fa467"
LIVRAISON_REMISE = NOVA / "docs/validation/vtd-remise-materielle/novaos-passif-68mio.img.gz"
REFERENCE_MMIO = "69fd1de6aed6b2877bdbf402b911a017b55d66f7329e5f3fde33708301f7575d"
LIVRAISON_MMIO = NOVA / "docs/validation/vtd-mmio-physique/novaos-passif-6bdb117dafd0-68mio.img.gz"
REFERENCE_CONSOLE = "98f56aa27e41a130ddf2108c62dcb800ea539e8897ce5bcc75dd0a712d57d02e"
LIVRAISON_CONSOLE = NOVA / "docs/validation/vtd-ressources-console/novaos-passif-5abd30d56421-68mio.img.gz"

REFERENCE_NORMALISATION = "28036d9ae101da00ba1b8690712f3a8f4dc140573fd3cea25a97ba66dc4ed7fa"
LIVRAISON_NORMALISATION = NOVA / "docs/validation/vtd-normalisation-ressources/novaos-passif-43e0dd72f4a4-68mio.img.gz"


REFERENCE_COLLECTE = "f5b28530dbb8ab17079810b8f537afee6433a1c14f838ef7887c742f12ced279"
LIVRAISON_COLLECTE = NOVA / "docs/validation/vtd-collecte-descripteurs/collecte-pci-68mio.img.gz"


REFERENCE_REELS = "94c9a6870e0514b037e9e34e050c1383ef602d8c727c831494c33fd1a639c0d2"
LIVRAISON_REELS = NOVA / "docs/validation/vtd-correction-descripteurs-reels/passif-qr-68mio.img.gz"


def adapter(archive, dest, taille, *, reference=REFERENCE):
    with gzip.open(archive, "rb") as f:
        raw = f.read((68 << 20) + 1)
    require(
        len(raw) == 68 << 20 and sha256(raw).hexdigest() == reference,
        "Image de référence inconnue",
    )
    parts = geometry(raw)
    esp = fat_files(raw, parts["NOVAOS"], "NOVAOS")
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        stage = Path(tmp)
        for nom, _, _ in ROLES:
            (stage / nom).write_bytes(esp[nom])
        (stage / "BOOTX64.EFI").write_bytes(esp["EFI/BOOT/BOOTX64.EFI"])
        return construire(dest, stage, taille)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("sortie", type=Path)
    p.add_argument("--octets", type=int, required=True)
    p.add_argument("--archive", type=Path, default=LIVRAISON)
    profil = p.add_mutually_exclusive_group()
    profil.add_argument("--developpement", action="store_true", help="Employer la livraison de développement commune")
    profil.add_argument("--regression-smp", action="store_true", help="Employer le candidat commun après correction SMP")
    profil.add_argument("--confinement", action="store_true", help="Employer le diagnostic passif DRHD et PCI")
    profil.add_argument("--vtd-physique", action="store_true", help="Employer le candidat vérifié sur les collectes DMAR")
    profil.add_argument("--vtd-multidomaines", action="store_true", help="Employer le diagnostic passif des ressources héritées")
    profil.add_argument("--vtd-remise", action="store_true", help="Employer le diagnostic passif avec attribution des refus DRHD")
    profil.add_argument("--vtd-mmio", action="store_true", help="Employer le diagnostic passif ECAM et MMIO")
    profil.add_argument("--vtd-console", action="store_true", help="Employer le diagnostic passif avec attribution PCI et console paginée")
    profil.add_argument("--vtd-normalisation", action="store_true", help="Employer le candidat à ressources PCI normalisées")
    profil.add_argument("--collecte-pci", action="store_true", help="Employer le candidat passif de collecte optique")
    profil.add_argument("--descripteurs-reels", action="store_true", help="Diagnostic passif avec collecte QR facultative")
    a = p.parse_args()
    if a.descripteurs_reels:
        if a.archive != LIVRAISON:
            p.error("--archive et --descripteurs-reels sont exclusifs")
        print(adapter(LIVRAISON_REELS, a.sortie, a.octets, reference=REFERENCE_REELS))
    elif a.collecte_pci:
        if a.archive != LIVRAISON:
            p.error("--archive et --collecte-pci sont exclusifs")
        print(adapter(LIVRAISON_COLLECTE,a.sortie,a.octets,reference=REFERENCE_COLLECTE))
    elif a.vtd_normalisation:
        if a.archive != LIVRAISON:
            p.error("--archive et --vtd-normalisation sont exclusifs")
        print(adapter(LIVRAISON_NORMALISATION, a.sortie, a.octets, reference=REFERENCE_NORMALISATION))
    elif a.vtd_console:
        if a.archive != LIVRAISON:
            p.error("--archive et --vtd-console sont exclusifs")
        print(adapter(LIVRAISON_CONSOLE, a.sortie, a.octets, reference=REFERENCE_CONSOLE))
    elif a.vtd_mmio:
        if a.archive != LIVRAISON:
            p.error("--archive et --vtd-mmio sont exclusifs")
        print(adapter(LIVRAISON_MMIO, a.sortie, a.octets, reference=REFERENCE_MMIO))
    elif a.vtd_remise:
        if a.archive != LIVRAISON:
            p.error("--archive et --vtd-remise sont exclusifs")
        print(adapter(LIVRAISON_REMISE, a.sortie, a.octets, reference=REFERENCE_REMISE))
    elif a.vtd_multidomaines:
        if a.archive != LIVRAISON:
            p.error("--archive et --vtd-multidomaines sont exclusifs")
        print(adapter(LIVRAISON_MULTI, a.sortie, a.octets, reference=REFERENCE_MULTI))
    elif a.vtd_physique:
        if a.archive != LIVRAISON:
            p.error("--archive et --vtd-physique sont exclusifs")
        print(adapter(LIVRAISON_VTD, a.sortie, a.octets, reference=REFERENCE_VTD))
    elif a.confinement:
        if a.archive != LIVRAISON:
            p.error("--archive et --confinement sont exclusifs")
        print(adapter(LIVRAISON_DMA, a.sortie, a.octets, reference=REFERENCE_DMA))
    elif a.regression_smp:
        if a.archive != LIVRAISON:
            p.error("--archive et --regression-smp sont exclusifs")
        print(adapter(LIVRAISON_SMP, a.sortie, a.octets, reference=REFERENCE_SMP))
    elif a.developpement:
        if a.archive != LIVRAISON:
            p.error("--archive et --developpement sont exclusifs")
        print(adapter(LIVRAISON_DEV, a.sortie, a.octets, reference=REFERENCE_DEV))
    else:
        print(adapter(a.archive, a.sortie, a.octets))
