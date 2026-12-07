"""Confronte le diagnostic final aux préconditions réelles post-EBS du banc 5Q/6C."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import time
import sys
import zipfile
from types import SimpleNamespace

from lecture import CAPACITES, moderne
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

    def __init__(self, root, cellule, attendu):
        self.attendu = attendu
        self.surveiller_bs = cellule.startswith("v2-")
        if self.surveiller_bs:
            from native_v2 import GardienChronometre, EchecFlush
            self.serveur = EchecFlush if cellule=="v2-flush" else GardienChronometre
        self.cellule = cellule
        self.root = root
        self.suivi = {}
        self.preuves = {}

    def flash(self, cmd, fds, stack):
        if self.surveiller_bs:
            cmd.extend(["-trace","scsi_req_parsed", "-trace","scsi_req_parsed_lba"])
        banque = self.root/"admission.fd"
        # Appelé dans le verrou du transfert. ExitStack ferme la VM avant
        # de contrôler les quatre bases et de retirer le droit d'écriture.
        sys.path.insert(0, str(NOVA/"boot/preparation-a8"))
        from banque import utilisation
        def verifier(p):
            outil = Path(__file__).resolve().with_name("controle_banque.py")
            return json.loads(subprocess.check_output([sys.executable, "-B", outil, p], cwd=NOVA))
        fd = stack.enter_context(utilisation(banque, self.suivi, attendu=self.attendu,
            inscriptible=True, verifier_politique=verifier))
        suivis = [f.fileno() for f in fd]
        ref = banque.lstat()
        require(len(suivis)==2 and len(set(suivis))==2 and all(os.path.samestat(ref,os.fstat(v)) for v in suivis),
                "Descripteurs étrangers à la banque")
        i,=[i for i,v in enumerate(cmd) if str(v).startswith("if=pflash,unit=1,")]
        cmd[i]="if=pflash,unit=1,format=raw,file.driver=file,file.filename=/dev/fdset/101,file.locking=off"
        for fd in suivis:
            fds.append(fd)
            cmd.extend(["-add-fd",f"fd={fd},set=101,opaque=banque"])

    def remettre(self,q,dbg,adresse,cle,vm,bail,j,etape,libere,prets,support,serveur,cas,usb,elf,precedent):
        if self.surveiller_bs:
            from native_v2 import Profil
            self.offset_trace = Path("trace.log").stat().st_size
            emission.emettre(q,dbg,adresse,cle,vm,bail,j,etape,libere,prets,support,serveur,
                                       cas,usb,elf,precedent,profil=Profil)
            self.preuves["autorite"] = j["autorite_6c"]
            self.preuves["controleur_initial"] = etape["controleur"]
            self.preuves["compteurs_remise"] = etape["compteurs"]
            self.debut = time.monotonic()
            return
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

    def surface_limine(self,dbg,elf):
        # À nova_start seulement. Les réponses Limine peuvent être retirées ensuite.
        if not self.surveiller_bs:
            return
        import struct
        nm=subprocess.check_output(["llvm-nm","-C","--defined-only",elf],text=True)
        def adresse(nom):
            a,=[int(l.split()[0],16) for l in nm.splitlines() if l.endswith(" novaos::boot::"+nom)]
            return a
        def mots(p,n):
            require(0xffff800000000000<=p and p+8*n<=1<<64 and p%8==0,"Pointeur Limine")
            return struct.unpack("<"+"Q"*n,bytes.fromhex(dbg.command(f"m{p:x},{8*n:x}")))
        h,=mots(adresse("HHDM")+40,1)
        _,decalage=mots(h,2)
        r,=mots(adresse("FRAMEBUFFER")+40,1)
        _,nombre,liste=mots(r,3)
        require(nombre==1,"Surface unique du laboratoire")
        fb,=mots(liste,1)
        va,w,h,pas,format_pixel=mots(fb,5)
        require(format_pixel & 65535 == 32 and 0<w*4<=pas and pas%4==0 and
                0<h*pas<=128<<20 and va>=decalage,"Géométrie remise")
        self.surface=(va-decalage,w,h,pas)

    def terminal(self,q,dbg,symboles,j):
        nm=subprocess.check_output(["llvm-nm","--defined-only",symboles],text=True)
        a,=[int(l.split()[0],16) for l in nm.splitlines() if l.endswith(" nova_a8_terminal")]
        dbg.watch(a)
        dbg.sock.settimeout(180)
        dbg.resume()
        require(dbg.pc()==a,"Arrêt terminal non atteint")
        dbg.remove(a)
        serie=Path("serie.log").read_bytes()
        if b"NVPLAN " in serie:
            # Ce Q35 expose seulement le GOP en RAM du banc 5J. Réutiliser
            # sa surface déjà attribuée et liée au contrat, sans carte ajoutée.
            from console_ram import projeter
            base,n,_,_,_,fmt=json.loads(Path("contrat.bin").read_bytes()[288:-64])["surface"]
            pa,w,h,pas=self.surface
            require(base<=pa and pa+h*pas<=base+n,"Pixels hors étendue GOP signée")
            # La géométrie du firmware peut changer au chargement du noyau.
            self.preuves["surface_terminale"]=[pa,w,h,pas]
            projeter(q,[pa,h*pas,w,h,pas//4,fmt],"secours.ppm")
        if self.surveiller_bs:
            self.preuves["secondes_remise_terminal"] = time.monotonic() - self.debut
            self.preuves["console"] = [s for s in serie.decode(errors="replace").splitlines() if "NOVALOGS" in s or "VERDICT" in s or "arret=" in s]
            if j["autorite_6c"]["admis"] and not j.get("revoque_avant_utilisation") and self.cellule != "v2-flush":
                require(b"export verifie" in serie and b"NOVALOGS REFUS" not in serie, "Export natif non confirmé")
            else:
                require(b"NOVALOGS REFUS" in serie and b"NVQR " in serie, "Refus ou QR absent")
            return
        require(b"NOVALOGS REFUS | bail post-EBS" in serie and b"NVQR " in serie
                and b"export en cours" not in serie,
                "Absence de reçu non signalée")
        self.preuves["pages_qr"]=serie.count(b"NVQR ")

    def verifier(self,j,srv):
        if self.surveiller_bs:
            from native_v2 import observer_fin
            self.preuves.update(observer_fin(j,srv,self.offset_trace,self.root/"diagnostic.img"))
            return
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
    cellule=sys.argv[4]
    cas_v2 = {"v2-nominal":"nominal","v2-signature":"signature","v2-expire":"expire",
              "v2-rejeu":"rejeu","v2-incarnation":"incoherent","v2-occupe":"occupe","v2-flush":"nominal","v2-remplacement":"retrait-apres-bail"}
    require(cellule in cas_v2 or cellule in ("remise","clone","substitution","lecture-seule","partition-absente","fat-corrompue",
                        "recu-6c","signature-v2-invalide"),
            "Cellule de prévol inconnue")
    cas="absent" if cellule in ("remise","recu-6c","signature-v2-invalide") else cellule
    cas = cas_v2.get(cellule,cas)
    precedent = root/"v2-nominal/recu6c.bin" if cas=="rejeu" else None
    if cas=="occupe":
        img=root/"v2-nominal/support-natif.img"
        digest=transfert6c.usb.empreinte(img.read_bytes())
    sortie=cellule if cellule in cas_v2 else "remise" if cellule=="remise" else "refus-"+cellule
    work=NOVA.parent.parent/"OS-worktrees"
    archive=NOVA.parent.parent/"OS-archives/historique-worktrees-20261207/archives-live-noyau-phase6c"
    a=SimpleNamespace(sortie=root/sortie, media=img, fw=archive/"OVMF_CODE-labo.fd",
        plugin=archive/"temoin-smp.dylib", base5j=work/"diagnostic-uefi-phase5j/novaOS/build",
        build=build, natif=cas, recu_anterieur=precedent,symboles=build/"cargo/x86_64-unknown-none/release/novaos",
        terminal=True,reconnexion=False,sha_firmware=FIRMWARE,sha_plugin=PLUGIN,sha_image=digest,
        cpus=1,threads=1,r05=False,ecran=False)
    campagne=Prevol(root,cellule,sys.argv[3])
    try:
        executer(a,diagnostic=campagne)
    finally:
        with (root/("banque-"+cellule+".json")).open("x") as f:
            json.dump(campagne.suivi,f,indent=2)
        (root/("resultats-"+sortie+".json")).write_text(json.dumps(dict(image=digest,
                                                       constat=campagne.preuves),indent=2)+"\n")


if __name__=="__main__":
    main()
