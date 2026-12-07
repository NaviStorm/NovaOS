"""Croisement producteur Rust, client QEMU-IO, gardien NBD, FAT et lecteur macOS."""
from contextlib import ExitStack, chdir
from hashlib import sha256
import json
import mmap
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile

from media import Media, Serveur
from lecture import CAPACITES, DIR, lire, exiger, sha
from implantation import verifier

NOVA = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(NOVA/"tests/ethernet_v1"))
from port_qemu import qualification


def fixture(dossier, contenu, numero, binaire):
    brut = dossier / "remise.bin"
    brut.write_bytes(contenu)
    env = dict(os.environ, NOVALOGS_FIXTURE=str(brut), NOVALOGS_SLOT=str(numero))
    rep = subprocess.check_output([binaire, "--ignored", "--exact", "trace_de_publication", "--nocapture"],
                                  text=True, env=env)
    lignes = [l.split() for l in rep.splitlines() if l.startswith("WRITE ")]
    exiger(bool(lignes), "Trace Rust vide")
    return [(int(offset),bytes.fromhex(data)) for _,offset,data in lignes]


def deposer(media, dossier, i, contenu, binaire):
    wd = Path.cwd()
    dossier.mkdir(mode=0o700)
    try:
        os.chdir(dossier)
        with Serveur(media, Path(".")) as srv:
            slot, zones = srv.reserver()
            exiger(slot == i-1, "Réemploi d'un emplacement précédent")
            epoque = bytes([i])*16
            srv.admettre(epoque, time.monotonic()+120)
            trace = fixture(dossier, contenu, i, binaire)
            args = ["qemu-io", "-t", "writeback", "-f", "raw"]
            for j,(secteur,data) in enumerate(trace):
                p = zones[0][0]+secteur*512
                local = Path(f"tranche{j}")
                local.write_bytes(data)
                args.extend(["-c",f"write -s {local} {p} {len(data)}","-c","flush",
                             "-c",f"read {p} {len(data)}"])
            args.append("nbd+unix:///?socket=novalogs.sock")
            debut = time.monotonic()
            run = subprocess.run(args,capture_output=True,timeout=90,check=False)
            duree = time.monotonic()-debut
            if run.returncode or srv.refus or len(srv.relues) != len(trace):
                print(dict(code=run.returncode,refus=srv.refus,erreur=srv.erreur,n=len(srv.ecritures),
                           flush=srv.fsync,relus=len(srv.relues),sortie=run.stdout[-420:],stderr=run.stderr[-420:]),
                      file=sys.stderr)
            exiger(run.returncode==0 and not srv.refus and len(srv.ecritures)==len(trace)
                   and srv.ecritures==srv.relues and srv.fsync==len(trace), "Contrôle des transferts QEMU-IO")
        historique = media.controle()
        exiger(historique[slot][0]=="valide" and all(h==srv.avant[j] for j,h in enumerate(historique)
                if j!=slot), "Modification de l'historique")
        return dict(boot=i,octets_bruts=len(contenu),secteurs=srv.ecritures,flush=srv.fsync,
                    secondes=duree,collecte_sha256=sha(contenu))
    finally:
        os.chdir(wd)


def executer(root, binaire):
    base = NOVA.parent.parent / "OS-build/novalogs-export-natif"
    exiger((root == base or base in root.parents) and root.stat().st_mode & 0o077==0
           and base in binaire.parents and shutil.disk_usage(root).free > 31<<30,"Répertoire du banc")
    dossier=Path(tempfile.mkdtemp(prefix="qualification-media-",dir=root))
    archive=NOVA/"docs/validation/vtd-correction-descripteurs-reels/preuves-q35.zip"
    exiger(sha(archive.read_bytes())=="7eee286241411eb98b321889029af10f28cf1482c0471ac8743f43d1233644e3",
           "Provenance du témoin de collecte")
    with zipfile.ZipFile(archive) as z:
        brut=z.read("menu/mmio-final-quad-longue/remise-pci.bin")
    entree=root/"diagnostic.img"
    with ExitStack() as stack:
        f=stack.enter_context(entree.open("rb"))
        initial=stack.enter_context(mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ))
        media=Media(dossier/"resultat.img",initial,stack)
        preuves=[]
        for i in range(1,len(media.slots)+1):
            preuves.append(deposer(media,dossier/f"boot{i}",i,brut,binaire))
        # Aucune réutilisation après saturation, y compris si un autre objet serveur se présente.
        with chdir(dossier), Serveur(media, Path(".")) as dernier:
            try: dernier.reserver()
            except ValueError as e: exiger(str(e)=="NOVALOGS pleine","Refus inattendu")
            else: raise ValueError("Neuvième BOOT admis")
        with mmap.mmap(media.f.fileno(),0,access=mmap.ACCESS_READ) as apres:
            slots=verifier(apres)
            zones=sorted((lba*512,n*512) for boot in preuves for lba,n in boot["secteurs"])
            pos=0
            hors=sha256()
            for a,n in zones+[(len(initial),0)]:
                exiger(pos<=a and initial[pos:a]==apres[pos:a],"Octet hors des seuls WRITE modifié")
                hors.update(initial[pos:a])
                pos=a+n
            for i,zones_slot in enumerate(slots,1):
                slot=f"BOOT{i:04d}"
                # Vue indépendante et privée de fichiers, obtenue depuis les étendues FAT relues.
                vue=dossier/"lecture"
                vue.mkdir(mode=0o700,exist_ok=True)
                (vue/slot).mkdir(mode=0o700)
                for nom,(a,n) in zip(CAPACITES,zones_slot):
                    (vue/slot/nom).write_bytes(apres[a:a+n])
                desc=os.open(vue,DIR)
                try: etat,doc,fichiers=lire(desc,slot)
                finally: os.close(desc)
                exiger(etat=="valide" and fichiers["COLLECTE.BIN"]==brut and
                       doc.get("session")== (bytes([i])*16).hex(),"Contrelecture indépendante")
            resultat=dict(source="producteur Rust hôte et qemu-io via NBD",avant=sha(initial),
                          apres=sha(apres),hors_ecritures=hors.hexdigest(),support=len(initial),
                          demarrages_simules=preuves,neuvieme="plein")
    (root/"resultats-media.json").write_text(json.dumps(resultat,indent=2)+"\n")
    print("Huit rapports contre-lus, neuvième refusé ; support intégral comparé.")


if __name__=="__main__":
    with qualification(NOVA.parent.parent/"OS-worktrees",{},action="Validation NOVALOGS par QEMU-IO"):
        executer(Path(sys.argv[1]).resolve(strict=True),Path(sys.argv[2]).resolve(strict=True))
