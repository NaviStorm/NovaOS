"""Conserver et vérifier la remise à froid, les voisins et le diagnostic passif."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
from zipfile import Path as ZipPath, ZipFile

from archives import FICHIERS, empreinte, json_bytes, membre, trace_publique
from archives_multi import PASSIF_FICHIERS, chaine, verifier_banque, verifier_passif
from multidomaines import verifier as verifier_domaines
from qualifier import exiger, verifier

IMAGE = "10d55bfeaf0c55da56a8704b335757e7a875cb8889f167eccc65c0383e5853d7"
TAILLE = 4_005_560_320
BASE = "5ecefeef436e5707c9932669e4572a0b4961fb77"
ACTIFS = dict(reseau="icmp", partage="multi-icmp", sataferme="sata", nvmeferme="nvme", usbferme="xhci")
PASSIFS = {"mono": 1, "duo": 2, "quad": 4, "discontinu": 6, "nouveau-irq0": 8, "efi-inactif": 1}
LOGS = {"historique.txt": "historique.log", "c-abi.txt": "c-abi.log"}
for arch in ("aarch64", "x86_64"):
    LOGS.update({
        f"{arch}/registres.txt": f"registres-{arch}.log",
        f"{arch}/annexe.txt": f"remise-{arch}.log",
        f"{arch}/resolveur.txt": f"resolution-{arch}.log",
        f"{arch}/courtier.txt": f"courtier/{arch}.txt",
        f"{arch}/pilotes.txt": f"pilotes/{arch}/validation.txt",
        f"{arch}/catalogue.txt": f"pilotes/{arch}/catalogue.txt",
        f"{arch}/collectes.txt": f"collectes/{arch}/resultat.txt",
    })


def provenance(root):
    for nom in ("final.img", "reproduction.img"):
        p = root / nom
        with p.open("rb") as f:
            exiger(p.stat().st_size == TAILLE and hashlib.file_digest(f, "sha256").hexdigest() == IMAGE,
                   "Image exacte ou reconstruction passive")
    stage = {}
    for nom in ("BOOTX64.EFI", "NOVAOS.ELF", "limine.conf", "TIERS.TXT"):
        data = (root / "final/stage" / nom).read_bytes()
        exiger(data == (root / "reproduction/stage" / nom).read_bytes(), "Composant passif différent")
        stage[nom] = dict(octets=len(data), sha256=empreinte(data))
    noyau = (root / "reseau/stage/NOVAOS.ELF").read_bytes()
    acteurs = {}
    for nom in ("82574-natif.elf", "82574-service.elf", "82574-client.elf"):
        chemin = "x86_64-unknown-none/release/build/novaos-*/out/" + nom
        candidats = {p.read_bytes() for p in (root / "cargo").glob(chemin)}
        elfs = [b for b in candidats if b and b in noyau]
        exiger(len(elfs) == 1, f"Acteur embarqué {nom}")
        acteurs[nom] = dict(octets=len(elfs[0]), sha256=empreinte(elfs[0]))
    images = {}
    for cas in ACTIFS:
        run = root / cas
        exiger((run / "stage/NOVAOS.ELF").read_bytes() == noyau, "Noyaux actifs différents")
        with (run / "demarrage.img").open("rb") as f:
            images[cas] = hashlib.file_digest(f, "sha256").hexdigest()
    arm = root / "cargo-arm/aarch64-unknown-none-softfloat/release/novaos"
    return dict(base=BASE, sha256_image=IMAGE, octets=TAILLE, composants_passifs=stage,
                noyau_q35=empreinte(noyau), acteurs_q35=acteurs, images_q35=images,
                noyau_armvirt=empreinte(arm.read_bytes()),
                rustc=subprocess.check_output(["rustup", "run", "stable", "rustc", "--version"], text=True).strip(),
                qemu=subprocess.check_output(["qemu-system-x86_64", "--version"], text=True).splitlines()[0])


def sources():
    chemins = {f"hotes/{n}": rel for n, rel in LOGS.items()}
    chemins["controle-ovmf.json"] = "retrait.json"
    for cas in ACTIFS:
        for fichier in FICHIERS:
            chemins[f"q35/{cas}/{fichier}"] = f"{cas}/{fichier}"
    for cas in PASSIFS:
        run = f"inactif/passif-{cas}-final"
        for fichier in PASSIF_FICHIERS:
            chemins[f"passif/{cas}/{fichier}"] = (
                run + "-controle.json" if fichier == "controle.json" else f"{run}/{fichier}")
    return chemins


def creer(root, dest):
    construction = provenance(root)
    with ZipFile(dest, "x") as z:
        membre(z, "construction.json", json_bytes(construction))
        for nom, rel in sorted(sources().items()):
            data = (root / rel).read_bytes()
            membre(z, nom, trace_publique(data) if nom.endswith("qemu.log") else data)


def relire(archive, police):
    with ZipFile(archive) as z:
        exiger(sorted(z.namelist()) == sorted([*sources(), "construction.json"]) and z.testzip() is None,
               "Inventaire ou CRC de l’archive")
        recu = json.loads(z.read("controle-ovmf.json"))
        ouvertures = chaine(recu)
        info = json.loads(z.read("construction.json"))
        exiger(info["sha256_image"] == IMAGE and info["octets"] == TAILLE and info["base"] == BASE,
               "Identification de la livraison")
        resultats = []
        for cas, mode in ACTIFS.items():
            run = ZipPath(z, f"q35/{cas}/")
            d = json.loads((run / "controle.json").read_bytes())
            o = d["ovmf"]
            verifier_banque(cas, o, recu, ouvertures)
            exiger(d["profil"] == mode and d["image"] == info["images_q35"][cas]
                   and d["noyau"] == info["noyau_q35"], "Provenance du démarrage actif")
            if cas == "partage":
                verifier_domaines(run)
                exiger(o["sha256_donnees"] == "aa954821e15cc4b0164ce7e05fb0976151bd59b6a4bfd94fe3b7ab8718f53670",
                       "Contenu du témoin de lecture")
                lectures = [j["compteurs"]["donnees"]["rd_operations"] for j in o["jalons"]]
                resultats.append(dict(cas=cas, lectures=lectures, restitutions=len(o["reemplois"])))
            else:
                resultats.append(verifier(run))
                if cas != "reseau":
                    exiger(o["commandes_entree"] and o["commandes_entree"] == o["commandes_fin"]
                           and o["controleur_entree"] and o["controleur_entree"] == o["controleur_fin"],
                           "Modification des ressources protégées")
        for cas, cpu in PASSIFS.items():
            run = ZipPath(z, f"passif/{cas}/")
            c = json.loads((run / "controle.json").read_bytes())
            exiger("liberation" in c["verrou"] and recu["archive_originale"] in c["originaux"],
                   "Cycle du banc passif")
            verifier_banque(f"passif-{cas}-final", c["banque"], recu, ouvertures)
            r = json.loads((run / "resultat.json").read_bytes())
            exiger("A8 DRHD fed90000 | registres non etablis : absent de la carte EFI" in r["journal"],
                   "Motif exact du refus passif Q35")
            resultats.append(verifier_passif(run, cas, police, image=IMAGE, vcpu=cpu))
        resultats.append(dict(ouvertures_controlees=len(ouvertures), copie_supprimee=recu["copie_supprimee"]))
        return resultats


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("police", type=Path)
    cli.add_argument("--depuis", type=Path)
    a = cli.parse_args()
    if a.depuis:
        creer(a.depuis, a.archive)
    for r in relire(a.archive, a.police):
        print(json.dumps(r, ensure_ascii=False))
