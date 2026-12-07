"""Relecture hors VM des captures, des observations QMP et des verdicts attendus."""
from hashlib import sha256
import argparse
import json
from pathlib import Path
import re
import struct


NOMINAUX_HISTORIQUES = ("msi", "msix", "x2msi", "x2msix")
NOMINAUX = (*NOMINAUX_HISTORIQUES, "icmp", "udp4","suite")
REFUS = {
    "sata": ("AHCI herite actif",),
    "xhci": ("propriete xHCI non remise",),
    "nvme": ("propriete NVMe non remise",),
    "sans-unite": ("couverture",),
    "piloteperdu": ("faute Ring 3", "masque=true IEC=true restitution=0", "retrait=false cadres=13"),
    "delai": ("op=3 resultat=Err(Quarantined)", "masque=true IEC=true restitution=0", "retrait=false cadres=13"),
    "irqinattendue": ("IRQ hors session vecteur=56 cause=LSC notifications=0", "masque=true IEC=true restitution=0", "retrait=false cadres=13"),
    "initpartielle": ("admission pilote refusee Exhausted", "retrait=false cadres=5"),
    "dmafaute": ("rid=0038 iova=5000 cause=6 quarantaine=true", "retrait=false cadres=11", "FSTS=2"),
}


def exiger(valide, message):
    if not valide:
        raise ValueError(message)


def trames(brut):
    global_pcap = struct.unpack_from("<IHHIIII", brut)
    exiger(global_pcap == (0xa1b2c3d4, 2, 4, 0, 0, 65536, 1), "En-tête PCAP Ethernet")
    off = 24
    resultat = []
    while off < len(brut):
        _, _, lus, total = struct.unpack_from("<IIII", brut, off)
        off += 16
        exiger(lus == total and 60 <= lus <= 1514 and off + lus <= len(brut), "Longueur de capture")
        resultat.append(brut[off:off+lus])
        off += lus
    return resultat


