"""Relecture hors VM du candidat PCI, de son témoin MMIO et des deux sessions Ethernet."""
import argparse
import json
from pathlib import Path
import re
import subprocess
from zipfile import Path as ZipPath, ZipFile

from archives import FICHIERS, json_bytes, trace_publique
from archives_console import ajouter
from archives_mmio import OCTETS, digest, verifier_console, verifier_netctl, verifier_registres
from archives_multi import PASSIF_FICHIERS, chaine, verifier_banque, verifier_passif
from qualifier import exiger, verifier

BASE = "6c0fbaf5793ee3d49555a602ca771949bd02d868"
PROFILS = {"mono": 1, "quad": 4, "discontinu": 6, "nouveau-irq0": 8, "efi-inactif": 1}
ACTIFS = ("portnormalisation", "nshnormalisation")


def essais():
    for cas, cpu in PROFILS.items():
        yield "final", cas, cpu
    yield "temoin", "quad", 4


def creer(b, archive):
    images = {}
    for nom in ("final", "temoin", "reproduction"):
        p = b / (nom+".img")
        exiger(p.stat().st_size == OCTETS, "Capacité")
        images[nom] = digest(p)
    stage = {p.name: digest(p) for p in (b/"final/stage").iterdir() if p.is_file()}
    exiger(all(digest(b/"reproduction/stage"/n) == sha for n,sha in stage.items()), "Reconstruction")
    info = dict(base=BASE, capacite=OCTETS, images=images, stage=stage, compact=digest(b/"compact.img"),
                arm=digest(b/"cargo-arm/aarch64-unknown-none-softfloat/release/novaos"),
                qemu=subprocess.check_output(["qemu-system-x86_64","--version"],text=True).splitlines()[0],
                rustc=subprocess.check_output(["rustup","run","stable","rustc","--version"],text=True).strip())
    with ZipFile(archive,"x") as z:
        ajouter(z,"construction.json",json_bytes(info))
        for nom in ("retrait.json","mcfg.json","flatview.json","acs-q35.json","abi.txt","hotes.txt","sanitise.txt"):
            ajouter(z,nom,(b/nom).read_bytes())
        for cpu in ("arm64","x86_64"):
            for prefixe in ("differentiel-"+cpu+"-ancien","differentiel-"+cpu+"-nouveau",
                            "projection-"+cpu,"mmio-"+cpu,"remise-"+cpu,"rendu-"+cpu):
                lignes=(b/(prefixe+".txt")).read_text().splitlines()
                ajouter(z,"hotes/"+prefixe+".txt",("\n".join(l for l in lignes if "/Users/" not in l)+"\n").encode())
            ajouter(z,"hotes/projection-"+cpu+".bin",(b/("projection-"+cpu+".bin")).read_bytes())
        for typ,cas,_ in essais():
            nom=f"mmio-{typ}-{cas}-livraison"
            run=b/"inactif"/nom
            for f in PASSIF_FICHIERS:
                p=run.with_name(nom+"-controle.json") if f=="controle.json" else run/f
                ajouter(z,nom+"/"+f,p.read_bytes())
            ram, = [l for l in (run/"serie.log").read_text().splitlines() if l.startswith("Console RAM UTF-8 ")]
            ajouter(z,nom+"/ram.txt",ram.encode())
        for nom in ACTIFS:
            for f in (*FICHIERS, "netctl.json"):
                raw=(b/nom/f).read_bytes()
                ajouter(z,nom+"/"+f,trace_publique(raw) if f=="qemu.log" else raw)
            if nom.startswith("nsh"):
                raw=(b/nom/"serie.log").read_bytes()
                # Le dialogue série est le témoin distinct de la présence du shell.
                ajouter(z,nom+"/serie.log",raw)


