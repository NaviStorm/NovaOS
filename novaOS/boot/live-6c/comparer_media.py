"""Comparer hors VM deux fichiers images réguliers et les rapports du témoin indépendant."""
import argparse
from contextlib import ExitStack
from hashlib import sha256
import json
import mmap
import os
from pathlib import Path
import stat
import sys
import zipfile

BOOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BOOT/"diagnostic-5n"))
from verifier5n import fat_extents, fat_files, geometry
from support import require


def ouvrir(path, pile):
    with os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),"rb",buffering=0) as f:
        require(stat.S_ISREG(os.fstat(f.fileno()).st_mode),"Seuls les fichiers réguliers sont admis")
        return pile.enter_context(mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ))


def comparer(reference, resultat, archive, cas):
    with ExitStack() as pile:
        avant=ouvrir(reference,pile)
        apres=ouvrir(resultat,pile)
        require(len(avant)==len(apres),"Capacité différente")
        ga,gb=geometry(avant),geometry(apres)
        require(ga==gb,"Géométrie différente")
        meta=fat_extents(avant,ga["NOVALOGS"],"NOVALOGS")
        require(meta==fat_extents(apres,gb["NOVALOGS"],"NOVALOGS"),"Réservations différentes")
        fichiers=fat_files(apres,gb["NOVALOGS"],"NOVALOGS")
        attendus=set()
        with zipfile.ZipFile(archive) as z:
            for cell in cas:
                j=json.loads(z.read(cell+"/preuve.json"))
                n=j["ecritures_natives"]
                if not n: continue
                a=j["autorite_6c"]
                sel=[int(p.split("/")[0][4:]) for p,(off,longueur) in meta.items()
                     if p.endswith("/JOURNAL.TXT") and off==a["zones"][0][0]]
                require(len(sel)==1,"Index de réservation ambigu")
                for p,nb in j["journal_natif"]["ecritures"]:
                    attendus.update(range(p,p+nb))
                for nom in ("rapport.json","JOURNAL.TXT","VALIDES.SHA"):
                    chemin=f"BOOT{sel[0]:04d}/"+nom
                    require(fichiers[chemin]==z.read(cell+"/"+nom),"Fichier log divergent")
        changes=[]
        pas=1<<20
        for p in range(0,len(avant),pas):
            a,b=avant[p:p+pas],apres[p:p+pas]
            if a!=b:
                changes.extend((p+i)//512 for i in range(0,len(a),512) if a[i:i+512]!=b[i:i+512])
        require(set(changes)==attendus,"Secteurs réellement modifiés différents des écritures attendues")
        return dict(cas=cas,octets=len(avant),partitions=ga,secteurs_changes=changes,
                    sha256_avant=sha256(avant).hexdigest(),sha256_apres=sha256(apres).hexdigest())


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("reference","resultat","archive"): p.add_argument(n,type=Path)
    p.add_argument("cas",nargs="+")
    a=p.parse_args()
    print(json.dumps(comparer(a.reference,a.resultat,a.archive,a.cas),indent=2))
