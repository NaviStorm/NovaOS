"""Relevé ACS d'un pont Q35 vide avant CPU. Aucune image ni variable UEFI."""
import json
import re
import socket
import subprocess
import sys
from pathlib import Path

from mmio import NOVA, cpu_flatview, hmp, live, qualification, require, windows


def observer(root):
    verrou = {}
    cmd = ["qemu-system-x86_64", "-machine", "q35,accel=tcg", "-m", "128",
           "-nodefaults", "-nic", "none", "-display", "none", "-S", "-qmp", "stdio",
           "-qtest", "unix:acs.sock,server=on,wait=off",
           "-device", "pcie-root-port,id=pont,addr=03.0,chassis=1,slot=1"]
    with qualification(root.parent.parent/"OS-worktrees", verrou, action="Inventaire ACS du pont Q35 vide"):
        with subprocess.Popen(cmd,cwd=root,stdin=subprocess.PIPE,stdout=subprocess.PIPE,bufsize=0) as vm:
            try:
                q=live.Qmp(vm)
                require(not q.call("query-status")["running"],"CPU démarré")
                with socket.socket(socket.AF_UNIX) as s:
                    s.settimeout(4)
                    s.connect(str(root/"acs.sock"))
                    io=s.makefile("rwb",buffering=0)
                    def commande(c):
                        io.write((c+"\n").encode())
                        rep=io.readline().decode().strip()
                        require(re.fullmatch(r"OK(?: 0x[0-9a-fA-F]+)?",rep),"Réponse QTest")
                        return int(rep[3:],16) if len(rep)>2 else None
                    def pci(off):
                        commande(f"outl 0xcf8 {0x80000000|off:#x}")
                        return commande("inl 0xcfc")
                    require(pci(0)==0x29c08086,"Pont hôte Q35")
                    lo=pci(0x60)
                    hi=pci(0x64)
                    base=((hi<<32)|lo)&~7
                    require(base and lo&7==0 and base%(256<<20)==0,"PCIEXBAR de reset")
                    # Autorité exclusive de la machine QTest vide. Le CPU reste arrêté.
                    commande("outl 0xcf8 0x80000060")
                    commande(f"outl 0xcfc {lo|1:#x}")
                    try:
                        w,=windows(cpu_flatview(hmp(q,"info mtree -f")),"pcie-mmcfg-mmio")
                        require(w==(base,base+(256<<20)-1),"Géométrie indépendante ECAM")
                        off=base+(3<<15)
                        lire=lambda x:commande(f"readl {off+x:#x}")
                        ident=lire(0)
                        require(lire(8)>>16==0x0604 and lire(4)&4==0,"Pont vide sans BME")
                        pos=256
                        caps={}
                        while pos:
                            require(256<=pos<=4092 and pos%4==0 and pos not in caps,"Chaîne PCIe")
                            v=lire(pos)
                            require(v!=0xffffffff,"Configuration illisible")
                            caps[pos]=v
                            if v&65535==13:
                                require(pos<=4088,"ACS tronqué")
                                break
                            pos=v>>20
                        acs=None
                        if pos:
                            x=lire(pos+4)
                            acs=dict(cap=x&65535,avant=x>>16)
                            if x&31==31 and not acs["avant"]&64:
                                commande(f"writew {off+pos+6:#x} {acs['avant']|31:#x}")
                                try:
                                    acs["apres"]=lire(pos+4)>>16
                                    require(acs["apres"]==acs["avant"]|31,"Transition ACS")
                                finally:
                                    commande(f"writew {off+pos+6:#x} {acs['avant']:#x}")
                                require(lire(pos+4)==x,"Restauration ACS QTest")
                        preuve=dict(pont=hex(ident),capacites=caps,acs=acs,cpu_demarre=False,
                                    enfant=False,disque=False,version=q.call("query-version"))
                    finally:
                        commande("outl 0xcf8 0x80000060")
                        commande(f"outl 0xcfc {lo:#x}")
                        require(pci(0x60)==lo and pci(0x64)==hi,"Restauration PCIEXBAR QTest")
                    io.close()
            finally:
                vm.terminate()
                vm.wait(timeout=10)
    with (root/"acs-q35.json").open("x") as f:
        json.dump(dict(preuve,verrou_libere="liberation" in verrou),f,indent=2)


if __name__=="__main__":
    root=Path(sys.argv[1]).resolve(strict=True)
    require(root==NOVA.parent.parent/"OS-build/vtd-mmio-physique","Répertoire privé de campagne")
    observer(root)
