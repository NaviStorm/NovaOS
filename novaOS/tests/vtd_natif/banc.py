"""Banc Q35 isolé. Le noyau est seul à pouvoir écrire les registres VT-d."""
import argparse
from contextlib import nullcontext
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
    def __init__(self, lien, repondre=True, tours=1, icmp=False, udp=False, suite=False, capture=None):
        self.suite=suite
        if suite:
            from liaison_pci import Liaison, CaptureLivraison
            if capture.parent.name=="prolonge":
                from liaison_longue import Longue
                self.fil=Longue(os.urandom(32),CaptureLivraison(capture))
            else:
                self.fil=Liaison(CaptureLivraison(capture))
            self.dates=[]
        self.icmp = icmp
        self.udp = udp
        self.tours = tours
        self.repondre = repondre
        self.lien = lien
        self.tampon = bytearray()
        self.echanges = []

    def avancer(self):
        if self.suite:
            import time
            instant=time.monotonic_ns()
            retour=self.fil.sortir(instant/1e9)
            if retour:
                self.lien.sendall(struct.pack(">I",len(retour))+retour)
                self.echanges.append(retour.hex())
                self.dates.append(instant)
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
            if self.suite:
                self.echanges.append(data.hex())
                self.dates.append(time.monotonic_ns())
                self.fil.entrer(data)
                continue
            elif self.icmp or self.udp:
                if data[:14] != bytes.fromhex("024e560000015254001234560800"):
                    continue
                if self.udp:
                    from udp4 import repondre
                else:
                    from icmp import repondre
                retour = repondre(data)
            else:
                if data[:18] != bytes.fromhex("024e5600000152540012345688b5") + b"NVT1":
                    continue
                retour=data[6:12]+data[:6]+data[12:14]+b"NVR1"+data[18:]
            require(self.suite or (len(data)==60 and len(self.echanges) < 2*self.tours), "Trame inattendue du pilote")
            self.echanges.append(data.hex())
            if self.repondre:
                self.lien.sendall(struct.pack(">I",len(retour))+retour)
                self.echanges.append(retour.hex())


PROFILS=("icmp","udp4","suite","msi","msix","x2msi","x2msix","sata","xhci","nvme","sans-unite","piloteperdu","delai","irqinattendue","initpartielle","dmafaute")

MULTI=("multi-icmp","multi-contention","multi-faute","multi-piloteperdu","multi-msi","multi-msix","x2multi-msi","x2multi-msix")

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


