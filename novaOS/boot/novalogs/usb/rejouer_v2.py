"""Reconstitue le support historique en fichier privé et rejoue les huit preuves sans VM."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

NOVALOGS = Path(__file__).resolve().parents[1]
NOVA = NOVALOGS.parents[1]
DOSSIER = NOVA / "docs/validation/mmio-vtd-remise-usb"
HISTORIQUE = NOVA / "docs/validation/novalogs-export-natif/preuves-natives-v2.zip"
TAILLES = {"BOOTX64.EFI":327680, "NOVAOS.ELF":6149920, "TIERS.TXT":142672, "limine.conf":319}


def rejouer():
    sys.path.insert(0, str(NOVALOGS))
    from q35 import construire

    racine = (NOVA.parent.parent / "OS-build").resolve(strict=True)
    if not racine.is_dir() or shutil.disk_usage(racine).free < 31 << 30:
        raise ValueError("OS-build et réserve de 30 Gio requis")
    preuves = json.loads((DOSSIER/"reconstruction.json").read_text())
    with tempfile.TemporaryDirectory(prefix="relecture-novalogs-v2-", dir=racine) as tmp:
        stage = Path(tmp)/"stage"
        stage.mkdir(mode=0o700)
        with zipfile.ZipFile(DOSSIER/"composants-historiques-v2.zip") as z:
            if len(z.infolist()) != len(TAILLES) or set(z.namelist()) != set(TAILLES):
                raise ValueError("Composants historiques inattendus")
            for nom, n in TAILLES.items():
                if z.getinfo(nom).file_size != n:
                    raise ValueError("Taille historique divergente")
                data = z.read(nom)
                if hashlib.sha256(data).hexdigest() != preuves["fichiers"][nom][0]:
                    raise ValueError("Composant historique divergent")
                (stage/nom).write_bytes(data)
        image = Path(tmp)/"initial.img"
        if construire(image, stage) != "a4fac80fe582fa03aca297258e08340f3ee31c232d87878dca4802ca73686964":
            raise ValueError("Le support diffère de la campagne v2")
        subprocess.run([sys.executable,"-B",NOVALOGS/"verifier_natif.py","verifier",image,HISTORIQUE],
                       check=True)


if __name__ == "__main__":
    rejouer()
