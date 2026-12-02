"""Archive exclusivement les résultats synthétiques autorisés du banc Q35."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import zipfile
import zlib

from relire import assembler, decoder, exiger


def enregistrer(banc, destination):
    fichiers = {}
    image = json.loads((banc / "inactif/mmio-final-mono-valide/resultat.json").read_bytes())["image"]
    exports = [(p, json.loads(p.read_bytes())) for p in banc.glob("export-collecte-*/export-hote.json")]
    uniques = [(p, v) for p, v in exports if v["image_avant"] == image]
    exiger(len(uniques) == 1, "Export candidat absent ou ambigu")
    chemin, export = uniques[0]
    for profil, essai in (
        ("mono", "mmio-final-mono-valide"), ("quad", "mmio-final-quad-valide"),
        ("efi", "mmio-final-efi-inactif-valide"), ("negatif", "mmio-fixtures-mono-valide"),
        ("export", export["essai"]),
    ):
        source = banc / "inactif" / essai
        for nom in ("resultat.json", "compteurs-qmp.jsonl", "transactions.log", "intel.pcap", "inconnu.pcap", "remise-pci.bin"):
            if (source / nom).is_file():
                fichiers[f"{profil}/{nom}"] = (source / nom).read_bytes()
        fichiers[f"{profil}/controle-ovmf.json"] = source.with_name(essai + "-controle.json").read_bytes()
    for profil in ("mono", "quad"):
        for p in sorted((banc / f"pixels-{profil}").glob("page-*.png")):
            fichiers[f"pixels-{profil}/{p.name}"] = p.read_bytes()
        fichiers[f"optique/{profil}.txt"] = (banc / f"qr-{profil}.txt").read_bytes()
    for nom in ("refus-synthetiques.bin", "qr-video.txt", "capture.mov", "retrait.json", "hotes.txt"):
        fichiers["laboratoire/" + nom] = (banc / nom).read_bytes()
    for profil in ("arm64", "x86_64"):
        for cas in ("remise", "mmio", "rendu"):
            nom = f"{cas}-{profil}.txt"
            lignes = (banc / nom).read_text().splitlines()
            fichiers["laboratoire/" + nom] = ("\n".join(l for l in lignes if "/Users/" not in l) + "\n").encode()
    fichiers["novalogs/export-hote.json"] = chemin.read_bytes()
    with (chemin.parent / "usb.img").open("rb") as medium:
        for (debut, n), nom in zip(export["plages"], ("rapport.json", "JOURNAL.TXT", "VALIDES.SHA")):
            medium.seek(debut)
            fichiers["novalogs/" + nom] = medium.read(n)
    for nom, contenu in fichiers.items():
        exiger(not any(s in contenu for s in (b"/Users/", b"/Volumes/", b"/private/", b"PRIVATE KEY")), nom)
    with zipfile.ZipFile(destination, "x") as archive:
        for nom, contenu in sorted(fichiers.items()):
            info = zipfile.ZipInfo(nom, (2026, 12, 2, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, contenu)


def verifier(chemin):
    with zipfile.ZipFile(chemin) as z:
        exiger(z.testzip() is None, "CRC ZIP")
        def lire(nom):
            return json.loads(z.read(nom))
        for profil, coeurs, ponts in (("mono", 1, 1), ("quad", 4, 2)):
            res = lire(profil + "/resultat.json")
            raw = z.read(profil + "/remise-pci.bin")
            doc = decoder(raw)
            pages = z.read("optique/" + profil + ".txt").decode().splitlines()
            exiger(assembler(pages) == raw and not doc["budget_epuise"], "Restitution QR/RAM")
            exiger(len(res["cpu_hlt"]) == coeurs and all(res["cpu_hlt"]), "Arrêt SMP")
            exiger(sum(r["type"] == "racine" for r in doc["enregistrements"]) == ponts, "Racines")
            carte, = [f for f in doc["topologie"] if (f["vendeur"], f["peripherique"]) == (0x8086, 0x10d3)]
            for bar in res["confinement"]["barres_qmp"]:
                registre, = [r for r in carte["barres_configuration"] if r["dword"] == bar["bar"]]
                exiger(registre["base_pci"] == bar["address"], "BAR PCI différent de QMP")
            usb, = [f for f in doc["topologie"] if f["classe"] == 0x0c0330]
            bar, = [v for v in usb["barres_configuration"] if v["type"] == "memoire64"]
            ressource, = [r["champs"] for r in doc["enregistrements"] if r["type"] == "descripteur"
                          and r["contexte"].get("bdf") == usb["bdf"] and r["contexte"].get("index_bar") == 0]
            exiger(ressource["minimum"] == bar["base_pci"] > 0xffffffff and ressource["granularite"] == 64,
                   "BAR xHCI 64 bits différent du descripteur EFI")
            print(profil, len(raw), doc["sha256"])
        exiger(assembler(z.read("laboratoire/qr-video.txt").decode().splitlines()) == z.read("mono/remise-pci.bin"), "Retour vidéo")
        exiger(z.read("negatif/remise-pci.bin")[16:32] == bytes([12]) + bytes(15), "Cas limites Q35")
        efi = lire("efi/resultat.json")
        exiger(efi["sata"]["efi"] == efi["sata"]["arret"] and efi["halt"] and efi["surveillance_set_variable"]["appels"] == 0, "SATA ou UEFI")
        d = lire("novalogs/export-hote.json")
        r = lire("novalogs/rapport.json")
        raw = zlib.decompress(base64.b64decode(r["zlib_base64"], validate=True))
        exiger(raw == z.read("export/remise-pci.bin") and hashlib.sha256(raw).hexdigest() == r["sha256"] == d["rapport"], "Retour NOVALOGS")
        exiger(d["image_avant"] == efi["image"] and d["refus_autre_support"] and d["sata_inchange"], "Support témoin")
        fin = lire("laboratoire/retrait.json")
        exiger(fin["copie_supprimee"] and fin["verrou_libere"] and all(c["bases_verifiees"] for c in fin["controles"]), "Clôture OVMF")
        print("NOVALOGS, SATA, EFI, injections, vidéo, OVMF OK")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("--depuis-banc", type=Path)
    args = cli.parse_args()
    if args.depuis_banc:
        enregistrer(args.depuis_banc, args.archive)
    verifier(args.archive)
