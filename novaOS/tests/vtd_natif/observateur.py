"""Observateur indépendant du noyau, PCI et DRHD connus du banc Q35 isolé."""
from contextlib import chdir
from pathlib import Path
import re
import struct
import subprocess
from threading import Event, Thread

def exiger(condition, message):
    if not condition:
        raise ValueError(message)

def stats(q):
    lignes=q.call("query-blockstats")
    ligne, = [l["stats"] for l in lignes if l.get("device")=="interne"]
    return {k:ligne[k] for k in ("rd_bytes","wr_bytes","rd_operations","wr_operations","flush_operations")}

def registre(q,offset,taille):
    return lecture(q,0xfed90000+offset,taille)

def etat_drhd(q):
    etat = {k:registre(q, o, n) for k, o, n in (
        ("VER",0,4), ("CAP",8,8), ("ECAP",16,8), ("GSTS",0x1c,4), ("FSTS",0x34,4))}
    for k, off, applicable in (("RT",0x20,True), ("IQ",0x90,etat["ECAP"] & 2),
                               ("IR",0xb8,etat["ECAP"] & 8)):
        etat[k] = int(bool(registre(q, off, 8) >> 12)) if applicable else 2
    return etat

def remise_nic(q, run):
    bus, = q.call("query-pci")
    commandes = {}
    for dev in bus["devices"]:
        rid = dev["slot"] * 8 + dev["function"]
        commandes[f"{rid:04x}"] = lecture(q, 0xe0000004 + (rid << 12), 4) & 65535
    traces = (run / "qemu.log").read_bytes().splitlines()
    transactions = sum(l.startswith((b"e1000e_tx_descr ", b"e1000e_rx_descr ")) for l in traces)
    return dict(commandes=commandes, gsts=registre(q, 0x1c, 4), rtaddr=registre(q, 0x20, 8),
                descripteurs=transactions)

def lecture(q,adresse,taille):
    sortie=q.call("human-monitor-command", **{"command-line":
        f"xp /1{'g' if taille==8 else 'w'}x {adresse:#x}"})
    m=re.fullmatch(r"\s*[0-9a-fA-F]+:\s*0x([0-9a-fA-F]+)\s*",sortie)
    exiger(m,"Format de lecture physique du remappeur")
    return int(m[1],16)

def controleur_protege(q,mode,bars):
    if mode == "sata":
        base = bars["fa/5"][1]
        pi = lecture(q,base+0x0c,4)
        exiger(pi == 63, "Ports AHCI Q35")
        # Registres ordinaires. Aucune lecture des FIFO de données ou de statut héritées.
        champs = ((0,8), (8,8), (0x18,4), (0x34,4), (0x38,4))
        return {"pi":pi, "commande_pci":lecture(q,0xe00fa004,4)&65535,
                "ports":[[lecture(q,base+0x100+0x80*p+off,n) for off,n in champs]
                         for p in range(6)]}
    base=bars["30/0"][1]
    if mode=="nvme":
        registres=((0x14,4),(0x1c,4),(0x24,4),(0x28,8),(0x30,8))
    else:
        op=lecture(q,base,4)&255
        exiger(32<=op<256,"CAPLENGTH xHCI")
        # USBCMD, CRCR, DCBAAP et CONFIG. Les compteurs temporels sont exclus.
        registres=((op,4),(op+0x18,8),(op+0x30,8),(op+0x38,4))
    return {hex(off):lecture(q,base+off,n) for off,n in registres} | {
        "commande_pci":lecture(q,0xe0030004,4)&65535}

def page_physique(q,run,pa):
    exiger(pa%4096==0 and 0<pa<(384<<20),"Lecture en dehors de la RAM du banc")
    trace=run/"page-observee.tmp"
    exiger(not trace.exists(),"Tampon observateur occupé")
    try:
        q.call("pmemsave",val=pa,size=4096,filename=str(trace))
        return struct.unpack("<512Q",trace.read_bytes())
    finally:
        trace.unlink(missing_ok=True)

