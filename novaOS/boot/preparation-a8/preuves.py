"""Contrôles hors ligne du support, des traces indépendantes et des pixels Q35."""

import argparse
import gzip
import json
import sys
from hashlib import sha256
from pathlib import Path
import re

from geometrie import LIVRAISON, REFERENCE
from support_a8 import NOVA, fat_files, geometry, require

CAPACITE = 4_005_560_320
GRANDE_IMAGE = "134bcb6504d9fdb4bf31c9aead3d47928b5583258017d4e30d61fb6fa215c0e2"
PE = "61856c13511ddbe3e2d687274714daa44ccaa887436f962cc3855da0ed560f90"
AUTH = "5205b7ad84ca2abee2ffe007fc68c80e8fc95fa588530a3b03ba2069e1d2380c"


def empreinte(data):
    return sha256(data).hexdigest()


def ouvrir(p, nom):
    return json.loads((p / (nom + ".json")).read_bytes())


def pixels(ppm, journal, police):
    typ, dims, maxval, rgb = ppm.split(b"\n", 3)
    w, h = map(int, dims.split())
    require((typ, maxval, len(rgb)) == (b"P6", b"255", w * h * 3), "PPM invalide")
    src = police.read_text().split("pub const BASIC_LEGACY:", 1)[1]
    src = src.split(" = [", 1)[1].split("];", 1)[0]
    glyphes = []
    for line in src.splitlines():
        if "NOTHING_TO_DISPLAY" in line:
            glyphes.append(bytes(8))
        elif "[" in line:
            glyphes.append(
                bytes.fromhex("".join(re.findall(r"0x([0-9A-Fa-f]{2})", line)))
            )
    require(
        len(glyphes) == 128 and all(len(g) == 8 for g in glyphes), "Police inconnue"
    )
    idx = {glyphes[i]: chr(i) for i in range(32, 127)}
    colonnes = (w - 32) // 16
    attendues = [ligne[3:] for ligne in journal if ligne.startswith("A8 ")]
    attendues = [
        s[i : i + colonnes] for s in attendues for i in range(0, len(s), colonnes)
    ]
    require(len(attendues) * 20 + 16 <= h, "Capture défilée")
    vues = []
    for row, attendu in enumerate(attendues):
        texte = []
        for col in range(colonnes):
            motif = []
            for j in range(8):
                bits = 0
                for i in range(8):
                    x, y = 16 + 16 * col + 2 * i, 16 + 20 * row + 2 * j
                    a = 3 * (y * w + x)
                    couleur = rgb[a : a + 3]
                    require(
                        couleur in (b"\x10\x18\x27", b"\xe8\xf1\xfb"), "Pixel inconnu"
                    )
                    require(
                        rgb[a : a + 6] == couleur * 2
                        and rgb[a + 3 * w : a + 3 * w + 6] == couleur * 2,
                        "Glyphe incomplet",
                    )
                    if couleur == b"\xe8\xf1\xfb":
                        bits |= 1 << i
                motif.append(bits)
            texte.append(idx.get(bytes(motif), "\ufffd"))
        ligne = "".join(texte).rstrip()
        require(ligne == attendu.rstrip(), "Écart vidéo/série : " + ligne)
        vues.append(ligne)
    return vues


