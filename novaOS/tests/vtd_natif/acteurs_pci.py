# SPDX-License-Identifier: MIT
"""Exercer le canal privé des deux ELF livrés contre le modèle CPU historique."""
import argparse
from hashlib import blake2b
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

NOVA = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(NOVA / "boot/preparation-a8"))
import regression
from developpement import (FW, FW_SHA, OFF, comparer_bases, h, originaux,
                           records, utilisation, verifier_journal)
from support_a8 import construire, require
from port_qemu import qualification
sys.path.insert(0, str(NOVA / "tests/ethernet_pci"))
import invite
from contexte_temp import repertoire


def preparer(root, passif, limine):
    kernel = invite.construire(root, passif / "paquets")
    stage = root / "stage"
    stage.mkdir()
    data = kernel.read_bytes()
    (stage / "NOVAOS.ELF").write_bytes(data)
    conf = ("timeout: 0\neditor_enabled: no\nremember_last_entry: no\nserial: yes\n"
            "hash_mismatch_panic: yes\n/Modele PCI\n    protocol: limine\n"
            "    path: boot():/NOVAOS.ELF#" + blake2b(data).hexdigest() +
            "\n    cmdline: sdk-example\n").encode()
    (stage / "limine.conf").write_bytes(conf)
    shutil.copyfile(passif / "stage/TIERS.TXT", stage / "TIERS.TXT")
    pe = stage / "BOOTX64.EFI"
    shutil.copyfile(limine / "bin/BOOTX64.EFI", pe)
    subprocess.run([limine / "bin/limine", "enroll-config", pe, blake2b(conf).hexdigest()], check=True)
    return dict(base_sonde=invite.BASE, noyau=h(data), modele=h((root / "modele.elf").read_bytes()),
                pilotes={n:h((passif / "paquets" / (n+".elf")).read_bytes()) for n in ("alx","e1000e")},
                image=construire(root / "modele.img", stage, 68 << 20))


def observer(root, lecture, fd):
    log = root / "serie.log"
    commande = ["qemu-system-x86_64", "-machine", "q35,accel=tcg,smm=on", "-cpu", "max",
                "-global", "driver=cfi.pflash01,property=secure,value=on", "-m", "384", "-smp", "1",
                "-nodefaults", "-display", "none", "-monitor", "none", "-no-reboot", "-nic", "none",
                "-serial", "file:"+str(log), "-device", "VGA",
                "-drive", "if=pflash,unit=0,format=raw,readonly=on,file="+str(FW),
                "-add-fd", f"fd={fd.fileno()},set=95,opaque=banque-privee",
                "-add-fd", f"fd={lecture.fileno()},set=95,opaque=lecture-banque",
                "-drive", "if=pflash,unit=1,format=raw,file.driver=file,file.filename=/dev/fdset/95,file.locking=off",
                "-drive", "if=none,id=bootdisk,format=raw,snapshot=on,file="+str(root/"modele.img"),
                "-device", "virtio-blk-pci,drive=bootdisk,disable-modern=on,romfile=,bootindex=1"]
    with subprocess.Popen(commande, pass_fds=(lecture.fileno(),fd.fileno())) as vm:
        try:
            fin = time.monotonic()+240
            while vm.poll() is None and time.monotonic()<fin:
                texte = log.read_text(errors="replace") if log.exists() else ""
                if "Ethernet PCI qualification Ring3 terminee" in texte:
                    lignes = [s for s in texte.splitlines() if s.startswith("Ethernet PCI")]
                    require(sum(" valide profil=" in s for s in lignes)==6 and
                            sum(" refus profil=" in s for s in lignes)==8, "Matrice Ring 3")
                    return lignes
                if "Panique du noyau" in texte or "Erreur fatale" in texte:
                    break
                time.sleep(0.2)
            raise RuntimeError("Verdict absent, consulter serie.log")
        finally:
            if vm.poll() is None:
                vm.terminate()
                try:
                    vm.wait(10)
                except subprocess.TimeoutExpired:
                    vm.kill()


def campagne(root, passif, limine):
    root = repertoire(root, neuf=True)
    resultat = preparer(root, passif.resolve(), limine.resolve())
    with qualification(NOVA.parent.parent/"OS-worktrees", {}, action="Canal privé PCI, modèle CPU Q35"):
        source = originaux()["inactif"]
        require(h(source)==OFF and h(FW.read_bytes())==FW_SHA, "Originaux")
        initial = records(source)
        db, = (h(v[1]) for k,v in initial.items() if k[0]=="db")

        def inspecter(path):
            brut = path.read_bytes()
            etat = records(brut)
            bases = comparer_bases(initial, etat, db)
            require(etat.get(regression.LIMINE)==initial.get(regression.LIMINE), "Variable Limine")
            return dict(fichier=h(brut), bases=bases,
                        exceptions=verifier_journal(brut, bases, regression.LIMINE))

        banque = root / "admission.fd"
        sortie = banque.open("xb")
        try:
            with sortie:
                os.fchmod(sortie.fileno(),0o400)
                sortie.write(source)
            with utilisation(banque, resultat, attendu=OFF, inscriptible=True,
                             verifier_politique=inspecter) as fds:
                resultat["journal"] = observer(root, *fds)
        finally:
            banque.unlink()
            require(h(originaux()["inactif"])==OFF and h(FW.read_bytes())==FW_SHA, "Originaux après")
            resultat["retrait"] = not banque.exists()
            (root/"resultat.json").write_text(json.dumps(resultat, indent=2)+"\n")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for nom in ("sortie","diagnostic","limine"):
        p.add_argument(nom,type=Path)
    a=p.parse_args()
    campagne(a.sortie,a.diagnostic,a.limine)
