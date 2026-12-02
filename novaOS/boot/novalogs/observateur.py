"""Confronte le diagnostic final aux préconditions réelles post-EBS du banc 5Q/6C."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile
from types import SimpleNamespace

from lecture import CAPACITES
from media import Media, Serveur
# Importer d'abord le banc 6C. Plusieurs générations ont un module nommé « banc ».
source = Path(__file__).resolve().parents[1]/"live-6c/transfert.py"
spec = importlib.util.spec_from_file_location("transfert6c", source)
transfert6c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(transfert6c)
executer, emission = transfert6c.executer, transfert6c.emission
from qualification_native import FIRMWARE, PLUGIN
from support import require
NOVA = Path(__file__).resolve().parents[2]


class Prevol:
    media = Media
    serveur = Serveur
    noms = tuple(CAPACITES)

    def __init__(self, root, cellule):
        self.cellule = cellule
        self.root = root
        self.suivi = {}
        self.preuves = {}

    def flash(self, cmd, fds, stack):
        banque = self.root/"admission.fd"
        # Les deux descripteurs sont hérités de banque.utilisation dans le parent.
        suivis = [int(v) for v in sys.argv[3:5]]
        ref = banque.lstat()
        require(len(suivis)==2 and len(set(suivis))==2 and all(os.path.samestat(ref,os.fstat(v)) for v in suivis),
                "Descripteurs étrangers à la banque")
        i,=[i for i,v in enumerate(cmd) if str(v).startswith("if=pflash,unit=1,")]
        cmd[i]="if=pflash,unit=1,format=raw,file.driver=file,file.filename=/dev/fdset/101,file.locking=off"
        for fd in suivis:
            fds.append(fd)
            cmd.extend(["-add-fd",f"fd={fd},set=101,opaque=banque"])

    def remettre(self,q,dbg,adresse,cle,vm,bail,j,etape,libere,prets,support,serveur,cas,usb,elf,precedent):
        require(cas in ("absent","clone","substitution","lecture-seule","partition-absente","fat-corrompue"),
                "Ce banc de refus ne délivre aucun reçu d'écriture")
        # La campagne ne signe que le contrat de lecture EFI historique de type 5Q.
        emission.emettre(q,dbg,adresse,cle,vm,bail,j,etape,libere,prets,support,serveur,cas,usb,elf,precedent)
        require(not j["autorite_6c"]["admis"],"Remise d'écriture inattendue")
        if self.cellule in ("recu-6c", "signature-v2-invalide"):
            # Injection négative dans la boîte du noyau à l'arrêt. Le média demeure révoqué.
            archive = NOVA / "docs/validation/live-noyau-6c/qualification-native.zip"
            with zipfile.ZipFile(archive) as z:
                recu = z.read("cpu-1/recu6c.bin")
            require(len(recu) == 840 and recu[:32] == b"NovaOS/QEMU/xHCI/post-EBS/v1".ljust(32,b"\0"),
                    "Type du témoin historique")
            cle.public_key().verify(recu[-64:], recu[:-64])
            if self.cellule == "signature-v2-invalide":
                defi = bytes.fromhex(dbg.command(f"m{adresse:x},20"))
                require(len(defi) == 32 and any(defi) and recu[32:64] != defi, "Défi invité")
                recu = b"NovaOS/QEMU/NOVALOGS/post-EBS/v2" + defi + recu[64:]
            require(len(recu) == 840 and serveur.etat == "quarantaine"
                    and dbg.command(f"M{adresse+40:x},348:" + recu.hex()) == "OK", "Boîte de test")
            self.preuves["temoin_recu"] = self.cellule
        self.preuves["point_post_ebs_atteint"]=True
        self.preuves["cas"]=cas
        self.preuves["termine_firmware"]=libere[2]

    def terminal(self,q,dbg,symboles,j):
        nm=subprocess.check_output(["llvm-nm","--defined-only",symboles],text=True)
        a,=[int(l.split()[0],16) for l in nm.splitlines() if l.endswith(" nova_a8_terminal")]
        dbg.watch(a)
        dbg.sock.settimeout(180)
        dbg.resume()
        require(dbg.pc()==a,"Arrêt terminal non atteint")
        dbg.remove(a)
        serie=Path("serie.log").read_bytes()
        require(b"NOVALOGS REFUS | bail post-EBS" in serie and b"NVQR " in serie
                and b"export en cours" not in serie,
                "Absence de reçu non signalée")
        self.preuves["pages_qr"]=serie.count(b"NVQR ")

    def verifier(self,j,srv):
        require(j["statut_ebs"]==0 and j["keep_iommu_acquitte"] and j["tes"] and j["canaris_intacts"]
                and j["ecritures_natives"]==0 and not srv.ecritures and not srv.refus and
                j["historique_avant"]==j["historique_apres"],"Confinement")
        self.preuves.update(compteurs_avant=j["compteurs_avant"],compteurs_fin=j["compteurs_fin"],
                            tables=j["tables_sha256"],archive_6c_compatible=True)


def main():
    root=Path(sys.argv[1]).resolve(strict=True)
    base=NOVA.parent.parent/"OS-build/novalogs-export-natif"
    require(root==base or base in root.parents, "Espace du banc")
    require(root.stat().st_mode & 0o077==0 and shutil.disk_usage(root).free > 31<<30,"Réserve du banc")
    build=root/"diagnostic"
    img=root/"diagnostic.img"
    digest=sys.argv[2]
    cellule=sys.argv[5]
    require(cellule in ("remise","clone","substitution","lecture-seule","partition-absente","fat-corrompue",
                        "recu-6c","signature-v2-invalide"),
            "Cellule de prévol inconnue")
    cas="absent" if cellule in ("remise","recu-6c","signature-v2-invalide") else cellule
    sortie="remise" if cellule=="remise" else "refus-"+cellule
    work=NOVA.parent.parent/"OS-worktrees"
    archive=work/"archives-live-noyau-phase6c"
    a=SimpleNamespace(sortie=root/sortie, media=img, fw=archive/"OVMF_CODE-labo.fd",
        plugin=archive/"temoin-smp.dylib", base5j=work/"diagnostic-uefi-phase5j/novaOS/build",
        build=build, natif=cas, recu_anterieur=None,symboles=build/"cargo/x86_64-unknown-none/release/novaos",
        terminal=True,reconnexion=False,sha_firmware=FIRMWARE,sha_plugin=PLUGIN,sha_image=digest,
        cpus=1,threads=1,r05=False,ecran=False)
    campagne=Prevol(root,cellule)
    try:
        executer(a,diagnostic=campagne)
    finally:
        (root/("resultats-"+sortie+".json")).write_text(json.dumps(dict(image=digest,
                                                       constat=campagne.preuves),indent=2)+"\n")


if __name__=="__main__":
    main()