def verifier(dossier, police=None):
    manifeste = (dossier / "SHA256SUMS").read_text().splitlines()
    attendus = {
        p.name
        for p in dossier.iterdir()
        if p.name not in ("README.md", "README.en.md", "SHA256SUMS")
    }
    for ligne in manifeste:
        s, nom = ligne.split("  ", 1)
        require(
            nom in attendus and not (dossier / nom).is_symlink(),
            "Nom d'archive inattendu",
        )
        require(empreinte((dossier / nom).read_bytes()) == s, "Empreinte de " + nom)
        attendus.remove(nom)
    require(not attendus, "Archive incomplète")
    img = gzip.decompress((dossier / LIVRAISON.name).read_bytes())
    require(len(img) == 68 << 20 and empreinte(img) == REFERENCE, "Image 68 Mio")
    g = geometry(img)
    esp = fat_files(img, g["NOVAOS"], "NOVAOS")
    logs = fat_files(img, g["NOVALOGS"], "NOVALOGS")
    require(
        len(logs) == 24 and not any(any(v) for v in logs.values()),
        "NOVALOGS non vierge",
    )
    require(empreinte(esp["EFI/BOOT/BOOTX64.EFI"]) == PE, "Premier PE")
    var = ouvrir(dossier, "variables")
    diff = var["comparaison"]
    require(
        diff["ajouts"] == [AUTH]
        and var["pe_sha256"] == PE
        and var["authenticode"] == AUTH,
        "Admission unique",
    )
    for nom, v in diff["variables"].items():
        require(
            (v["avant"] != v["apres"]) == (nom == "db")
            and v["horodatage_avant"] == v["horodatage_apres"],
            "Différence de politique",
        )
    original = NOVA / "docs/validation/diagnostic-uefi-5o/magasin-ovmf-test.fd.gz"
    require(
        empreinte(original.read_bytes()) == var["archive_sha256"]
        and empreinte(gzip.decompress(original.read_bytes())) == diff["original"],
        "Original 5O",
    )
    for cas in ("admis", "inactif", "capacite"):
        r = ouvrir(dossier, cas)
        ref = r["sata"]["efi"]
        require(
            all(v == ref for k, v in r["sata"].items() if k != "reset")
            and ref["wr_operations"] == ref["flush_operations"] == 0,
            "E/S internes",
        )
        require(
            r["halt"]
            and r["pci_inchange"]
            and r["gestionnaire"]["cpl"] == r["pilote"]["cpl"] == 3
            and r["pages_noyau"]["wp"]
            and r["pages_noyau"]["nxe"],
            "Exécution",
        )
        for nom in ("gestionnaire", "pilote"):
            code = bytes.fromhex(r[nom]["texte_sha256"])
            require(len(code) == 32 and r[nom]["code_octets"] > 0, "Preuve ELF")
        require(r["octets_pcap"] == [24, 24], "Trafic Ethernet")
        tr = r["traces_cumulatives"]
        reemissions = ["pci_cfg_write qemu-xhci 00:02.0 @0x4 <- 0x7"] * 2
        require(
            not tr["appel_ebs"]
            and tr["retour_ebs"] == tr["noyau"] == tr["arret"] == reemissions,
            "Écritures xHCI",
        )
        if cas == "capacite":
            require(
                r["octets"] == CAPACITE
                and r["sha256"] == GRANDE_IMAGE
                and all(all(x.values()) for x in r["politique"].values()),
                "Géométrie finale",
            )
            continue
        if cas == "admis":
            require(all(r["variables_preservees"].values()), "Variables d'admission")
        for nic in ("intel", "inconnu"):
            cap = gzip.decompress((dossier / f"{cas}-{nic}.pcap.gz").read_bytes())
            require(
                len(cap) == 24
                and cap[:4] in (bytes.fromhex("d4c3b2a1"), bytes.fromhex("a1b2c3d4")),
                "PCAP",
            )
        trace = (
            gzip.decompress((dossier / f"{cas}-transactions.log.gz").read_bytes())
            .decode()
            .splitlines()
        )
        require(trace == reemissions, "Trace brute")
        if police:
            ppm = gzip.decompress((dossier / f"{cas}-ecran.ppm.gz").read_bytes())
            for s in pixels(ppm, r["journal"], police):
                print(cas, s)
    for cas in ("original", "efi-altere"):
        r = ouvrir(dossier, cas)
        log = "\n".join(r["serie"])
        require(
            "Access Denied" in log
            and "No bootable option" in log
            and "NOVA8 EFI entree=" not in log
            and all(r["variables_preservees"].values()),
            "Refus firmware",
        )
    require(
        ouvrir(dossier, "efi-altere")["authenticode_altere"] != AUTH, "Altération du PE"
    )
    require(
        "does not match!" in "\n".join(ouvrir(dossier, "pilote-altere")["serie"]),
        "Refus ELF",
    )
    require(
        "CHECKSUM MISMATCH FOR CONFIG FILE"
        in ouvrir(dossier, "configuration")["serie"],
        "Refus configuration",
    )
    require(
        ouvrir(dossier, "campagne")["magasins_jetables_supprimes"]
        and ouvrir(dossier, "cloture")["temporaires_supprimes"],
        "Copies temporaires",
    )
    sys.path.insert(0, str(NOVA / "tests/ethernet_v1"))
    from relire_udp import verify as relire_datagrammes

    for arch in ("q35", "arm"):
        compteurs = ouvrir(dossier, "udp-" + arch)
        require(compteurs["succes"] and compteurs["liberation"], "Essai UDP inachevé")
        relire_datagrammes(dossier / ("udp-" + arch + ".pcap.gz"))
    incident = ouvrir(dossier, "ecart-banc-udp")
    require(
        incident["sortie_et_dossier_absents"]
        and incident["original_5o_sha256_apres"] == var["archive_sha256"]
        and incident["empreinte_ancien_chargeur"] != AUTH,
        "Traçabilité du banc historique séparé",
    )
    print(
        "Empreintes, chaîne USB, deux géométries, CPL3, traces, refus et politique vérifiés."
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dossier", type=Path, default=LIVRAISON.parent)
    p.add_argument(
        "--police",
        type=Path,
        help="font8x8 0.3.1 src/legacy.rs pour décoder tous les glyphes visibles",
    )
    args = p.parse_args()
    verifier(args.dossier, args.police)
