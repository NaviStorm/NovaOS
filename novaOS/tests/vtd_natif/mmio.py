"""Lecture Q35 et contrôle de la copie inactive 5M suivant AGENTS.md."""
import argparse
from hashlib import sha256
import json
import os
import re
from pathlib import Path
import struct
import subprocess
import sys
import time

from passif import observer, regression
from port_qemu import qualification
from banc_a8 import NOVA
from regression import live
from sonde import cpu_flatview, hmp, windows, _register
from developpement import OFF, FW_SHA, originaux, h
from politique_ovmf import PROFILS
from support_a8 import require


def aperture(q):
    tree=cpu_flatview(hmp(q, "info mtree -f"))
    ((first,last),)=windows(tree,"intel_iommu")
    require(first>0 and first%4096==0 and 0xc0<=last-first+1<=4096, "Géométrie Q35")
    # Vérifier la page CPU complète, y compris les octets non décodés en fin de page.
    occupants=[]
    for line in tree.splitlines():
        m=re.match(r"^\s*([0-9a-f]+)-([0-9a-f]+) \(prio ",line)
        if m and int(m[1],16)<first+4096 and first<=int(m[2],16):
            occupants.append(line.strip())
    require(len(occupants)==1 and occupants[0].endswith(": intel_iommu"),"Autre décodeur dans la page")
    return struct.pack("<QQ", first, last-first+1)


def mesurer_plateforme(root):
    verrou = {}
    cmd = ["qemu-system-x86_64", "-machine", "q35,accel=tcg,kernel-irqchip=split",
           "-nodefaults", "-nic", "none", "-display", "none", "-S", "-qmp", "stdio",
           "-device", "intel-iommu,intremap=on"]
    with qualification(root.parent.parent/"OS-worktrees", verrou, action="Mesure de provenance MMIO Q35"):
        with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, bufsize=0) as p:
            try:
                q=live.Qmp(p)
                require(not q.call("query-status")["running"], "CPU en marche")
                data=aperture(q)
            finally:
                p.terminate()
                p.wait(timeout=10)
    with (root/"aperture-q35.bin").open("xb") as f:
        f.write(data)
    regression.sauver(root/"flatview.json", dict(commande=cmd, fenetre=struct.unpack("<QQ",data),
                      cpu_demarre=False, verrou_libere="liberation" in verrou))


