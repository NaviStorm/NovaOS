# SPDX-License-Identifier: MIT
"""Rejouer les échanges PCI, le retrait et les refus sur le banc TCG hors réseau."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from mmio import FW_SHA, NOVA, OFF, accord, live, qualification, regression, require


def qualifier(root, cible=False, double=False, retrait=False):
    root=root.resolve(strict=True)
    require(root==NOVA.parent.parent/"OS-build/vtd-remise-materielle" and
            not root.stat().st_mode & 0o077 and shutil.disk_usage(root).free>32<<30,
            "Répertoire du banc ou réserve disque")
    profils=("suite","icmp","udp4","msix","multi-icmp","multi-faute","dmafaute","irqinattendue",
             "piloteperdu","sata","nvme","xhci")
    if cible: profils=("suite",)
    if double:
        profils=("prolonge",)+profils
        os.environ["NOVA_CONFINER_BANC"]="1"
    if retrait:
        profils=("msix",)
        os.environ["NOVA_CONFINER_BANC"]="1"
    images={}
    commande=[sys.executable,"-B",Path(__file__).with_name("banc.py"),root]
    for profil in profils:
        cas=profil.replace("-","")
        subprocess.run(commande+[cas,"image","--profil","suite" if profil=="prolonge" else profil],check=True)
        images[cas]=json.loads((root/cas/"entrees.json").read_bytes())["image"]
    with qualification(root.parent.parent/"OS-worktrees",{},action="Création unique du magasin de la campagne Ethernet"):
        accord(root,"copie-execution-a8",magasin=OFF,firmware=FW_SHA,image=images[profils[0]])
        regression.preparer(root,"inactif",image_inactive=images[profils[0]])
    try:
        for profil in profils:
            cas=profil.replace("-","")
            accord(root,"initialisation-ovmf-a8",fichier=live.digest(root/"inactif/admission.fd"),
                   firmware=FW_SHA,image=images[cas],essai=str(root/cas))
            subprocess.run(commande+[cas,"vm","--profil","suite" if profil=="prolonge" else profil],check=True)
    finally:
        subprocess.run(commande+["cloture","retirer"],check=True)


if __name__=="__main__":
    require(sys.argv[2:] in ([],["--suite"],["--double"],["--retrait-msix"]), "Profil de campagne")
    qualifier(Path(sys.argv[1]),"--suite" in sys.argv,"--double" in sys.argv,"--retrait-msix" in sys.argv)