def verifier(dossier):
    d = json.loads((dossier / "controle.json").read_bytes())
    mode, o = d["profil"], d["ovmf"]
    exiger(d["essai"] == mode and mode in (*NOMINAUX, *REFUS), "Scénario inconnu")
    exiger(d["verrou_libere"] and d["sata_sha256"] == sha256(bytes(4 << 20)).hexdigest(),
           "Verrou ou témoin bloc")
    exiger(o["avant"]["bases"] == o["apres"]["bases"]
           and set(o["avant"]["bases"]) == {"PK", "KEK", "db", "dbx", "SecureBootEnable", "CustomMode"},
           "Bases UEFI")
    exiger(o["avant"]["bases"]["SecureBootEnable"]["donnees"] == sha256(b"\0").hexdigest(),
           "Secure Boot du profil")
    for instant in ("avant", "apres"):
        exiger(all({"certdb":"04000000", "VendorKeysNv":"01"}.get(k) == v
                   for k,v in o[instant]["exceptions"].items()), "Variable de confiance")
    exiger(o["compteurs_entree"] == o["compteurs_fin"], "Accès au disque protégé")
    capture = trames((dossier / "ethernet.pcap").read_bytes())
    exiger(mode=="suite" or all(len(f)==60 for f in capture), "Taille du profil historique")
    asynchrone=mode=="suite" and "liaison" in o
    if not asynchrone:
        exiger([p.hex() for p in capture] == o["pair"], "Désaccord pair/PCAP")
    if mode in ("icmp","udp4","suite"):
        if mode=="suite":
            from suite_ip import verifier_echange
        elif mode=="udp4":
            from udp4 import verifier_echange
        else:
            from icmp import verifier_echange
        if asynchrone:
            from liaison_pci import verifier_echange as relire
            from liaison_pci import LOCAL
            print(relire(capture,o))
            emis=[p for p in capture if p[6:12]==LOCAL]
            recus=trames((dossier/"livraison.pcap").read_bytes())
            exiger(recus==[p for i,p in enumerate(emis,1) if i not in o["liaison"]["pertes_tx_base_un"]],
                   "Désaccord avec la seconde capture après suppression sur la liaison")
        else:
            verifier_echange(capture)
        avant, apres = (o[k] for k in ("avant_fermeture", "apres_fermeture"))
        commandes = dict(avant["commandes"])
        exiger(commandes["0038"] & 4 and len(commandes) > 1, "BME hérité absent")
        commandes["0038"] &= ~4
        exiger(apres["commandes"] == commandes and all(
            e[k] == 0 for e in (avant, apres) for k in ("rtaddr", "gsts", "descripteurs")),
            "Fermeture BME ou confinement des voisins")
        trace = (dossier / "qemu.log").read_text().splitlines()
        exiger(all(any(l.startswith(event) for l in trace) for event in ("e1000e_tx_descr ", "e1000e_rx_descr ")),
               "Témoins de consommation des anneaux absents après remise")
        noyau = "\n".join(o["noyau"])
        for phase in ("froids", "propres"):
            obs = o[phase]
            champs = ("VER","CAP","ECAP","GSTS","FSTS","RT","IQ","IR")
            exiger(set(obs) == set(champs) and
                   "VTDM registres " + phase + " " + " ".join(f"{k}={obs[k]:x}" for k in champs)
                   in o["noyau"], "Désaccord QMP/lecteur sur les registres VT-d")
        exiger(o["froids"]["RT"] == 0 and o["propres"]["RT"] == o["propres"]["IQ"] == o["propres"]["IR"] == 1,
               "Structures VT-d du banc")
        e = re.search(r"VTDM Ethernet v1 pilote=(\d+) service=(\d+) client=(\d+)", noyau)
        exiger(e and len(set(e.groups())) == 3 and "Ethernet v1 client=Exit(0) service=Exit(0)" in noyau,
               "Trois processus et fermeture du port v1")
    elif capture:
        tx = capture[0]
        exiger(tx[:18] == bytes.fromhex("024e5600000152540012345688b5") + b"NVT1"
               and any(tx[18:34]) and tx[34:] == bytes(26), "Trame TX")
        if len(capture) == 2:
            exiger(capture[1] == tx[6:12]+tx[:6]+tx[12:14]+b"NVR1"+tx[18:], "Trame RX")
    trace = (dossier / "qemu.log").read_text().splitlines()
    routes = sum(s == "vtd_ir_remap_msi (addr 0xfee000b0, data 0x0) -> (addr 0xfee00000, data 0x4056)" for s in trace)
    serie = "\n".join(o["noyau"])
    bars = {f"{rid}/{idx}":[int(io),int(base,16),int(n)] for rid,idx,io,base,n in
            re.findall(r"^VTDM BAR rid=(\w+) index=(\d+) io=(\d) base=(\w+) octets=(\d+)$",serie,re.M)}
    if mode in ("xhci","nvme"):
        exiger(not bars and o["controleur_entree"]==o["controleur_fin"],
               "Refus préalable aux BAR ou état du contrôleur")
    else:
        exiger(bool(bars) and bars==o["bars"], "Les BAR PCI observées diffèrent de l'attribution du noyau")
    dernier = o["noyau"][-1]
    apres = o.get("tables_apres", {})
    if apres:
        globales=["0x11","0xd2","0x4"]
        ajout=["0x3800000031","0x100e2"]
        retrait=["0x3800010031","0x100e2"]
        iec=["0x500000014"]
        lots=[globales,ajout,retrait,ajout,iec,iec,retrait,retrait]
        compte=8 if mode in NOMINAUX else {"dmafaute":2,"initpartielle":3}.get(mode,6)
        exiger(apres["lots_qi"]==lots[:compte] and apres["wait"]==compte, "Ordre des invalidations au retrait")
        if "tables_avant" in o:
            exiger(o["tables_avant"]["lots_qi"]==lots[:5] and o["tables_avant"]["wait"]==5,
                   "Ordre des invalidations avant exposition")
    if mode in NOMINAUX:
        avant = o["tables_avant"]
        exiger(dernier == "VTDM terminal Ok(())" and (mode=="suite" or len(capture)==2), "Aller-retour nominal")
        exiger("op=2 resultat=Err(Denied)" in serie and "retrait=true cadres=5" in serie
               and "sortie=0" in serie and o["reemploi_cpu"] == 8, "Admis, retrait et réemploi")
        exiger(avant["feuilles"] == [3,3,1,2] and avant["racine"] == apres["racine"] and
               avant["eim"] == mode.startswith("x2") and apres["contextes"] == apres["routes"] == 0
               and apres["iqh"] > avant["iqh"] and apres["fsts"] == avant["fsts"] == 0, "Tables matérielles")
        exiger((avant["contexte"], avant["sid"], avant["did"], avant["vecteur"], avant["routes"])
               == (0x38, 0x38, 1, 0x56, 1), "Source DMA/IRQ ou destination inattendue")
        cadres = avant["tables_domaine"] + avant["cadres_ethernet"]
        exiger(len(avant["tables_domaine"]) == len(avant["cadres_ethernet"]) == 4
               and len(set(cadres)) == 8 and avant["racine"] not in cadres
               and all(0 < pa < 384 << 20 and pa % 4096 == 0 for pa in cadres),
               "Cadres du domaine non distincts ou hors RAM")
        irq = re.search(r"DD TX/RX=1/1 octets=\d+/\d+ IRQ=(\d+)", serie)
        if asynchrone:
            from liaison_pci import LOCAL, PEER
            irq = re.search(r"DD TX octets=\d+ IRQ=(\d+)",serie)
            dd = re.findall(r"DD (TX|RX) octets=(\d+) IRQ=(\d+) cause=(\w+) index=(\d+)",serie)
            numeros=[int(d[2]) for d in dd]
            exiger(len(dd)==len(capture) and numeros==sorted(numeros) and
                   0<min(numeros)<=max(numeros)<=routes, "Interruptions des deux anneaux")
            for sens,mac,cause in [("TX",LOCAL,"1"),("RX",PEER,"80")]:
                exiger([(int(n),c,int(k)) for d,n,_,c,k in dd if d==sens]==
                       [(len(f),cause,i%8) for i,f in enumerate(f for f in capture if f[6:12]==mac)],
                       "Retour indépendant du crédit "+sens)
            ids=[]
            for role in ("application SDK UDP","serveur SDK TCP"):
                pid,=re.findall(r"VTDM "+role+r" pid=(\d+)",serie)
                exiger(pid not in e.groups() and "VTDM "+role+" Exit(0)" in serie,role)
                ids.append(pid)
            exiger(len(set(ids))==2 and serie.count(f"port pid={e[1]} op=4 resultat=Ok(())")==1,
                   "Processus distincts et clôture")
        elif mode=="suite":
            dd=re.findall(r"DD TX/RX=1/1 octets=(\d+)/(\d+) IRQ=(\d+) ICR=\w+ index=(\d+)",serie)
            exiger(len(dd)*2==len(capture) and all(int(a)==len(capture[2*i]) and
                int(b)==len(capture[2*i+1]) and int(n)>0 and int(k)==i%8
                for i,(a,b,n,k) in enumerate(dd)), "Retour des descripteurs par échange")
            if "VTDM serveur SDK TCP pid=" in serie:
                from suite_ip import ETAPES
                serveur=re.search(r"serveur SDK TCP pid=(\d+)",serie)
                exiger(len(capture)==2*len(ETAPES) and serveur and serveur[1] not in e.groups()
                    and "VTDM serveur SDK TCP Exit(0)" in serie and
                    f"application SDK UDP pid={serveur[1]}\n" not in serie,"Deux applications TCP")
            app=re.search(r"application SDK UDP pid=(\d+)",serie)
            exiger(app and app[1] not in e.groups() and "VTDM application SDK UDP Exit(0)" in serie,
                   "Processus applicatif indépendant")
            exiger(sum(int(t[2]) for t in dd)<=routes and
                   serie.count(f"port pid={e[1]} op=4 resultat=Ok(())")==1,
                   "IRQ ou clôture de l'incarnation")
        evenement = "e1000e_irq_msix_notify_vec" if mode.endswith("msix") else "e1000e_irq_msi_notify"
        exiger(irq and 0 < int(irq[1]) <= routes and any(s.startswith(evenement+" ") for s in trace),
               "Interruption Ethernet non remappée")
    else:
        exiger(dernier.startswith("VTDM terminal Err(") and all(t in serie for t in REFUS[mode])
               and "reemploi_cpu" not in o, "Cause de refus ou restitution")
        n = len(capture)
        exiger((mode=="delai" and n==1) or (mode=="piloteperdu" and 0<=n<=2) or
               (mode not in ("delai","piloteperdu") and n==0), "Trafic après refus")
        if mode in ("delai","piloteperdu","irqinattendue"):
            exiger(apres["routes"]==0 and apres["feuilles"]==[3,3,1,2] and
                   apres["cadres_ethernet"]==o["tables_avant"]["cadres_ethernet"]
                   and apres["tables_domaine"]==o["tables_avant"]["tables_domaine"] and
                   apres["fsts"]==0, "Quarantaine ou purge IEC")
        if mode=="irqinattendue":
            exiger(routes>0 and any("MSI notify 0x4" in s for s in trace), "Origine de l'IRQ inattendue")
        if mode=="dmafaute":
            exiger(o["faute"]==dict(iova=0x5000,sid=0x38,cause=6,valide=True)
                   and apres["fsts"]&2 and apres["feuilles"]==[1,2] and apres["routes"]==0
                   and "vtd_dmar_fault sid 0x38 fault 6 addr 0x5000 write 0" in trace, "Faute hors domaine")
        if mode=="initpartielle":
            exiger(apres["contextes"]==apres["routes"]==0, "Publication après épuisement")
    return dict(profil=mode, trames=len(capture), remappages=routes, reemploi_cpu=o.get("reemploi_cpu",0))


if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("essais", type=Path, nargs="+")
    for essai in cli.parse_args().essais:
        print(json.dumps(verifier(essai),sort_keys=True))
