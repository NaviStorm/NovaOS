"""Diagnostic sans autorité externe. Un seul magasin inactif pour la campagne."""
from pathlib import Path
import argparse
import json
import mmap
import os
import shutil
import sys
import subprocess
import time

from implantation import creer, verifier
from support import gpt, ESP, LOG, S, volume, require
from verifier5n import geometry, fat_files

NOVA = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(NOVA / "boot/preparation-a8"))
from banc_a8 import live
from banque import utilisation, comparer_bases, records
from developpement import FW, FW_SHA, OFF, h, originaux, verifier_journal
from regression import LIMINE, debugger
from support_a8 import ROLES


def construire(path, stage, taille=68 << 20):
    if taille % S:
        raise ValueError("Capacité non alignée")
    blocs = gpt(taille // S)
    fichiers = [(court, long, (stage/nom).read_bytes()) for nom, court, long in ROLES]
    pe = (stage/"BOOTX64.EFI").read_bytes()
    blocs.update(volume(ESP, "NOVAOS", pe, fichiers_racine=fichiers)[0])
    blocs.update(creer()[0])
    with path.open("x+b") as f:
        f.truncate(taille)
        for lba, data in blocs.items():
            f.seek(lba * S)
            f.write(data)
        f.flush()
        with mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as data:
            verifier(data)
            esp = fat_files(data, geometry(data)["NOVAOS"], "NOVAOS")
            require(esp["EFI/BOOT/BOOTX64.EFI"] == pe
                    and all(esp[n] == (stage/n).read_bytes() for n, _, _ in ROLES), "Fichiers EFI")
            return h(data)


def etat_banque(path, initial, db):
    brut = path.read_bytes()
    etat = records(brut)
    bases = comparer_bases(initial, etat, db)
    require(etat.get(LIMINE) == initial.get(LIMINE), "Variable Limine")
    return dict(bases=bases, fichier=h(brut), exceptions=verifier_journal(brut, bases, LIMINE))


def controle(root, img, empreinte, bank, fd, cas):
    build = root / "diagnostic"
    elf = build/"cargo/x86_64-unknown-none/release/novaos"
    syms = live.symboles(elf, ["nova_a8_terminal"])
    run = root / cas
    from contextlib import ExitStack
    with ExitStack() as stack:
        media = [stack.enter_context(img.open("rb"))]
        if cas == "clone":
            clone = root / "clone.img"
            with clone.open("xb") as f:
                shutil.copyfileobj(media[0], f)
            media[0].seek(0)
            media.append(stack.enter_context(clone.open("rb")))
        q = stack.enter_context(live.machine(run,img,FW,bank,384,1,iommu=True,
                                profil_a8=True, cpu_model="max,vendor=GenuineIntel,-x2apic",
                                banque_a8=fd,dimensions=(640,480),supports=media))
        d = stack.enter_context(debugger())
        def stats():
            return {v["device"]: {k:v["stats"][k] for k in ("rd_bytes","wr_bytes","flush_operations")}
                    for v in q.call("query-blockstats") if v["device"] in ("interne","media1","media2")}
        depart = stats()
        live.atteindre(d, syms["nova_start"])
        entree = stats()
        start = time.monotonic()
        d.sock.settimeout(180)
        optique = None
        if cas == "optique":
            from optique import capturer
            optique = capturer(q, d, live, elf, syms["nova_a8_terminal"], root/"lire-qr")
        else:
            live.atteindre(d, syms["nova_a8_terminal"])
        fin = stats()
        lignes = Path("serie.log").read_bytes()
        require(b"NOVALOGS REFUS | bail post-EBS" in lignes and b"NVQR " in lignes
                and b"Collecte PCI QR terminee" in lignes and b"VERDICT PASSIF OK" in lignes,
                "Refus, secours QR ou verdict manquant")
        require(entree["interne"] == fin["interne"] and all(fin[k]["wr_bytes"] == 0 for k in fin),
                "Activité de stockage inattendue")
        require(set(fin) == {"interne", *(f"media{i+1}" for i in range(len(media)))},
                "Observation de tous les médias")
        delta = time.monotonic()-start
        donnees = dict(depart=depart,entree_noyau=entree,terminal=fin,secondes=delta,
                       rapport_usb=False,pages_qr=lignes.count(b"NVQR "),verdict_passif="OK")
        if optique is not None:
            donnees["retour_optique"] = optique
    require(h((run/"interne.raw").read_bytes()) == h(bytes(4<<20)), "Témoin SATA modifié")
    require(live.digest(img) == empreinte and (cas != "clone" or live.digest(clone) == empreinte),
            "Comparaison intégrale des supports")
    return donnees


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("racine", type=Path)
    p.add_argument("--remise", action="store_true", help="Vérifier aussi le transfert 5Q après EBS")
    p.add_argument("--refus-materiels", action="store_true",
                   help="Campagne distincte de refus xHCI après EBS sur la même image de laboratoire")
    p.add_argument("--optique", action="store_true", help="Contrelecture indépendante des pixels du secours QR")
    p.add_argument("--refus-recus", action="store_true", help="Ancien reçu 6C et signature v2 invalide")
    p.add_argument("--native-v2", action="store_true", help="Signature post-EBS sous Q35 instrumenté")
    a = p.parse_args()
    if sum([a.remise, a.refus_materiels, a.optique, a.refus_recus, a.native_v2]) > 1:
        p.error("Choisir une campagne")
    root = a.racine.resolve(strict=True)
    espace = NOVA.parent.parent / "OS-build/novalogs-export-natif"
    require((espace == root or espace in root.parents) and root.stat().st_mode & 0o077 == 0
            and shutil.disk_usage(root).free > 31<<30, "Répertoire privé sous OS-build et réserve")
    bank = root/"admission.fd"
    img = root/"diagnostic.img"
    if a.refus_materiels or a.optique or a.refus_recus:
        precedent = json.loads((root/"resultats-q35.json").read_text())
        empreinte = live.digest(img)
        require(empreinte == precedent["image"], "Image différente de la qualification initiale")
    else:
        empreinte = construire(img, root/"diagnostic/stage")
    mesures = dict(image=empreinte, cas={}, banques={})
    work = NOVA.parent.parent/"OS-worktrees"
    origine = originaux()["inactif"]
    require(h(origine) == OFF and live.digest(FW) == FW_SHA, "Entrées firmware")
    initial = records(origine)
    db, = (h(data) for (nom,_),(_,data) in initial.items() if nom == "db")
    with live.qualification(work, {}, action="Création du magasin de campagne NOVALOGS"):
        with bank.open("xb") as f:
            os.fchmod(f.fileno(),0o400)
            f.write(origine)
    try:
        precedent = OFF
        cas_refus = ["clone", "substitution", "lecture-seule", "partition-absente", "fat-corrompue"]
        campagne = cas_refus if a.refus_materiels else ["sans-bail", "clone"] + (["remise"] if a.remise else [])
        if a.optique:
            campagne = ["optique"]
        if a.refus_recus:
            campagne = ["recu-6c", "signature-v2-invalide"]
        if a.native_v2:
            campagne = ["v2-nominal","v2-rejeu","v2-expire","v2-signature","v2-incarnation","v2-occupe","v2-remplacement","v2-flush"]
        for cas in campagne:
            controle_politique = lambda path: etat_banque(path,initial,db)
            suivi = mesures["banques"][cas] = {}
            if a.native_v2 or cas == "remise" or a.refus_materiels or a.refus_recus:
                # L'observateur ouvre et referme la banque sous le verrou du banc 6C.
                trace = root/("banque-"+cas+".json")
                require(not trace.exists(), "Contrôle de banque déjà présent")
                try:
                    subprocess.run([sys.executable, "-B", Path(__file__).with_name("observateur.py"),
                                    root, empreinte, precedent, cas], check=True)
                finally:
                    if trace.is_file():
                        suivi.update(json.loads(trace.read_bytes()))
                require(suivi["avant"]["fichier"] == precedent and
                        suivi["apres"]["bases"] == suivi["avant"]["bases"], "Continuité des bases")
            else:
                with live.qualification(work, {}, action="Diagnostic NOVALOGS Q35"):
                    with utilisation(bank, suivi, attendu=precedent, inscriptible=True,
                                     verifier_politique=controle_politique) as fd:
                        mesures["cas"][cas] = controle(root,img,empreinte,bank,fd,cas)
            precedent = suivi["apres"]["fichier"]
    finally:
        with live.qualification(work, {}, action="Clôture du magasin de campagne NOVALOGS"):
            bank.unlink()
            require(h(originaux()["inactif"]) == OFF and live.digest(FW) == FW_SHA and not bank.exists(), "Clôture du magasin")
            mesures["original_apres"] = OFF
            nom = "banques-refus.json" if a.refus_materiels else "resultats-q35.json"
            if a.optique:
                nom = "resultats-optique.json"
            if a.refus_recus:
                nom = "banques-recus.json"
            if a.native_v2:
                nom = "banques-v2.json"
            (root/nom).write_text(json.dumps(mesures, indent=2)+"\n")
    print(json.dumps(mesures["cas"]))


if __name__ == "__main__":
    main()
