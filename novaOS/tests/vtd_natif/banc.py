"""Banc Q35 isolé. Le noyau est seul à pouvoir écrire les registres VT-d."""
import argparse
from hashlib import blake2b
import json
import os
from pathlib import Path
import shutil
import socket
import select
import stat
import struct
import subprocess
import sys
from observateur import suivre
from qualifier import verifier as verifier_resultat

NOVA = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(NOVA / "boot/preparation-a8"))
import regression
from developpement import (ARCHIVE_OFF_SHA, FW, FW_SHA, OFF, comparer_bases, h, originaux, records,
                           utilisation, verifier_accord, verifier_journal)
from support_a8 import construire, require
from port_qemu import qualification
from candidat import notices


class Pair:
    def __init__(self, lien, repondre=True):
        self.repondre = repondre
        self.lien = lien
        self.tampon = bytearray()
        self.echanges = []

    def avancer(self):
        if not select.select([self.lien], [], [], 0)[0]:
            return
        bloc = self.lien.recv(65536)
        if not bloc:
            return
        self.tampon.extend(bloc)
        while len(self.tampon) >= 4:
            n = int.from_bytes(self.tampon[:4], "big")
            require(14 <= n <= 65535, "Longueur Ethernet du pair")
            if len(self.tampon) < 4 + n:
                return
            data = bytes(self.tampon[4:4+n])
            del self.tampon[:4+n]
            if data[:18] != bytes.fromhex("024e5600000152540012345688b5") + b"NVT1":
                continue
            require(len(data)==60 and len(self.echanges)==0, "Trame inattendue du pilote")
            retour=data[6:12]+data[:6]+data[12:14]+b"NVR1"+data[18:]
            self.echanges.append(data.hex())
            if self.repondre:
                self.lien.sendall(struct.pack(">I",len(retour))+retour)
                self.echanges.append(retour.hex())


PROFILS=("msi","msix","x2msi","x2msix","sata","xhci","nvme","sans-unite","piloteperdu","delai","irqinattendue","initpartielle","dmafaute")

def medium(root, run, mode):
    stage = run / "stage"
    stage.mkdir()
    kernel = root / "cargo/x86_64-unknown-none/release/novaos"
    nm = subprocess.check_output(
        ["/opt/homebrew/opt/llvm/bin/llvm-nm", "--defined-only", kernel], text=True)
    symboles = {ligne.split()[-1] for ligne in nm.splitlines() if ligne.split()}
    require("NOVA6A_JOURNAL" not in symboles and
            {"nova_start", "nova_vtd_racine_observable", "nova_vtd_arret_observable",
             "nova_vtd_reemploi_observable"} <= symboles,
            "Le banc requiert le profil vtd-natif-q35 sans le diagnostic Live")
    # L'observateur utilise l'ELF de construction pour ses points d'arrêt.
    # Le support n'embarque que l'ELF dépouillé de ses symboles non chargés.
    subprocess.run(["/opt/homebrew/opt/llvm/bin/llvm-objcopy", "--strip-all", kernel,
                    stage / "NOVAOS.ELF"], check=True)
    data = (stage / "NOVAOS.ELF").read_bytes()
    conf = ("timeout: 0\neditor_enabled: no\nremember_last_entry: no\nserial: yes\n"
            "hash_mismatch_panic: yes\n/NovaOS VT-d Q35\n    protocol: limine\n"
            "    path: boot():/NOVAOS.ELF#" + blake2b(data).hexdigest() +
            f"\n    cmdline: vtd-natif-{mode}\n").encode()
    (stage / "limine.conf").write_bytes(conf)
    shutil.copyfile(root / "limine/bin/BOOTX64.EFI", stage / "BOOTX64.EFI")
    subprocess.run([root / "limine/bin/limine", "enroll-config", stage / "BOOTX64.EFI",
                    blake2b(conf).hexdigest()], check=True)
    notices(stage / "TIERS.TXT", root / "limine",
            {**os.environ,"CARGO_TARGET_DIR":str(root/"cargo"),"TMPDIR":str(run)})
    image = run / "demarrage.img"
    digest = construire(image, stage, 68 << 20)
    (run / "entrees.json").write_text(json.dumps(dict(image=digest, noyau=h(data), profil=mode))+"\n")