def relire(archive,police):
    with ZipFile(archive) as z:
        exiger(z.testzip() is None and len(z.namelist())==len(set(z.namelist())), "CRC ou doublon")
        doc=lambda nom: json.loads(z.read(nom))
        info=doc("construction.json")
        exiger(info["base"]==BASE and info["capacite"]==OCTETS and
               info["images"]["final"]==info["images"]["reproduction"]!=info["images"]["temoin"], "Images")
        retrait=doc("retrait.json")
        ouvertures=chaine(retrait)
        flat=doc("flatview.json")
        exiger(not flat["cpu_demarre"] and flat["verrou_libere"], "FlatView indépendante")
        acs=doc("acs-q35.json")
        exiger(acs["acs"]==dict(cap=95,avant=0,apres=31) and acs["verrou_libere"]
               and not (acs["cpu_demarre"] or acs["enfant"] or acs["disque"]), "Pont ACS isolé")
        hotes = z.read("hotes.txt").decode().splitlines()
        exiger("test_ressources_efi : exit 0" in z.read("sanitise.txt").decode(), "Sanitizers ARM64")
        for cpu in ("arm64","x86_64"):
            exiger(f"{cpu} 8 scénarios GOP/EDID OK" in hotes and
                   f"{cpu} ressources EFI, BAR mixtes et refus OK" in hotes, "Essais natifs EFI")
            for suite, attendus in (("mmio", 8), ("remise", 8), ("rendu", 1)):
                resultat = z.read(f"hotes/{suite}-{cpu}.txt").decode()
                exiger(f"test result: ok. {attendus} passed; 0 failed;" in resultat,
                       f"Résultat de {suite} sur {cpu}")
            for nom,avant,apres in (("BAR_GPU_fin_UEFI","refuse","accepte"),
                                    ("BAR_GPU_masque_EDK","accepte","accepte"),
                                    ("fenetre_allocation_bornee","refuse","accepte"),
                                    ("BAR_GPU_contradiction","refuse","refuse"),
                                    ("fenetre_fixe_contradictoire","refuse","refuse")):
                for v,decision in (("ancien",avant),("nouveau",apres)):
                    texte=z.read(f"hotes/differentiel-{cpu}-{v}.txt").decode()
                    exiger(re.search(rf"^{nom} {decision} repetitions=10000 pic_pool=\d+ duree_ns=[1-9]\d*$",texte,re.M),
                           "Décision ou mesure manquante")
            exiger(z.read(f"hotes/projection-{cpu}.bin")==bytes.fromhex("00802100000000000010000000000000")
                   and b"DMAR seule refusee" in z.read(f"hotes/projection-{cpu}.txt"), "Projection C/Rust")
        mesures={}
        for typ,cas,cpu in essais():
            nom=f"mmio-{typ}-{cas}-livraison"
            run=ZipPath(z,nom+"/")
            c=doc(nom+"/controle.json")
            verifier_banque(nom,c["banque"],retrait,ouvertures)
            exiger("liberation" in c["verrou"] and retrait["archive_originale"] in c["originaux"], "Original ou verrou")
            pixels=verifier_passif(run,cas,police,image=info["images"][typ],vcpu=cpu)
            r=doc(nom+"/resultat.json")
            journal=r["journal"]
            exiger(any(l.startswith("A8 Ressources EFI complet (0)") for l in journal) and
                   any("imbriquees true" in l for l in journal), "Inventaire réel")
            capture,=[int(m[1]) for l in journal if (m:=re.search(r"capture \d+ ticks en (\d+) us",l))]
            ram=z.read(nom+"/ram.txt").decode()
            exiger(re.fullmatch(r"Console RAM UTF-8 \d+/\d+ octets",ram), "Journal RAM")
            if cas!="efi-inactif":
                verifier_registres(r,typ=="temoin",flat["fenetre"])
            mesures[nom]=dict(pixels=pixels,capture_us=capture,ram=ram)
        for nom in ACTIFS:
            c=doc(nom+"/controle.json")
            exiger(c["verrou_libere"],"Verrou Ethernet")
            verifier_banque(nom,c["ovmf"],retrait,ouvertures)
            probe=doc(nom+"/netctl.json")
            verifier_netctl(c,probe,z.read(nom+"/ethernet.pcap"))
            mesures[nom]=verifier(ZipPath(z,nom+"/"))
            if nom.startswith("nsh"):
                o=c["ovmf"]["nsh"]
                exiger(o["configuration_refusee"] and o["commandes"]==[
                    "netctl port","netctl address set 192.0.2.4/29","netctl port","exit"], "Dialogue nsh")
                verifier_console(z.read(nom+"/serie.log"),o["sortie"])
        return dict(image=info["images"]["final"],ouvertures=len(ouvertures),resultats=mesures)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("police",type=Path)
    cli.add_argument("--depuis",type=Path)
    a=cli.parse_args()
    if a.depuis:
        creer(a.depuis,a.archive)
    print(json.dumps(relire(a.archive,a.police),ensure_ascii=False,indent=2))