def executer(root, run, mode, topo="1", *, terminal=False):
    multi = mode in MULTI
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
    donnees = run / "temoin.raw"
    if multi:
        with donnees.open("xb") as f:
            for n in range(128):
                f.write(bytes((n*17+i)&255 for i in range(512)))
            f.truncate(4 << 20)
        pre_donnees = h(donnees.read_bytes())
    qemu = shutil.which("qemu-system-x86_64")
    require(qemu, "QEMU")
    try:
        with qualification(NOVA.parent.parent/"OS-worktrees", verrou, action="VT-d natif NovaOS Q35"):
            if os.environ.get("NOVA_CONFINER_BANC") == "1" or run.name == "prolonge":
                from confinement_local import restreindre
                restreindre()
                journal["confinement_ip"] = True
            avant = inspect(bank)["fichier"]
            verifier_accord("initialisation-ovmf-a8", bank, fichier=avant, firmware=FW_SHA,
                            image=ident["image"], essai=str(run))
            with utilisation(bank, journal, attendu=avant, inscriptible=True, verifier_politique=inspect) as (lecture, fd):
                titulaire=json.loads((NOVA.parent.parent/"OS-worktrees/.qualification-utilitaires-exclusive.lock/owner.json").read_bytes())
                require(titulaire["pid"]==os.getpid(),"Verrou partagé non détenu")
                pair, nic = socket.socketpair(socket.AF_UNIX)
                with pair, nic, (run/"qemu.log").open("xb") as log:
                    sata=mode=="sata"
                    support={"sata":"ide-hd,drive=interne,bus=ide.0",
                        "nvme":"nvme,drive=interne,addr=06.0,serial=NOVATEST,id=protege",
                        "xhci":"qemu-xhci,addr=06.0,id=protege"}.get(mode,
                        "virtio-blk-pci,addr=06.0,drive=interne,disable-modern=on,romfile=")
                    args=[qemu,"-machine","q35,accel=tcg,smm=on"+("" if sata else ",sata=off"),"-global","driver=cfi.pflash01,property=secure,value=on",
                          "-cpu",("max,+x2apic" if mode.startswith("x2") else "max,-x2apic"),"-smp",topo,"-m","384","-nodefaults","-display","none","-monitor","none",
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
                    if multi:
                        args+=["-drive",f"if=none,id=donnees,readonly=on,format=raw,file={donnees}",
                               "-device","virtio-blk-pci,id=stockage,addr=08.0,drive=donnees,disable-legacy=on,iommu_platform=on,romfile="]
                    if mode!="sans-unite":
                        args+=["-device","intel-iommu,aw-bits=48,intremap=on,eim="+("on" if mode.startswith("x2") else "off")+",device-iotlb=off"]
                    if mode=="xhci":
                        args+=["-device","usb-storage,bus=protege.0,drive=interne"]
                    for evenement in ("vtd_ir_remap_msi","vtd_dmar_fault","e1000e_irq_msi_notify","e1000e_irq_msix_notify_vec"):
                        args+=["-trace","enable="+evenement]
                    if mode == "msix":
                        # Distinguer une notification immédiate du rappel EITR
                        # et situer la fermeture du vecteur dans la trace.
                        for evenement in ("e1000e_irq_msix_notify_postponed_vec",
                                          "e1000e_irq_rearm_timer", "e1000e_irq_postponed_by_xitr",
                                          "e1000e_irq_ims_clear_set_imc", "msix_write_config"):
                            args += ["-trace", "enable="+evenement]
                    if mode in ("icmp","udp4","suite"):
                        args += ["-trace", "enable=e1000e_tx_descr", "-trace", "enable=e1000e_rx_descr"]
                    if terminal:
                        require(mode == "icmp" and root == NOVA.parent.parent/"OS-build/vtd-mmio-physique", "Profil console")
                        indice = args.index("-serial")
                        args[indice:indice+2] = ["-chardev", "socket,id=nsh,path=terminal.sock,server=on,wait=off,logfile=serie.log",
                                                  "-serial", "chardev:nsh"]
                    require(args.count("-netdev")==1 and args[args.index("-netdev")+1]==f"socket,id=pair,fd={nic.fileno()}"
                            and "-nodefaults" in args and pair.family==nic.family==socket.AF_UNIX,
                            "Seule la paire Unix privée est admise")
                    for disque in (image,canari,*([donnees] if multi else [])):
                        require(disque.is_file() and not disque.is_symlink() and disque.resolve().parent==run,
                                "Support virtuel privé obligatoire")
                    journal["liaison_locale"]="AF_UNIX sous verrou NovaOS"
                    with subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=log,
                                          pass_fds=(lecture.fileno(),fd.fileno(),nic.fileno()),bufsize=0,cwd=run) as vm:
                        try:
                            q=regression.live.Qmp(vm)
                            temoin=Pair(pair,mode!="delai",2 if multi else 1,icmp=mode in ("icmp","multi-icmp"),udp=mode=="udp4",suite=mode=="suite",capture=run/"livraison.pcap")
                            if multi:
                                from multidomaines import suivre as observer
                            else:
                                observer=suivre
                            from nsh_q35 import saisie
                            with (saisie(run) if terminal else nullcontext()) as dialogue:
                                observer(q,regression.live.Debug,root/"cargo/x86_64-unknown-none/release/novaos",run,temoin,journal,mode)
                            if terminal:
                                journal["nsh"] = dialogue
                            raw=(run/"serie.log").read_text(errors="replace")
                            lines=[x for x in raw.splitlines() if x.startswith(("VTDM","PROC pid="))]
                            require(lines and lines[-1].startswith("VTDM terminal"), "Verdict noyau absent")
                            journal["noyau"]=lines
                            if mode=="suite":
                                journal["liaison"]=temoin.fil.bilan()
                                journal["instants_ns"]=temoin.dates
                                require(
                                        "VTDM serveur SDK TCP Exit(0)" in lines,
                                        "Campagne TCP simultanée incomplète")
                            journal["pair"]=temoin.echanges

                        finally:
                            if vm.poll() is None: vm.terminate()
                            vm.wait(timeout=10)
        require(h(canari.read_bytes())==pre, "Support protégé altéré")
        if multi:
            require(h(donnees.read_bytes())==pre_donnees,"Témoin altéré")
            journal["sha256_donnees"]=pre_donnees
    finally:
        require(refs==originaux(), "Original modifié")
        (run/"controle.json").write_text(json.dumps(dict(essai=mode, **ident, ovmf=journal,
                   verrou_libere="liberation" in verrou, sata_sha256=pre),indent=2)+"\n")
    if multi:
        from multidomaines import verifier
        verifier(run)
    else:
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
        avant_ouverture = []
        actifs=list(root.glob("*/controle.json"))
        passifs=list(banque.parent.glob("passif-*-controle.json"))
        if root == NOVA.parent.parent/"OS-build/vtd-mmio-physique":
            passifs.extend(banque.parent.glob("mmio-*-controle.json"))
        for path in sorted(actifs+passifs, key=lambda p:p.stat().st_mtime_ns):
            d=json.loads(path.read_bytes())
            if path in passifs:
                nom=path.name.removesuffix("-controle.json")
                if not d["banque"] and not (banque.parent/nom).exists() and "liberation" in d["verrou"]:
                    avant_ouverture.append(nom)
                    continue
                avant,apres=(d["banque"][k] for k in ("avant","apres"))
                libere="liberation" in d["verrou"]
            else:
                nom=path.parent.name
                avant,apres=(d["ovmf"][k] for k in ("avant","apres"))
                libere=d["verrou_libere"]
            require(libere and avant["fichier"] == precedent
                    and avant["bases"] == apres["bases"] == bases, "Discontinuité de la copie 5M")
            for etat in (avant, apres):
                require(all({"certdb": "04000000", "VendorKeysNv": "01"}.get(k) == v
                            for k, v in etat["exceptions"].items()), "Initialisation hors autorisation")
            mesures.append(dict(essai=nom, avant=precedent, apres=apres["fichier"],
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
                       bases=bases, controles=mesures, avant_ouverture=avant_ouverture, copie_supprimee=True,
                       verrou_libere="liberation" in verrou), f, indent=2)
        f.write("\n")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("racine",type=Path)
    cli.add_argument("cas")
    cli.add_argument("action",choices=("image","copie","vm","retirer"))
    cli.add_argument("--profil",choices=PROFILS+MULTI,default="msi")
    cli.add_argument("--terminal",action="store_true")
    cli.add_argument("--topologie",choices=("1","2","4","8","4,sockets=1,cores=2,threads=2","6,sockets=2,cores=3,threads=1"),default="1")
    a=cli.parse_args()
    root=a.racine.resolve(strict=True)
    require((root in (NOVA.parent.parent/"OS-build/vtd-backend-production",NOVA.parent.parent/"OS-build/vtd-multidomaines-physiques",NOVA.parent.parent/"OS-build/vtd-remise-materielle") or
             root == NOVA.parent.parent/"OS-build/vtd-mmio-physique" and a.action in ("image","vm","retirer")) and
            (a.cas.isalnum() or a.cas=="sans-unite"),"Chemin privé")
    run=root/a.cas
    if a.action=="image":
        run.mkdir(mode=0o700)
        medium(root,run,a.profil)
    elif a.action=="copie":
        regression.preparer(root,"inactif",image_inactive=json.loads((run/"entrees.json").read_bytes())["image"])
    elif a.action=="retirer": retirer(root)
    else: executer(root,run,a.profil,a.topologie,terminal=a.terminal)