def executer(root, run, mode):
    image = run / "demarrage.img"
    ident = json.loads((run / "entrees.json").read_bytes())
    require(mode==ident["profil"] and h(image.read_bytes()) == ident["image"], "Image non vérifiée")
    bank = root / "inactif/admission.fd"
    refs = originaux()
    require(h(FW.read_bytes()) == FW_SHA, "Firmware")
    original = records(refs["inactif"])
    db, = (h(v[1]) for k,v in original.items() if k[0]=="db")

    def inspect(path):
        brut = path.read_bytes()
        etat = records(brut)
        bases = comparer_bases(original, etat, db)
        require(etat.get(regression.LIMINE)==original.get(regression.LIMINE), "Écriture du chargeur")
        return dict(fichier=h(brut), bases=bases, exceptions=verifier_journal(brut,bases,regression.LIMINE))

    journal, verrou = {}, {}
    canari = run / "sata.raw"
    with canari.open("xb") as f:
        f.truncate(4 << 20)
    pre = h(canari.read_bytes())
    qemu = shutil.which("qemu-system-x86_64")
    require(qemu, "QEMU")
    try:
        with qualification(NOVA.parent.parent/"OS-worktrees", verrou, action="VT-d natif NovaOS Q35"):
            avant = inspect(bank)["fichier"]
            verifier_accord("initialisation-ovmf-a8", bank, fichier=avant, firmware=FW_SHA,
                            image=ident["image"], essai=str(run))
            with utilisation(bank, journal, attendu=avant, inscriptible=True, verifier_politique=inspect) as (lecture, fd):
                pair, nic = socket.socketpair()
                with pair, nic, (run/"qemu.log").open("xb") as log:
                    sata=mode=="sata"
                    support={"sata":"ide-hd,drive=interne,bus=ide.0",
                        "nvme":"nvme,drive=interne,addr=06.0,serial=NOVATEST,id=protege",
                        "xhci":"qemu-xhci,addr=06.0,id=protege"}.get(mode,
                        "virtio-blk-pci,addr=06.0,drive=interne,disable-modern=on,romfile=")
                    args=[qemu,"-machine","q35,accel=tcg,smm=on"+("" if sata else ",sata=off"),"-global","driver=cfi.pflash01,property=secure,value=on",
                          "-cpu",("max,+x2apic" if mode.startswith("x2") else "max,-x2apic"),"-smp","1","-m","384","-nodefaults","-display","none","-monitor","none",
                          "-serial","file:"+str(run/"serie.log"),"-qmp","stdio","-gdb","unix:observateur.sock,server=on,wait=off","-no-reboot","-S",
                          "-drive","if=pflash,unit=0,format=raw,readonly=on,file="+str(FW),
                          "-add-fd",f"fd={fd.fileno()},set=95,opaque=banque-privee",
                          "-add-fd",f"fd={lecture.fileno()},set=95,opaque=lecture-banque",
                          "-drive","if=pflash,unit=1,format=raw,file.driver=file,file.filename=/dev/fdset/95,file.locking=off",
                          "-drive",f"if=none,id=bootdisk,format=raw,snapshot=on,file={image}",
                          "-device",("ide-hd,drive=bootdisk,bus=ide.1,bootindex=1" if sata else "virtio-blk-pci,addr=05.0,drive=bootdisk,disable-modern=on,romfile=,bootindex=1"),
                          "-drive",f"if=none,id=interne,format=raw,file={canari}",
                          "-device",support,
                          "-netdev",f"socket,id=pair,fd={nic.fileno()}",
                          "-object",f"filter-dump,id=capture,netdev=pair,file={run/'ethernet.pcap'}",
                          "-device","e1000e,addr=07.0,id=ethernet,romfile=,netdev=pair,mac=52:54:00:12:34:56"]
                    if mode!="sans-unite":
                        args+=["-device","intel-iommu,aw-bits=48,intremap=on,eim="+("on" if mode.startswith("x2") else "off")+",device-iotlb=off"]
                    if mode=="xhci":
                        args+=["-device","usb-storage,bus=protege.0,drive=interne"]
                    for evenement in ("vtd_ir_remap_msi","vtd_dmar_fault","e1000e_irq_msi_notify","e1000e_irq_msix_notify_vec"):
                        args+=["-trace","enable="+evenement]
                    with subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=log,
                                          pass_fds=(lecture.fileno(),fd.fileno(),nic.fileno()),bufsize=0,cwd=run) as vm:
                        try:
                            q=regression.live.Qmp(vm)
                            temoin=Pair(pair,mode!="delai")
                            suivre(q,regression.live.Debug,root/"cargo/x86_64-unknown-none/release/novaos",run,temoin,journal,mode)
                            raw=(run/"serie.log").read_text(errors="replace")
                            lines=[x for x in raw.splitlines() if x.startswith(("VTDM","PROC pid="))]
                            require(lines and lines[-1].startswith("VTDM terminal"), "Verdict noyau absent")
                            journal["noyau"]=lines
                            journal["pair"]=temoin.echanges

                        finally:
                            if vm.poll() is None: vm.terminate()
                            vm.wait(timeout=10)
        require(h(canari.read_bytes())==pre, "Support SATA altéré")
    finally:
        require(refs==originaux(), "Original modifié")
        (run/"controle.json").write_text(json.dumps(dict(essai=mode, **ident, ovmf=journal,
                   verrou_libere="liberation" in verrou, sata_sha256=pre),indent=2)+"\n")
    verifier_resultat(run)

