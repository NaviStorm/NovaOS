# SPDX-License-Identifier: MIT
"""Deux chargeurs de test, un seul ELF. Aucun changement de la remise ni des PTE par le banc."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

from qualifier_photo import (NOVA, OFF, FW, FW_SHA, construire, demarrer, etat_banque,
                             h, live, originaux, records, require, utilisation)


def campagne(root, diagnostic, archive):
    root = root.resolve()
    parent = NOVA.parent.parent
    require((parent/"OS-build/novalogs-usb-physique").resolve() in root.parents
            and shutil.disk_usage(root.parent).free > 40<<30, "Emplacement privé et réserve")
    root.mkdir(mode=0o700)
    elf = diagnostic/"cargo/x86_64-unknown-none/release/novaos"
    result = {"elf":live.digest(diagnostic/"stage/NOVAOS.ELF"),"essais":{},"banques":{}}
    images = {}
    for nom in ("ancienne","corrigee","compacte"):
        src=root/("limine-"+nom)
        if nom=="compacte":
            src=root/"limine-corrigee"
        else:
            with (root/(nom+".log")).open("wb") as journal:
                subprocess.run(["sh",NOVA/"boot/preparation-a8/chargeur.sh",archive,src,"--novalogs-usb",
                           "--test-carte-"+nom],check=True,
                           stdout=journal,stderr=subprocess.STDOUT)
        stage=shutil.copytree(diagnostic/"stage",root/("stage-"+nom))
        # OVMF ne transmet pas toujours l’EDID. Seules ces images témoins
        # imposent un mode GOP. Le candidat distribué reste automatique.
        conf=stage/"limine.conf"
        mode="1024x768" if nom=="compacte" else "1920x1080"
        conf.write_text(conf.read_text().replace("    protocol: limine","    protocol: limine\n    resolution: "+mode+"x32"))
        pe=shutil.copyfile(src/"bin/BOOTX64.EFI",stage/"BOOTX64.EFI")
        subprocess.run([src/"bin/limine","enroll-config",pe,
                        hashlib.blake2b((stage/"limine.conf").read_bytes()).hexdigest()],check=True)
        require(live.digest(stage/"NOVAOS.ELF")==result["elf"], "Identité du noyau")
        image=root/(nom+".img")
        images[nom]=(image,construire(image,stage,4_005_560_320))
    with live.qualification(parent/"OS-worktrees",{},action="Contre-épreuve HHDM à 4 Gio"):
        original=originaux()["inactif"]
        require(h(original)==OFF and live.digest(FW)==FW_SHA,"Originaux")
        initial=records(original)
        db,=(h(data) for (nom,_),(_,data) in initial.items() if nom=="db")
        bank=root/"admission.fd"
        precedent=OFF
        try:
            with bank.open("xb") as f:
                os.fchmod(f.fileno(),0o400)
                f.write(original)
            for nom,(image,digest) in images.items():
                suivi=result["banques"][nom]={}
                with utilisation(bank,suivi,attendu=precedent,inscriptible=True,
                                 verifier_politique=lambda p:etat_banque(p,initial,db)) as fd:
                    result["essais"][nom]=demarrer(root/nom,image,digest,bank,fd,elf,False,
                        n=4,topo="1,maxcpus=8,sockets=1,cores=4,threads=2",pairs=True,
                        ram=768,haute=True,placement_test=True,manque=nom=="ancienne",dimensions=(1920,1080))
                if nom!="ancienne":
                    pixels=result["essais"][nom]["pixels"]
                    require((pixels["largeur"],pixels["hauteur"])==((1024,768) if nom=="compacte" else (1920,1080)),"Mode GOP réel")
                precedent=suivi["apres"]["fichier"]
                require(live.digest(image)==digest,"Intégrité USB")
        finally:
            bank.unlink(missing_ok=True)
            result["retrait"]=not bank.exists()
            result["original"]=h(originaux()["inactif"])
            result["firmware"]=live.digest(FW)
            (root/"comparaison.json").write_text(json.dumps(result,indent=2)+"\n")
            require(result["retrait"] and result["original"]==OFF and result["firmware"]==FW_SHA,"Retrait ou originaux")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for nom in ("sortie","diagnostic","archive"):
        p.add_argument(nom,type=Path)
    a=p.parse_args()
    campagne(a.sortie,a.diagnostic.resolve(),a.archive.resolve())
