"""Confronte les observations du diagnostic passif aux lectures ECAM de QEMU."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"boot/preparation-a8"))
import confinement
import regression
from sonde import _register, devices
from support_a8 import require


def observer(q, debut, lignes):
    bilan=confinement.observer(q,debut,lignes)
    ecam,=debut["ecam"]
    observations=[]
    for f in devices(q.call("query-pci")):
        classe=f["class_info"]["class"]
        role=("pont" if classe==0x0604 else "USB" if classe==0x0c03 else
              "reseau" if classe>>8==2 else "stockage" if classe>>8==1 else None)
        if role is None:continue
        rid=f["bus"]<<8|f["slot"]<<3|f["function"]
        def lire(o,n):
            return _register(q,ecam,(rid<<12)+o,n)
        tag=f"A8 Heritage {role} 0000:{rid:04x} "
        ligne,=[l for l in lignes if l.startswith(tag)]
        bme=(lire(4,2)>>2)&1
        pos=lire(0x34,1) if lire(6,2)&16 else 0
        vus=set()
        pcie=None
        while pos:
            require(pos not in vus and pos>=64 and pos%4==0,"Liste PCI du témoin")
            vus.add(pos)
            if lire(pos,1)==16:pcie=(lire(pos+2,2)>>4)&15
            pos=lire(pos+1,1)
        if pcie is None:
            require(ligne==tag+f"BME {bme} PCIe non declare","PCI conventionnel")
        else:
            pos=256
            acs=None
            presents=actifs=0
            accessible=True
            while pos:
                tete=lire(pos,4)
                if tete==0xffffffff:
                    accessible=False
                    break
                if not tete:break
                ident=tete&65535
                if ident==13:acs=(lire(pos+4,2),lire(pos+6,2))
                if ident in (15,19,27):
                    bit={15:1,19:2,27:4}[ident]
                    presents|=bit
                    off,masque={15:(6,0x8000),19:(4,1),27:(6,1)}[ident]
                    if lire(pos+off,2)&masque:actifs|=bit
                suivant=tete>>20
                require(not suivant or pos+4<=suivant<=4092 and suivant%4==0,"Liste PCIe du témoin")
                pos=suivant
            if accessible:
                mesure="absent" if acs is None else f"{acs[0]:04x}/{acs[1]:04x}"
                require(ligne==tag+f"BME {bme} PCIe {pcie:x} ACS {mesure}","Capacités PCIe du rapport")
                if role in ("pont","reseau") or presents:
                    require(f"A8 RID {rid:04x} ATS PRI PASID cap/actif {presents:x}/{actifs:x} (bits 1/2/4)" in lignes,
                            "Caches de périphérique du rapport")
            else:require(ligne==tag+"PCIe indetermine","Espace PCIe illisible")
        observations.append(ligne)
    require(len(observations)==sum(l.startswith("A8 Heritage ") for l in lignes)
            and "A8 Remise absente : alias, PHY et DMA en vol non prouves" in lignes,
            "Attribution des observations passives")
    bilan["observations_pcie"]=observations
    return bilan


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("racine",type=Path)
    cli.add_argument("cas",choices=("mono","discontinu","nouveau-irq0","efi-inactif"))
    cli.add_argument("empreinte")
    cli.add_argument("--essai", help="Nom distinct pour une reprise de la qualification")
    args=cli.parse_args()
    root=args.racine.resolve(strict=True)
    require(root == Path(__file__).resolve().parents[4] / "OS-build/vtd-multidomaines-physiques",
            "Racine de campagne")
    essai=args.essai or "passif-"+args.cas
    require(essai.startswith("passif-"+args.cas),"Identité du cas passif")
    regression.mesurer(root,args.cas,essai,image_inactive=args.empreinte,observation=observer)