def retirer(root):
    """Vérifier la continuité de la copie unique et la retirer sous le verrou du banc."""
    banque = root / "inactif/admission.fd"
    rapport = root / "retrait.json"
    require(not rapport.exists(), "Retrait déjà consigné")
    verrou = {}
    with qualification(NOVA.parent.parent / "OS-worktrees", verrou, action="Retrait de la copie 5M"):
        require(list(root.rglob("*.fd")) == [banque] and banque.resolve(strict=True) == banque,
                "La copie de variables du banc doit être unique")
        s = banque.lstat()
        require(stat.S_ISREG(s.st_mode) and s.st_nlink == 1 and s.st_uid == os.getuid()
                and stat.S_IMODE(s.st_mode) == 0o400, "Propriété ou permissions de la copie")
        initial = records(originaux()["inactif"])
        db, = (h(data) for (nom, _), (_, data) in initial.items() if nom == "db")
        bases = comparer_bases(initial, initial, db)
        precedent = OFF
        mesures = []
        for path in sorted(root.glob("*/controle.json"), key=lambda p: p.stat().st_mtime_ns):
            d = json.loads(path.read_bytes())
            avant, apres = (d["ovmf"][k] for k in ("avant", "apres"))
            require(d["verrou_libere"] and avant["fichier"] == precedent
                    and avant["bases"] == apres["bases"] == bases, "Discontinuité de la copie 5M")
            for etat in (avant, apres):
                require(all({"certdb": "04000000", "VendorKeysNv": "01"}.get(k) == v
                            for k, v in etat["exceptions"].items()), "Initialisation hors autorisation")
            mesures.append(dict(essai=path.parent.name, avant=precedent, apres=apres["fichier"],
                                bases_verifiees=True, initialisations=apres["exceptions"]))
            precedent = apres["fichier"]
        brut = banque.read_bytes()
        require(mesures and h(brut) == precedent, "Dernier démarrage absent du journal")
        final = records(brut)
        require(comparer_bases(initial, final, db) == bases
                and final.get(regression.LIMINE) == initial.get(regression.LIMINE),
                "Confiance ou variable du chargeur modifiée")
        verifier_journal(brut, bases, regression.LIMINE)
        banque.unlink()
        require(not banque.exists() and h(originaux()["inactif"]) == OFF, "Retrait ou original")
    with rapport.open("x") as f:
        json.dump(dict(original=OFF, archive_originale=ARCHIVE_OFF_SHA, firmware=FW_SHA,
                       bases=bases, controles=mesures, copie_supprimee=True,
                       verrou_libere="liberation" in verrou), f, indent=2)
        f.write("\n")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("racine",type=Path)
    cli.add_argument("cas")
    cli.add_argument("action",choices=("image","copie","vm","retirer"))
    cli.add_argument("--profil",choices=PROFILS,default="msi")
    a=cli.parse_args()
    root=a.racine.resolve(strict=True)
    require(root==NOVA.parent.parent/"OS-build/vtd-backend-production" and
            (a.cas.isalnum() or a.cas=="sans-unite"),"Chemin privé")
    run=root/a.cas
    if a.action=="image":
        run.mkdir(mode=0o700)
        medium(root,run,a.profil)
    elif a.action=="copie":
        regression.preparer(root,"inactif",image_inactive=json.loads((run/"entrees.json").read_bytes())["image"])
    elif a.action=="retirer": retirer(root)
    else: executer(root,run,a.profil)