def accord(root, profil, **entrees):
    # Application de la décision permanente uniquement à l'inactif et à cette campagne.
    dossier=root/"accords"
    dossier.mkdir(mode=0o700,exist_ok=True)
    os.environ["NOVAOS_ACCORD_OVMF"]=str(dossier)
    demande=dict(version=1, profil=profil, destination=str(root/"inactif/admission.fd"),
                 entrees=entrees, variables=list(PROFILS[profil]))
    ident=sha256(json.dumps(demande,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    with (dossier/(ident+".json")).open("x") as f:
        os.chmod(f.name,0o600)
        json.dump(dict(demande,expire_unix=int(time.time())+600),f)


def campagne(root, operation, cas, serie, video=False, mode_video=None, controleur_video="VGA", collecte_qr=False, deux_racines=False, fixtures_collecte=False, supports=(), collecte_longue=False):
    bank=root/"inactif/admission.fd"
    if operation=="flatview":
        return mesurer_plateforme(root)
    if operation=="retirer":
        return subprocess.run([sys.executable,"-B",Path(__file__).with_name("banc.py"),root,"cloture","retirer"], check=True)
    if operation in ("port", "nsh"):
        run=root/(operation+(serie or ""))
        # Le banc historique charge plusieurs modules également nommés banc.
        commande=[sys.executable,"-B",Path(__file__).with_name("banc.py"),root,run.name]
        subprocess.run(commande+["image","--profil","icmp"],check=True)
        ident=json.loads((run/"entrees.json").read_bytes())
        accord(root,"initialisation-ovmf-a8",fichier=live.digest(bank),firmware=FW_SHA,
               image=ident["image"],essai=str(run))
        options=["--terminal"] if operation=="nsh" else []
        subprocess.run(commande+["vm","--profil","icmp"]+options,check=True)
        o=json.loads((run/"controle.json").read_bytes())["ovmf"]
        mac=o["mac_status_qmp"]
        require(mac&2 and ((mac>>6)&3)<3, "Lien 82574L non résolu")
        mbps=(10,100,1000)[(mac>>6)&3]
        duplex="full-duplex" if mac&1 else "half-duplex"
        serie=(run/"serie.log").read_text(errors="replace")
        sorties=[bytes.fromhex(m).decode() for m in re.findall(r"^DEBUG pid=\d+ ([0-9a-f]+)$",serie,re.M)]
        attendus=[f"net1 {s} {mbps} Mb/s {duplex} | RX 1 TX 1\n" for s in ("lien à l’ouverture","link at open")]
        require(sorties==attendus and len(o["pair"])==2,"Sorties netctl, état MAC ou trames divergents")
        regression.sauver(run/"netctl.json",dict(sorties=sorties,mac_status_qmp=mac,
                           rx=len(o["pair"])//2,tx=len(o["pair"])//2))
        return
    temoin=operation=="temoin"
    nom="temoin" if temoin else "fixtures" if fixtures_collecte else "final"
    image=root/(nom+".img")
    stage=root/nom/"stage"
    if mode_video:
        from modes_console import construire_mode
        w,h=mode_video
        require(video and cas=="mono" and operation=="candidat","Profil vidéo de laboratoire")
        construire_mode(root,w,h)
        stage=root/"modes"/f"{w}x{h}"
        image=stage.with_suffix(".img")
    digest=regression.verifier(image,stage)
    if operation=="copie":
        verrou={}
        with qualification(root.parent.parent/"OS-worktrees",verrou,action="Création unique du magasin 5M"):
            require(not (root/"retrait.json").exists(), "Campagne déjà retirée")
            accord(root,"copie-execution-a8",magasin=OFF,firmware=FW_SHA,image=digest)
            regression.preparer(root,"inactif",image_inactive=digest)
        return
    essai="mmio-"+nom+"-"+cas+("-"+serie if serie else "")
    accord(root,"initialisation-ovmf-a8",fichier=live.digest(bank),firmware=FW_SHA,
           image=digest,essai=str(bank.parent/essai))
    def verifier_supports(q):
        if not supports: return
        lecteurs={b["device"]:b for b in q.call("query-block")}
        for i in (1,2):
            nom=f"media{i}"
            dev=f"/machine/peripheral/cle{i}"
            block=lecteurs[nom]
            fdsets=q.call("query-fdsets")
            port=q.call("qom-get",path=dev,property="port")
            boot=q.call("qom-get",path=dev,property="bootindex")
            require(block["inserted"]["ro"] and block["inserted"]["file"]==f"/dev/fdset/{i}"
                    and f"/cle{i}/" in block["qdev"] and str(port)==str(i)
                    and (boot==1 if i==1 else boot!=1)
                    and any(s["fdset-id"]==i and any(f.get("opaque")==nom for f in s["fds"]) for s in fdsets),
                    f"Attachement USB divergent {i} {block['qdev']} {block['inserted']['file']} port={port} boot={boot}")
    def prevol(q):
        verifier_supports(q)
        require(not q.call("query-status")["running"] and
                aperture(q)==(root/"aperture-q35.bin").read_bytes(),"Identité de la FlatView avant CPU")
    def verifier(q,debut,lignes):
        verifier_supports(q)
        resultat=observer(q,debut,lignes,remise=True)
        # Le témoin passif lit indépendamment la configuration par QMP. Comparer
        # ses résultats complets aux lignes du second lecteur natif après EBS.
        if deux_racines:
            # La seconde racine expose un pont dont la fenêtre est refusée par la
            # garde historique. Vérifier ce refus et la collecte indépendante.
            from struct import unpack_from
            brut=Path("remise-pci.bin").read_bytes()
            pos=16; racines=[]; bus=set()
            while pos<len(brut):
                typ,_,index,n,statut=unpack_from("<BBHIQ",brut,pos)
                pos+=16
                require(n<=len(brut)-pos,"TLV matériel tronqué")
                if typ==2 and not statut: racines.append(index)
                if typ==7 and n==32 and not statut: bus.add(unpack_from("<Q",brut,pos+8)[0])
                pos+=n
            require(racines==[0,1] and {0,64}<=bus,"Deux racines effectivement acquises")
            require("A8 ECAM natif indisponible : ressources PCI incompletes : ECAM interdit" in lignes
                    and any("registres non etablis : inventaire des ressources PCI incomplet" in l for l in lignes)
                    and not any(l.startswith("A8 Reservation MMIO ") for l in lignes),"Refus de mapping multi-racine")
            resultat.update(racines_observees=racines,bus_observes=sorted(bus))
            return resultat
        ecam=[]
        for ligne in resultat["observations_pcie"]:
            f=re.fullmatch(r"A8 Heritage \S+ 0000:([0-9a-f]{4}) BME [01] PCIe [0-9a-f]+ ACS (\S+)",ligne)
            if not f:
                continue
            compte=re.compile(rf"A8 RID {f[1]} ATS PRI PASID cap/actif (\w+/\w+) ")
            flags=next((m[1] for l in lignes if (m:=compte.match(l))),"0/0")
            prefixe=f"A8 ECAM {f[1]} ACS {f[2]} ATS/PRI/PASID {flags}"
            require(any(l==prefixe or l==prefixe+" | taille inconnue ailleurs" for l in lignes),
                    "ECAM natif divergent de QMP")
            ecam.append(prefixe)
        require(ecam and "A8 PCIEXBAR et MCFG concordants | ECAM CPU RO UC NX" in lignes,
                "Accès ECAM générique absent")
        resultat["ecam_natif_verifie"]=ecam
        b,n=struct.unpack("<QQ",aperture(q))
        window=(b,b+n-1)
        regs={k:_register(q,window,o,w) for k,o,w in
              (("VER",0,4),("CAP",8,8),("ECAP",16,8),("GSTS",28,4),("FSTS",52,4),("RTADDR",32,8))}
        for name,bit,off in (("IQA",2,0x90),("IRTA",8,0xb8)):
            if regs["ECAP"] & bit:
                regs[name]=_register(q,window,off,8)
        if temoin or "non etablis" not in resultat["observation_noyau"]:
            src=[l for l in lignes if l.startswith(f"A8 Reservation MMIO {b:x} ")]
            require(len(src)==1 and (not temoin or "FlatView Q35 labo" in src[0] or "PI GCD" in src[0]),
                    "Provenance du mapping invité")
            pres=lambda k: str(int(bool(regs[k] & ~4095))) if k in regs else "n/a"
            require(f"A8 Ressources programmees RT {pres('RTADDR')} IQ {pres('IQA')} IR {pres('IRTA')} | propriete inconnue" in lignes,
                    "Interprétation des pointeurs opaques")
        resultat["lectures_independantes"]=regs
        return resultat
    regression.mesurer(root,cas,essai,image_inactive=digest,observation=verifier,temoin_mmio=temoin,prevol=prevol,
                       video=video,mode_video=mode_video,controleur_video=controleur_video,collecte_qr=collecte_qr,deux_racines=deux_racines,fixtures_collecte=fixtures_collecte,supports=supports,collecte_longue=collecte_longue)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("racine",type=Path)
    cli.add_argument("operation",choices=["flatview","copie","candidat","temoin","port","nsh","retirer"])
    cli.add_argument("cas",nargs="?",default="quad",choices=["mono","duo","quad","discontinu","nouveau-irq0","efi-inactif"])
    cli.add_argument("--serie",type=lambda s: s if re.fullmatch(r"[a-z0-9]+",s) else
                     cli.error("Nom de série alphanumérique requis"))
    cli.add_argument("--video",action="store_true",help="Lire le protocole framebuffer à nova_start")
    cli.add_argument("--mode-video",nargs=2,type=int,metavar=("LARGEUR","HAUTEUR"))
    cli.add_argument("--carte-video",choices=("VGA","bochs-display"),default="VGA")
    cli.add_argument("--collecte-qr",action="store_true")
    cli.add_argument("--deux-racines",action="store_true")
    cli.add_argument("--fixtures-collecte",action="store_true")
    cli.add_argument("--collecte-longue",action="store_true",help="Peupler la deuxième racine pour dépasser trente QR")
    a=cli.parse_args()
    if a.collecte_longue and not a.deux_racines:
        cli.error("--collecte-longue exige --deux-racines")
    if a.fixtures_collecte and not (a.collecte_qr and a.video and a.operation=="candidat"):
        cli.error("Témoin artificiel réservé au banc de collecte")
    if a.deux_racines and not (a.collecte_qr and a.video and a.operation=="candidat"):
        cli.error("Deux racines réservées à la collecte optique")
    root=a.racine.resolve(strict=True)
    require(root==NOVA.parent.parent/"OS-build/vtd-mmio-physique" and root.stat().st_mode & 0o077==0,
            "Répertoire privé de campagne")
    campagne(root,a.operation,a.cas,a.serie,a.video,tuple(a.mode_video) if a.mode_video else None,a.carte_video,a.collecte_qr,a.deux_racines,a.fixtures_collecte,collecte_longue=a.collecte_longue)
