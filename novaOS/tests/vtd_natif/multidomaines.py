"""Observations Q35 de la racine, des domaines et des E/S du disque de données."""
from contextlib import chdir
from hashlib import sha256
import json
import re
import struct
import subprocess
from threading import Event, Thread

from observateur import exiger, page_physique, pci_ethernet, registre
from qualifier import trames


def compteurs(q):
    keys = ("rd_operations", "rd_bytes", "wr_operations", "wr_bytes", "flush_operations")
    return {entry["device"]: {k: entry["stats"][k] for k in keys}
            for entry in q.call("query-blockstats") if entry.get("device") in ("interne","donnees","bootdisk")}


def tables(q, run, mode, etape):
    vus=set()
    def page(pa):
        exiger(pa not in vus,"Cadre partagé par des structures indépendantes")
        vus.add(pa)
        return page_physique(q,run,pa)
    def mots(p):
        return {i:v for i,v in enumerate(p) if v}
    def adresse(v,flags):
        exiger(v&4095==flags, "Droits ou bits réservés")
        return v & ~4095
    root=registre(q,0x20,8)
    exiger(registre(q,0x1c,4)==0xc7000000,"Protection inactive")
    racine=mots(page(root))
    exiger(set(racine)=={0},"Bus non attribué")
    ctx=mots(page(adresse(racine[0],1)))
    irta=registre(q,0xb8,8)
    exiger(irta&0x7ff==7,"Taille IRTA")
    ir=mots(page(irta & ~4095))
    data=set()
    domaines={}
    for rid in (0x38,0x40):
        if 2*rid not in ctx:
            continue
        pa=adresse(ctx.pop(2*rid),1)
        high=ctx.pop(2*rid+1)
        did=high>>8
        exiger(high==(did<<8)|2 and 0<did<65536,"DID ou largeur")
        arbre=[]
        for _ in range(3):
            arbre.append(pa)
            niveau=mots(page(pa))
            exiger(set(niveau)=={0},"Traductions hors délégation")
            pa=adresse(niveau[0],3)
        arbre.append(pa)
        ptes=mots(page(pa))
        rights=([1,2] if mode=="multi-faute" else [3,3,1,2]) if rid==0x38 else [1,1,3,1,2,2]
        if etape in (10,12): rights=[1] if etape==12 and rid==0x38 else [1,2]
        premier=1 if rid==0x38 or etape in (10,12) else 16
        exiger(set(ptes)==set(range(premier,premier+len(rights))),"IOVA hors profil")
        frames=[adresse(ptes[premier+i],v) for i,v in enumerate(rights)]
        exiger(len(set(frames))==len(frames) and not data.intersection(frames),"Cadre client partagé")
        data.update(frames)
        # Octets jamais utilisés par une opération VirtIO légitime de ce témoin.
        # Contrôler les gardes des six pages pendant que QEMU est arrêté.
        if rid==0x40 and etape not in (10,12):
            for cadre,octets in zip(frames,(48,20,68,16,512,1)):
                brut=struct.pack("<512Q",*page_physique(q,run,cadre))
                exiger(not any(brut[octets:]),"Écrasement d'une garde du disque")
        domaines[str(rid)]=dict(did=did,arbre=arbre,cadres=frames,droits=rights)
    exiger(not ctx and len({d["did"] for d in domaines.values()})==len(domaines),"Contexte ou DID partagé")
    routes={}
    for index in range(256):
        if 2*index not in ir:continue
        lo,hi=ir.pop(2*index),ir.pop(2*index+1)
        rid=hi&65535
        vecteur=(lo>>16)&255
        destination=lo>>(32 if irta&2048 else 40)
        exiger(str(rid) in domaines and str(rid) not in routes and hi==0x40000|rid and
               vecteur=={0x38:0x56,0x40:0x51}[rid] and
               lo==(destination<<(32 if irta&2048 else 40))|(vecteur<<16)|1,"IRTE non attribuée")
        routes[str(rid)]=dict(index=index,vecteur=vecteur,destination=destination)
    exiger(not ir,"Descripteur IRQ orphelin")
    queue=registre(q,0x90,8)
    desc=page(queue)
    tete=registre(q,0x80,8)
    exiger(tete and tete%16==0 and tete==registre(q,0x88,8),"QI inachevée")
    lo,statut=desc[tete//8-2:tete//8]
    exiger(lo&0xffffffff==0x65 and page(statut)[0]==lo>>32,"WAIT inachevé")
    seq=0
    for i in range(0,tete//8,2):
        mot,haut=desc[i:i+2]
        if mot&15==5:
            seq+=1
            exiger(mot==(seq<<32)|0x65 and haut==statut,"WAIT étranger ou périmé")
        else:
            exiger(haut==0,"Adresse d'invalidation hors profil")
    exiger(seq==lo>>32 and not any(desc[tete//8:]), "Cycle de file non couvert par l'observateur")
    exiger(not data.intersection(vus),"Client mappé sur les structures de contrôle")
    return dict(racine=root,irta=irta,queue=queue,domaines=domaines,routes=routes,wait=lo>>32,
                descripteurs=[hex(desc[i]) for i in range(0,tete//8,2)],fsts=registre(q,0x34,4))


def suivre(q,debug,elf,run,pair,journal,mode):
    nm=subprocess.check_output(["/opt/homebrew/opt/llvm/bin/llvm-nm","--defined-only",elf],text=True)
    symbols={x.split()[-1]:int(x.split()[0],16) for x in nm.splitlines() if len(x.split())==3}
    points={symbols[k]:k for k in ("nova_start","nova_vtd_etape_commune","nova_vtd_reemploi_observable","nova_vtd_arret_observable")}
    addr=symbols["NOVA_VTD_ETAPE"]
    fin=Event()
    erreurs=[]
    def pair_loop():
        try:
            while not fin.wait(.001):pair.avancer()
        except Exception as e:erreurs.append(e)
    t=Thread(target=pair_loop)
    t.start()
    try:
        with chdir(run):d=debug()
        try:
            d.sock.settimeout(65)
            for x in points:d.watch(x)
            fermes=journal["jalons"]=[]
            for _ in range(20):
                d.resume()
                pc=d.pc()
                nom=points[pc]
                if nom=="nova_start":
                    journal["compteurs_entree"]=compteurs(q)
                    journal["bars"]=pci_ethernet(q)
                    cpus=sorted(q.call("query-cpus-fast"),key=lambda c:c["cpu-index"])
                    journal["apics"]=[q.call("qom-get",path=c["qom-path"],property="apic-id") for c in cpus]
                    journal["cpu"]=len(cpus)
                    journal["topologie"]=[[c["props"][k] for k in ("socket-id","core-id","thread-id")] for c in cpus]
                    d.remove(pc)
                elif nom=="nova_vtd_reemploi_observable":
                    exiger(fermes[-1]["etape"]==4,"Réemploi sans observation du retrait IRQ")
                    nic=fermes[-1]["tables"]["domaines"]["56"]
                    vue=tables(q,run,mode,5)
                    exiger(set(vue["domaines"])=={"64"} and vue["wait"]>fermes[-1]["tables"]["wait"],
                           "Réemploi avant WAIT de retrait")
                    marques=[]
                    for pa in nic["arbre"]+nic["cadres"]:
                        contenu=page_physique(q,run,pa)
                        exiger(not any(contenu[1:]),"Données anciennes après restitution")
                        marques.append(contenu[0])
                    exiger(set(marques)==set(range(0x4e56544400000000,0x4e56544400000008)),
                           "Les pages rendues ne sont pas celles allouées au CPU")
                    journal.setdefault("reemplois",[]).append(dict(cadres=nic["arbre"]+nic["cadres"],
                                                                   marques=marques,wait=vue["wait"]))
                    d.remove(pc)
                    exiger(d.command("s").startswith(("T05","S05")),"Pas de réemploi")
                    d.watch(pc)
                elif nom=="nova_vtd_etape_commune":
                    n=int.from_bytes(bytes.fromhex(d.command(f"m{addr:x},4")),"little")
                    fermes.append(dict(etape=n,tables=tables(q,run,mode,n),compteurs=compteurs(q)))
                    d.remove(pc)
                    exiger(d.command("s").startswith(("T05","S05")),"Pas de l'observateur")
                    d.watch(pc)
                else:
                    journal["compteurs_fin"]=compteurs(q)
                    return
            raise ValueError("Nombre de jalons inattendu")
        finally:d.sock.close()
    finally:
        fin.set()
        t.join()
        if erreurs:raise erreurs[0]


def verifier_pages(tab, mode, etape):
    """Rejouer les droits et la disjonction sur les observations physiques archivées."""
    propres = set()
    did = set()
    for sid, domaine in tab["domaines"].items():
        if etape in (10, 12):
            droits = [1] if etape == 12 and sid == "56" else [1, 2]
        elif sid == "56":
            droits = [1, 2] if mode == "multi-faute" else [3, 3, 1, 2]
        else:
            droits = [1, 1, 3, 1, 2, 2]
        exiger(domaine["droits"] == droits and len(domaine["cadres"]) == len(droits)
               and len(domaine["arbre"]) == 4, "Géométrie ou droits du domaine")
        exiger(0 < domaine["did"] < 65536 and domaine["did"] not in did, "DID partagé")
        did.add(domaine["did"])
        for pa in domaine["cadres"] + domaine["arbre"]:
            exiger(pa > 0 and not pa % 4096 and pa not in propres, "Cadre DMA partagé")
            propres.add(pa)
    exiger(propres.isdisjoint([tab["racine"], tab["irta"] & ~4095, tab["queue"]]),
           "Cadre du remappeur délégué")


def verifier(run):
    d=json.loads((run/"controle.json").read_bytes())
    o=d["ovmf"]
    exiger(o["noyau"][-1]=="VTDM terminal Ok(())","Verdict du noyau")
    exiger(d["verrou_libere"] and o["avant"]["bases"]==o["apres"]["bases"],"Confiance OVMF ou verrou")
    mode=d["profil"]
    panne=mode in ("multi-faute","multi-piloteperdu")
    sequence=([1,7,8,9] if mode=="multi-faute" else [1,2,3,8,9]) if panne else [1,2,3,4,5,2,3,4,5,6]
    if mode=="multi-contention":sequence=[10,12,11]+sequence
    exiger([j["etape"] for j in o["jalons"]]==sequence,"Ordre des observations")
    apics=o["apics"]
    exiger(len(set(apics))==o["cpu"]==len(apics) and apics[0]==0, "Identités APIC")
    serie="\n".join(o["noyau"])
    bars={f"{rid}/{idx}":[int(io),int(base,16),int(n)] for rid,idx,io,base,n in
          re.findall(r"^VTDM BAR rid=(\w+) index=(\d+) io=(\d) base=(\w+) octets=(\d+)$",serie,re.M)}
    exiger(bars and bars==o["bars"], "Attribution des BAR différente de QMP")
    exiger(o["avant"]["bases"]["SecureBootEnable"]["donnees"]==sha256(b"\0").hexdigest(),
           "Mode Secure Boot inattendu")
    for instant in ("avant","apres"):
        exiger(all({"certdb":"04000000","VendorKeysNv":"01"}.get(k)==v
                   for k,v in o[instant]["exceptions"].items()),"Initialisation non autorisée")
    disque=None
    route=None
    precedent=0
    dernier=0
    racines=set()
    historique=[]
    for j in o["jalons"]:
        n,tab,c=j["etape"],j["tables"],j["compteurs"]
        racines.add((tab["racine"],tab["irta"],tab["queue"]))
        attendus = set() if n in (6,11) else {"56"} if n==9 else {"64","56"} if n in (2,3,4,7,8,10,12) else {"64"}
        exiger(tab["fsts"]==0 and set(tab["domaines"])==attendus,"Domaines ou faute")
        verifier_pages(tab, mode, n)
        exiger(bool(tab["irta"]&2048)==mode.startswith("x2"),"Mode APIC inattendu")
        for sid,irq in tab["routes"].items():
            exiger(irq["destination"]==apics[0 if sid=="56" else -1],"CPU de destination")
        desc=[int(v,16) for v in tab["descripteurs"]]
        exiger(desc[:len(historique)]==historique,"Descripteurs QI remplacés")
        nouveaux=[v for v in desc[len(historique):] if v&15!=5]
        if n==4:
            exiger(nouveaux==[(irq_nic<<32)|0x14],"Retrait IRQ non ciblé")
        if n==5:
            exiger(nouveaux==[(0x38<<32)|(did_nic<<16)|0x31,(did_nic<<16)|0xe2]*2,
                   "Retrait DMA du NIC non ciblé")
        if n in (2,3):
            irq_nic=tab["routes"]["56"]["index"]
            did_nic=tab["domaines"]["56"]["did"]
        if n==12:
            exiger(nouveaux==[(tab["domaines"]["56"]["did"]<<16)|0xe2] and
                   tab["domaines"]["64"]==groupe_stockage and
                   tab["domaines"]["56"]["cadres"]==pages_nic[:1],"Révocation individuelle")
        if n==10:
            groupe_stockage=tab["domaines"]["64"]
            pages_nic=tab["domaines"]["56"]["cadres"]
        historique=desc
        if n in (10,11,12):exiger(not tab["routes"],"IRQ de domaine fermé")
        if n not in (6,9,10,11,12):
            disque=disque or tab["domaines"]["64"]
            route=route or tab["routes"]["64"]
            exiger(tab["domaines"]["64"]==disque and tab["routes"]["64"]==route,"Altération du voisin")
            exiger(("56" in tab["routes"])==(n in (2,3)),"Retrait de la mauvaise route")
        if n in (3,4,5,8):
            exiger(c["donnees"]["rd_operations"]>precedent,"Aucune nouvelle E/S")
        precedent=c["donnees"]["rd_operations"]
        exiger(c["interne"]==o["compteurs_entree"]["interne"] and c["bootdisk"]==o["compteurs_entree"]["bootdisk"] and
                not c["donnees"]["wr_operations"],"E/S hors périmètre")
        exiger(tab["wait"]>=dernier,"Réinitialisation de la file")
        dernier=tab["wait"]
    exiger(len(racines)==1 and not tab["routes"],"Racine remplacée ou IRQ résiduelle")
    exiger(all(o["compteurs_fin"][n] == o["compteurs_entree"][n] for n in ("interne", "bootdisk"))
           and d["sata_sha256"] == sha256(bytes(4 << 20)).hexdigest(), "Disque protégé")
    fin_disque = o["compteurs_fin"]["donnees"]
    exiger(fin_disque["wr_operations"] == fin_disque["wr_bytes"] == 0
           and fin_disque["flush_operations"] == o["compteurs_entree"]["donnees"]["flush_operations"],
           "Écriture ou FLUSH sur le volume témoin")
    reemplois=o.get("reemplois",[])
    etapes=[(j,k) for j,k in zip(o["jalons"],o["jalons"][1:]) if j["etape"]==4]
    exiger(len(reemplois)==len(etapes)==(0 if panne else 2),"Nombre de restitutions")
    for r,(j,k) in zip(reemplois,etapes):
        dnic=j["tables"]["domaines"]["56"]
        exiger(r["cadres"]==dnic["arbre"]+dnic["cadres"] and
               sorted(r["marques"])==list(range(0x4e56544400000000,0x4e56544400000008)) and
               j["tables"]["wait"]<r["wait"]==k["tables"]["wait"], "Preuve de réemploi")
    frames=[bytes.fromhex(f) for f in o["pair"]]
    total=0 if mode=="multi-faute" else 2 if mode=="multi-piloteperdu" else 4
    exiger(len(frames)==total and trames((run/"ethernet.pcap").read_bytes())==frames,"Échanges Ethernet des deux pilotes")
    trace=(run/"qemu.log").read_text()
    for sid, v in (("64",0x51),("56",0x56)):
        routes=[j["tables"]["routes"][sid] for j in o["jalons"] if sid in j["tables"]["routes"]]
        for irq in {tuple(sorted(route.items())) for route in routes}:
            r=dict(irq)
            appel=0xfee00010|(r["index"]<<5)
            livraison=0xfee00000|(r["destination"]<<12)
            motif=f"vtd_ir_remap_msi (addr {appel:#x}, data 0x0) -> (addr {livraison:#x}, data {0x4000|v:#x})"
            exiger(motif in trace,"Remappage matériel absent")
    if mode=="multi-faute":
        fautes=re.findall(r"^vtd_dmar_fault sid (0x[0-9a-f]+) fault (\d+) addr (0x[0-9a-f]+) write (\d+)$",trace,re.M)
        exiger(fautes and all((int(sid,16),int(code),int(pa,16)&~4095,int(write))==(0x38,6,0x10000,0)
                             for sid,code,pa,write in fautes) and
               any("rid=0038 iova=10000 cause=6" in l for l in o["noyau"]),"Faute attendue absente")
    else:exiger("vtd_dmar_fault" not in trace,"Faute inattendue sur le remappeur")
    if not panne:
        admissions=[j["tables"]["domaines"]["56"]["did"] for j in o["jalons"] if j["etape"]==2]
        exiger(len(set(admissions))==2 and re.findall(r"^VTDM admission incarnation=(\d+) epoque=\d+$",serie,re.M)==["1","2"],
               "Seconde incarnation ou nouveau DID absent")
    if panne:
        exiger(o["jalons"][-1]["tables"]["domaines"]["56"]==o["jalons"][-2]["tables"]["domaines"]["56"],
               "Cadres du domaine en quarantaine restitués")
    if mode == "multi-icmp":
        from icmp import verifier_echange
        verifier_echange(frames[:2])
        verifier_echange(frames[2:])
        exiger(frames[0][42:58] != frames[2][42:58] and
               serie.count("VTDM Ethernet v1 client=Exit(0) service=Exit(0)") == 2,
               "Association des réponses aux deux incarnations")
        return
    for tx,rx in zip(frames[::2],frames[1::2]):
        exiger(tx[:18]==bytes.fromhex("024e5600000152540012345688b5")+b"NVT1" and any(tx[18:34])
               and rx==tx[6:12]+tx[:6]+tx[12:14]+b"NVR1"+tx[18:],"Réponse du pair")
