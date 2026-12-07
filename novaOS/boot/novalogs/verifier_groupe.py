# SPDX-License-Identifier: MIT
"""Relecture publique du laboratoire. Aucun signataire, périphérique ou montage."""
import hashlib
import argparse
import json
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from lecture import CAPACITES, exiger
from implantation import creer
from q35 import construire
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"collecte-pci"))
from relire import decoder
from photos import lire


def commande(cli, v, *args, ok=True):
    p=subprocess.run([sys.executable,"-B",cli,*args[:1],v,"--boot","BOOT0001",*args[1:]],
                     capture_output=True,text=True)
    exiger(p.returncode==(0 if ok else 1),"Statut du lecteur macOS")
    return json.loads(p.stdout)


def volume(z,cas,d):
    # Reconstruire seulement le répertoire BOOT initialement vierge.
    # verifier_natif contrôle indépendamment les preuves du support intégral.
    j=json.loads(z.read(cas+"/mesure.json"))["constat"]
    v=d/cas
    slot=v/"BOOT0001"
    slot.mkdir(parents=True)
    fichiers={nom:bytearray(n) for nom,n in CAPACITES.items()}
    zones=creer()[1][0]
    for i,(lba,n) in enumerate(j["ecritures"]):
        depart=lba*512
        bloc=z.read(f"{cas}/{i}.bin")
        exiger(1<=n<=4 and len(bloc)==512*n,"Taille des données")
        (nom,base),=[(k,a) for k,(a,b) in zip(fichiers,zones)
                     if a<=depart and depart+len(bloc)<=a+b]
        fichiers[nom][depart-base:depart-base+len(bloc)]=bloc
    for nom,octets in fichiers.items():
        (slot/nom).write_bytes(octets)
    return v


def verifier(d,travail,lecteur):
    with TemporaryDirectory(dir=travail) as t:
        p=Path(t)
        with ZipFile(d/"etage-laboratoire.zip") as etage:
            for nom in ("BOOTX64.EFI","NOVAOS.ELF","TIERS.TXT","limine.conf"):
                (p/nom).write_bytes(etage.read(nom))
        initial=p/"vierge.img"
        construire(initial,p)
        archive=d/"preuves-natives-v2.zip"
        subprocess.run([sys.executable,"-B",Path(__file__).with_name("verifier_natif.py"),
                        "verifier",initial,archive],check=True)
        cli=d/"novalogs.pyz"
        with ZipFile(archive) as z:
            v=volume(z,"nominal",p)
            exiger(commande(cli,v,"verifier")["etat"]=="valide","Marqueur")
            doc=commande(cli,v,"analyser")["pci"]
            ancien=hashlib.sha256(initial.read_bytes()).hexdigest()=="b62938e66151b98235252f554a0669efbf05dfc17e3e27f5b5090daa14c3a3c7"
            schema="NovaOS/PCI/1+natif"+("1" if ancien else "2")
            bilan,=[r for r in doc["enregistrements"] if r["type"]=="bilan_natif"]
            exiger(bilan["mode"]=="NOVALOGS" and not doc["budget_epuise"] and
                   doc["schema"]==schema,"Annexe native")
            commande(cli,v,"extraire","--sortie",p/"lecture")
            b=(p/"lecture/COLLECTE.BIN").read_bytes()
            exiger(decoder(b,transport="NOVALOGS")==doc,"Retour binaire")
            print("NOVALOGS",len(b),doc["sha256"],bilan["fonctions"],bilan["unites"])
            chemin=v/"BOOT0001/COLLECTE.BIN"
            with chemin.open("r+b") as f:
                f.write(bytes([b[0]^1]))
            exiger(commande(cli,v,"verifier",ok=False)["etat"]=="refus","Altération acceptée")
            coupe=volume(z,"flush",p)
            exiger(commande(cli,coupe,"verifier",ok=False)["etat"]=="interrompu","Coupure")
            print("Altération et coupure refusées")
            with ZipFile(d/"secours-gop.zip") as images:
                for cas in ("rejeu","expire","signature","incarnation","occupe","remplacement","flush"):
                    png=p/(cas+".png")
                    png.write_bytes(images.read(png.name))
                    # Géométrie Limine mesurée à nova_start. La surface signée
                    # délimite la lecture, même après un changement de mode vidéo.
                    contrat=json.loads(z.read(cas+"/contrat.bin")[288:-64])
                    base,n,*_=contrat["surface"]
                    mesure=json.loads(z.read(cas+"/mesure.json"))["constat"]
                    pa,w,h,pas=mesure["surface_terminale"]
                    entete=png.read_bytes()[:24]
                    exiger(0<w*4<=pas and h>0 and base<=pa and pa+h*pas<=base+n
                           and entete.startswith(b"\x89PNG\r\n\x1a\n")
                           and entete[12:16]==b"IHDR" and struct.unpack(">II",entete[16:])==(w,h),
                           "Dimensions ou étendue de capture")
                    flux=lire(lecteur,[png])
                    # Cette cohorte emploie la même topologie et le même relevé
                    # déterministe avant toute tentative de dépôt.
                    exiger(flux==b,"Secours différent du relevé nominal")
                    qr=decoder(flux)
                    serie=z.read(cas+"/serie.log")
                    exiger(not qr["budget_epuise"] and qr["schema"]==schema
                           and b"NVPILE 196608 temoin intact" in serie and b"NVPLAN Zstd " in serie,
                           "Secours incomplet")
                    print(cas,qr["sha256"],"QR OK")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for cle in ("dossier","travail","lecteur"):
        cli.add_argument(cle,type=Path)
    a=cli.parse_args()
    verifier(a.dossier.resolve(),a.travail.resolve(),a.lecteur.resolve())
