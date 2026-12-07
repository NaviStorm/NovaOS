"""Témoin NOVALOGS hors VM. Aucun chemin de destination fourni par le rapport ou le client."""
import base64
import fcntl
import hashlib
import json
import mmap
import os
from pathlib import Path
import stat
import sys
from tempfile import mkdtemp
from uuid import uuid4
import zlib

from mmio import NOVA, campagne, require
from support_a8 import construire
from verifier5n import geometry, fat_extents
from journaux import history, pad, sums, sync


def lie(f, lecteur):
    return stat.S_ISREG(os.fstat(f.fileno()).st_mode) and os.path.samestat(os.fstat(f.fileno()), os.fstat(lecteur.fileno()))


def digest(f):
    f.seek(0)
    return hashlib.file_digest(f,"sha256").hexdigest()


def hors_slot(f, zones):
    h=hashlib.sha256()
    pos=0
    fin=os.fstat(f.fileno()).st_size
    for debut,n in sorted(zones)+[(fin,0)]:
        require(pos<=debut<=fin-n,"Étendue de comparaison")
        f.seek(pos)
        while pos<debut:
            data=f.read(min(4<<20,debut-pos))
            require(data,"Lecture de comparaison courte")
            h.update(data)
            pos+=len(data)
        pos=debut+n
    return h.hexdigest()


def publier(f, lecteur, attendu, raw):
    require(lie(f,lecteur),"Support étranger")
    require(digest(f)==attendu,"Image modifiée")
    with mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as mm:
        zone=geometry(mm)["NOVALOGS"]
        fichiers=fat_extents(mm,zone,"NOVALOGS")
    slots=[[fichiers[f"BOOT{i:04d}/{n}"] for n in ("rapport.json","JOURNAL.TXT","VALIDES.SHA")] for i in range(1,9)]
    require(len(fichiers)==24 and all(zone[0]<=p<=zone[0]+zone[1]-n for es in slots for p,n in es),"Limites NOVALOGS")
    avant=history(f,slots)
    require(any(s=="libre" for s,_ in avant),"NOVALOGS plein")
    i=next(i for i,(s,_) in enumerate(avant) if s=="libre")
    es=slots[i]
    rapport=dict(schema="NovaOS/PCI/1",sha256=hashlib.sha256(raw).hexdigest(),
                 octets=len(raw),zlib_base64=base64.b64encode(zlib.compress(raw,9)).decode("ascii"))
    data=pad(json.dumps(rapport,separators=(",",":")).encode(),es[0][1])
    txt=pad(b"Collecte Q35 apres arret. SHA-256 dans rapport.json.\n",es[1][1])
    seal=pad(sums(data,txt),es[2][1])
    h=hors_slot(f,es)
    for (p,n),contenu in zip(es,(data,txt,seal)):
        f.seek(p)
        require(f.write(contenu)==n,"Écriture courte")
        sync(f)
        f.seek(p)
        require(f.read(n)==contenu,"Relecture divergente")
    require(hors_slot(f,es)==h and history(f,slots)[i][0]=="valide","Confinement ou sceau")
    return dict(slot=i+1,rapport=rapport["sha256"],hors_slot_sha256=h,plages=es)


def exercice(root):
    root=root.resolve(strict=True)
    require(root==NOVA.parent.parent/"OS-build/vtd-mmio-physique" and root.stat().st_mode&0o077==0,"Répertoire de laboratoire")
    folder=Path(mkdtemp(prefix="export-collecte-",dir=root))
    serie="export"+uuid4().hex[:8]
    path=folder/"usb.img"
    attendu=construire(path,root/"final/stage",4005560320)
    with path.open("r+b",buffering=0) as writer,path.open("rb") as lecteur,(folder/"voisin.img").open("x+b",buffering=0) as voisin:
        fcntl.flock(writer,fcntl.LOCK_EX|fcntl.LOCK_NB)
        voisin.truncate(4<<20)
        voisin.write(b"NovaOS Q35 temoin USB non amorcable")
        h=digest(voisin)
        with (folder/"voisin.img").open("rb") as ro:
            require(lie(writer,lecteur) and not lie(writer,ro),"Identités de fichiers")
            campagne(root,"candidat","mono",serie,video=True,collecte_qr=True,supports=(lecteur,ro))
        run=root/("inactif/mmio-final-mono-"+serie)
        preuve=json.loads((run/"resultat.json").read_bytes())
        require(preuve["image"]==attendu and all(preuve["cpu_hlt"]) and preuve["sata_arret"]==preuve["sata_entree_tache"],"Démarrage ou arrêt non prouvé")
        raw=(run/"remise-pci.bin").read_bytes()
        try:
            publier(voisin,lecteur,attendu,raw)
        except ValueError as e:
            require(str(e)=="Support étranger","Refus inattendu")
        else: raise ValueError("Écriture hors bail admise")
        rapport=publier(writer,lecteur,attendu,raw)
        require(digest(voisin)==h,"Voisin modifié")
        with (run/"interne.raw").open("rb") as interne:
            require(digest(interne)==hashlib.sha256(bytes(4<<20)).hexdigest(),"Témoin SATA modifié")
        rapport.update(essai=run.name,voisin_usb=h,sata_inchange=True,refus_autre_support=True,image_avant=attendu)
        (folder/"export-hote.json").write_text(json.dumps(rapport,indent=2)+"\n")


if __name__=="__main__":
    exercice(Path(sys.argv[1]))