def niv(q,run,*,feuilles=(3,3,1,2),route=True):
    """Toutes les pages de la hiérarchie sont lues en mémoire physique."""
    vus=set()
    def page(pa):
        exiger(pa%4096==0 and 0<pa<(384<<20) and pa not in vus,"Table absente, cyclique ou aliasée")
        vus.add(pa)
        return page_physique(q,run,pa)
    def suit(val,flags):
        exiger(val&4095==flags,"Permissions de structure")
        return val & ~4095
    gsts=registre(q,0x1c,4)
    exiger(gsts==0xc7000000, "Etat de traduction/remappage")
    racine=registre(q,0x20,8)
    root=page(racine)
    exiger(all(x==0 for x in root[1:]),"Autre bus ouvert")
    ctx=page(suit(root[0],1))
    irta=registre(q,0xb8,8)
    exiger(irta&0x7ff==7,"Taille IRTA")
    ir=page(irta&~4095)
    nonvides=lambda mots: {i:v for i,v in enumerate(mots) if v}
    rid=0x38
    exiger(nonvides(ir)==({10:0x560001,11:0x40000|rid} if route else {}),"Source, destination ou vecteur")
    iqh=registre(q,0x80,8)
    qi=registre(q,0x90,8)
    exiger(iqh==registre(q,0x88,8) and 0<iqh<4096 and iqh%16==0,"File non achevée")
    file=page_physique(q,run,qi)
    exiger(qi not in vus and not any(file[iqh//8:]),"File aliasée ou entrées imprévues")
    attendue = 1
    statut = None
    commandes = []
    lots = []
    for i in range(0,iqh//8,2):
        lo,hi=file[i:i+2]
        if lo&15 == 5:
            exiger(lo==(attendue<<32)|0x65 and (statut is None or statut==hi),
                   "Séquence, indicateurs ou adresse du WAIT")
            statut=hi
            attendue+=1
            lots.append(commandes)
            commandes=[]
        else:
            exiger(hi==0,"Descripteur d'invalidation inattendu")
            commandes.append(hex(lo))
    exiger(not commandes and statut is not None and statut not in vus|{qi}, "Mot WAIT absent ou partagé")
    mot=page_physique(q,run,statut)
    exiger(mot[0]==attendue-1 and not any(mot[1:]), "Statut matériel du dernier WAIT")
    etat=dict(racine=racine,gsts=gsts,routes=int(route),eim=bool(irta&2048),iqh=iqh,
              fsts=registre(q,0x34,4),lots_qi=lots,wait=mot[0])
    if not feuilles:
        exiger(not any(ctx),"Contexte résiduel")
        return dict(**etat,contextes=0,tables_lues=len(vus))
    exiger(set(nonvides(ctx))=={rid*2,rid*2+1} and ctx[rid*2+1]==0x102,"RID/DID ou domaine voisin")
    service=vus.copy()
    pa=suit(ctx[rid*2],1)
    for _ in range(3):
        niveau=page(pa)
        exiger(not any(niveau[1:]),"Traduction supplémentaire")
        pa=suit(niveau[0],3)
    ptes=nonvides(page(pa))
    exiger({i:p&4095 for i,p in ptes.items()}==dict(enumerate(feuilles,1)),"Feuilles ou droits DMA")
    cadres={p&~4095 for p in ptes.values()}
    exiger(len(cadres)==len(feuilles) and not (cadres | (vus-service)).intersection({qi,statut}) and
           not cadres.intersection(vus) and all(0<p<(384<<20) for p in cadres),
           "Aliasing des cadres DMA ou du service")
    return dict(**etat,contexte=rid,did=1,feuilles=list(feuilles),tables_domaine=sorted(vus-service),
                cadres_ethernet=sorted(cadres),vecteur=0x56 if route else None,sid=rid,tables_lues=len(vus))

def pci_ethernet(q):
    bus,=q.call("query-pci")
    nic,=[d for d in bus["devices"] if d["qdev_id"]=="ethernet"]
    exiger((nic["bus"],nic["slot"],nic["function"])==(0,7,0),"BDF de l'observateur")
    def mem(d):
        return {r["bar"]:(r["address"],r["size"]) for r in d["regions"]
                if r["type"]=="memory" and r["address"]>0}
    regions=mem(nic)
    autres=[plage for d in bus["devices"] if d!=nic for plage in mem(d).values()]
    for i,taille in ((0,0x20000),(3,0x4000)):
        base,n=regions[i]
        exiger(n==taille and base%n==0 and all(base+n<=a or a+s<=base for a,s in autres),
               "BAR Ethernet chevauchante")
    return {f"{d['slot']*8+d['function']:02x}/{r['bar']}":
            [int(r["type"]=="io"), r["address"], r["size"]]
            for d in bus["devices"] for r in d["regions"]
            if 0<=r["bar"]<6 and r["address"]>0}

def etat_msix(q, bars):
    # Le banc Q35 vérifie le RID 38h et les BAR avec query-pci.
    # Relire la capacité dans son ECAM avant toute lecture du BAR MSI-X.
    io, base, n = bars["38/3"]
    cfg = 0xe0038000
    exiger(not io and n == 0x4000 and lecture(q, cfg, 4) == 0x10d38086
           and lecture(q, cfg+4, 4) & 6 == 2, "NIC MSI-X terminale")
    pos = lecture(q, cfg+0x34, 4) & 255
    vus = set()
    while pos:
        exiger(64 <= pos <= 252 and pos % 4 == 0 and pos not in vus, "Liste PCI MSI-X")
        vus.add(pos)
        cap = lecture(q, cfg+pos, 4)
        if cap & 255 == 0x11:
            exiger(pos <= 244 and (cap >> 16) & 2047 == 4, "Taille MSI-X 82574L")
            table, pba = [lecture(q, cfg+pos+i, 4) for i in (4, 8)]
            exiger((table & 7) == (pba & 7) == 3 and table-3+80 <= pba-3
                   and pba-3+8 <= n, "Localisation table/PBA")
            return dict(controle=cap >> 16, pba=lecture(q, base+pba-3, 8),
                        masques=[lecture(q, base+table-3+16*i+12, 4) & 1 for i in range(5)])
        pos = (cap >> 8) & 255
    raise ValueError("Capacité MSI-X absente")


def suivre(q,debug,elf,run,pair,journal,mode):
    nm=subprocess.check_output(["/opt/homebrew/opt/llvm/bin/llvm-nm","--defined-only",elf],text=True)
    noms=["nova_start","nova_vtd_racine_observable","nova_vtd_reemploi_observable","nova_vtd_arret_observable"]
    if mode in ("icmp","udp4","suite"):
        noms.append("nova_vtd_bme_ferme_observable")
    def symbole(nom):
        ligne,=[l for l in nm.splitlines() if l.endswith(" "+nom)]
        return int(ligne.split()[0],16)
    adrs={symbole(n):n for n in noms}
    ancienne = None
    if mode == "udp4":
        # Point avant la première écriture de reprise, sans adresse de code fixe.
        symboles = subprocess.check_output(["/opt/homebrew/opt/llvm/bin/llvm-nm","-C","--defined-only",elf],text=True)
        entree, = [int(l.split()[0],16) for l in symboles.splitlines()
                   if " t novaos_vtd_multi::reprise_native::reprendre::<" in l]
        adrs[entree]="dormante"
    arret=Event()
    erreurs=[]
    debug_actif=[]
    position=0
    def ecouter():
        nonlocal position
        try:
            while not arret.wait(.001):
                pair.avancer()
                if mode=="suite" and debug_actif:
                    with (run/"serie.log").open("rb") as f:
                        f.seek(position)
                        lignes=f.readlines()
                        for ligne in lignes:
                            if not ligne.endswith(b"\n"): break
                            position+=len(ligne)
                            if ligne.startswith(b"PROC pid=") and b"sortie=" in ligne and not ligne.rstrip().endswith(b"sortie=0"):
                                raise ValueError("Processus du banc en échec " + ligne.decode().strip())
        except Exception as e:
            erreurs.append(e)
            if debug_actif:
                import socket
                debug_actif[0].shutdown(socket.SHUT_RDWR)
    t=Thread(target=ecouter)
    t.start()
    try:
        with chdir(run):
            d=debug()
        try:
            if mode=="suite":
                d.sock.settimeout(290)
                debug_actif.append(d.sock)
            for a in adrs:d.watch(a)
            for _ in adrs:
                d.resume()
                pc=d.pc()
                nom=adrs[pc]
                d.remove(pc)
                if nom=="nova_start":
                    journal["compteurs_entree"]=stats(q)
                    journal["bars"]=pci_ethernet(q)
                    if mode in ("icmp","udp4","suite"):
                        journal["avant_fermeture"] = remise_nic(q, run)
                    if mode in ("xhci","nvme","sata"):
                        journal["controleur_entree"]=controleur_protege(q,mode,journal["bars"])
                        journal["commandes_entree"] = remise_nic(q, run)["commandes"]
                elif nom=="nova_vtd_bme_ferme_observable":
                    journal["apres_fermeture"] = remise_nic(q, run)
                    journal["froids"] = etat_drhd(q)
                elif nom=="dormante":
                    v=etat_drhd(q)
                    ancienne=registre(q,0x20,8)
                    exiger(v["GSTS"]==1<<30 and not v["FSTS"] and ancienne and not ancienne%4096
                           and v["IQ"]==v["IR"]==0,"Témoin dormant")
                    journal["dormante"]=v
                elif nom=="nova_vtd_racine_observable":
                    if mode=="udp4":
                        nouvelle=registre(q,0x20,8)
                        exiger(ancienne and nouvelle and not nouvelle%4096 and ancienne!=nouvelle,"Bascule de racine")
                        journal["racines_distinctes"]=True
                    journal["tables_avant"]=niv(q,run)
                    if mode in ("icmp","udp4","suite"):
                        journal["propres"] = etat_drhd(q)
                        journal["mac_status_qmp"]=lecture(q,journal["bars"]["38/0"][1]+8,4)
                elif nom=="nova_vtd_reemploi_observable":
                    etat=journal["tables_avant"]
                    exiger(niv(q,run,feuilles=(),route=False)["fsts"]==0,"Réemploi avant retrait")
                    marques=set()
                    for pa in etat["tables_domaine"]+etat["cadres_ethernet"]:
                        page=page_physique(q,run,pa)
                        exiger(not any(page[1:]),"Données anciennes après réallocation")
                        marques.add(page[0])
                    exiger(marques==set(range(0x4e56544400000000,0x4e56544400000008)),
                           "Les huit cadres restitués ne portent pas les huit nouvelles allocations")
                    journal["reemploi_cpu"]=len(marques)
                else:
                    journal["compteurs_fin"]=stats(q)
                    if mode == "msix":
                        journal["msix_fin"] = etat_msix(q, journal["bars"])
                    if mode not in ("sans-unite","sata","nvme","xhci"):
                        feuilles={"dmafaute":(1,2),"delai":(3,3,1,2),"piloteperdu":(3,3,1,2),
                                  "irqinattendue":(3,3,1,2)}.get(mode,())
                        journal["tables_apres"]=niv(q,run,feuilles=feuilles,route=False)
                    elif mode!="sans-unite":
                        exiger(registre(q,0x1c,4)==0 and registre(q,0x20,8)==0,"DRHD activée malgré le refus")
                    if mode in ("xhci","nvme","sata"):
                        journal["controleur_fin"]=controleur_protege(q,mode,journal["bars"])
                        journal["commandes_fin"] = remise_nic(q, run)["commandes"]
                        exiger(journal["controleur_entree"]==journal["controleur_fin"],"Contrôleur protégé modifié")
                        exiger(journal["commandes_entree"]==journal["commandes_fin"],"Commande PCI différente après refus")
                    if mode=="dmafaute":
                        cap=registre(q,8,8)
                        idx=(registre(q,0x34,4)>>8)&255
                        off=((cap>>24)&1023)*16+idx*16
                        exiger(idx<=((cap>>40)&255) and off<=4080,"FRCD hors unité")
                        bas,haut=registre(q,off,8),registre(q,off+8,8)
                        journal["faute"]=dict(iova=bas&~4095,sid=haut&65535,cause=(haut>>32)&255,
                                              valide=bool(haut>>63))
                        exiger(journal["faute"]==dict(iova=0x5000,sid=0x38,cause=6,valide=True),"Attribution FRCD")
                    break
            exiger("compteurs_entree" in journal and journal.get("compteurs_fin")==journal["compteurs_entree"],"E/S sur le support protégé")
        finally:
            debug_actif.clear()
            d.sock.close()
    finally:
        arret.set()
        t.join()
        if erreurs:raise erreurs[0]
