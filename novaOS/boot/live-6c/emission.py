"""Émission exclusive par le banc 6C après ExitBootServices et à la demande du noyau."""
import hashlib
import os
from pathlib import Path
import re
import struct
import subprocess
import time
from cryptography.exceptions import InvalidSignature

from recu import Session, exiger, preuve_remise, TAILLE
from observation_6c import traduire


def chargeables(b):
    off,=struct.unpack_from("<Q",b,32)
    taille,n=struct.unpack_from("<HH",b,54)
    segments=[]
    for i in range(n):
        ty,flags,pos,virt,_,fich,mem,_=struct.unpack_from("<II6Q",b,off+i*taille)
        if ty==1: segments.append((virt,mem,flags,hashlib.sha256(b[pos:pos+fich]).digest()))
    return segments


def symboles(path,elf):
    segs=chargeables(elf)
    exiger(segs and segs==chargeables(path.read_bytes()),"ELF symbolisé différent")
    nm=subprocess.check_output(["llvm-nm","--defined-only","-S",path],text=True)
    def un(nom,flag,taille):
        s,=[ln.split() for ln in nm.splitlines() if ln.endswith(" "+nom)]
        p,n=int(s[0],16),int(s[1],16)
        exiger(n>=taille and sum(bool(f&flag) and a<=p<=a+m-n for a,m,f,_ in segs)==1,"Symbole hors segment")
        return p
    return un("nova6c_attendre_recu",1,1),un("NOVA6C_BOITE",2,40+TAILLE)


def emettre(q, dbg, adresse, key, vm_id, bail5q, j, etape, libere, prets, support, serveur, cas, usb, elf, precedent, *, profil=None):
    trace=Path("trace.log").read_text()
    activite=usb.activite(trace.splitlines())
    presents=usb.media_path(q)
    periph=[x for x in q.call("query-block") if x["device"]=="usb5n"]
    intact=(len(presents)==1 and "ID: cle" in presents[0] and len(periph)==1 and
            "/cle/" in periph[0]["qdev"] and "novalogs.sock" in periph[0]["inserted"]["file"] and
            "usb_port_detach " not in trace and not serveur.ecritures and not serveur.refus)
    # Un changement constaté après le point de remise interdit toute signature.
    if cas in ("clone","substitution"):
        exiger(any("ID: clone" in p for p in presents) and
               ((cas=="clone" and len(presents)==2) or (cas=="substitution" and len(presents)==1 and not intact)),
               "Changement de support non démontré")
        serveur.revoquer()
        j["autorite_6c"]=dict(admis=False,cas=cas,zones=[],liberation=libere)
        return
    c,slot,evt=preuve_remise(j,etape,libere,activite,intact)
    envois=re.findall(r"(?m)^usb_msd_cmd_submit lun 0, tag (0x[0-9a-f]+),",trace)
    succes=re.findall(r"(?m)^usb_msd_cmd_complete status 0, tag (0x[0-9a-f]+)$",trace)
    exiger(envois and succes[-1]==envois[-1] and not any("vtd_dmar_fault " in s or s.startswith("pci_nvme_io_cmd") for s in trace.splitlines()),
           "Dernière commande BOT ou protection incertaine")
    exiger(q.call("query-uuid")["UUID"].lower()==str(vm_id),"VM substituée")
    if cas in ("absent","lecture-seule","sature","partition-absente","fat-corrompue"):
        if cas in ("partition-absente","fat-corrompue"):
            exiger(j["refus_geometrie"] and not support.slots and support.controle()==[],"Géométrie encore admissible")
        if cas=="lecture-seule":
            exiger(periph[0]["inserted"]["ro"] is True,"Protection en écriture absente")
        if cas=="sature":
            exiger(all(etat!="libre" for etat,_ in support.controle()),"Réservation encore disponible")
        serveur.revoquer()
        j["autorite_6c"]=dict(admis=False,cas=cas,zones=[],liberation=libere)
        return
    exiger(periph[0]["inserted"]["ro"] is False,"Média en lecture seule")
    if cas == "occupe" and profil is not None:
        try:
            profil.reserver(serveur)
        except FileExistsError:
            serveur.revoquer()
            j["autorite_6c"]=dict(admis=False,cas=cas,zones=[],liberation=libere)
            return
        raise AssertionError("Emplacement occupé réservé")
    if profil is None:
        index,(rapport,texte,sceau)=serveur.reserver()
        session_type = Session
    else:
        index, (rapport,texte,sceau) = profil.reserver(serveur)
        session_type = profil.session_type
    h=hashlib.sha256
    boite=bytes.fromhex(dbg.command(f"m{adresse:x},28"))
    exiger(len(boite)==40,"Boîte du noyau")
    defi=boite[:32];debut,=struct.unpack_from("<Q",boite,32)
    exiger(any(defi) and debut>0,"Défi absent")
    contrat=Path("contrat.bin").read_bytes()
    key.public_key().verify(contrat[-64:],contrat[:-64])
    stat=os.fstat(support.f.fileno())
    instance=h(vm_id.bytes+struct.pack("<QQ",stat.st_dev,stat.st_ino)+bail5q.epoque).digest()
    faits=dict(defi=defi,vm=h(vm_id.bytes).digest(),boot=bail5q.epoque+bytes(16),media=instance,
               image=bytes.fromhex(j["image"]),pe=contrat[64:96],elf=h(elf).digest(),contrat5q=h(contrat).digest(),
               tables=bytes.fromhex(j["tables_admission"]),prets=h(usb.canon(prets.loans)).digest())
    droits=dict(generation=1,incarnation=1,segment=0,rid=prets.rid,domaine=4,port=slot["port"],
                route=slot["route"],slot=slot["slot"],lun=0,blocs=stat.st_size//512,log_lba=support.part[0]//512,
                log_blocs=support.part[1]//512,rapport=rapport[0]//512,texte=texte[0]//512,sceau=sceau[0]//512,
                bar=c["bar"],taille_bar=c["bar_octets"],op=c["op"],doorbell=c["doorbell"],runtime=c["runtime"],
                events=evt["base"],gpa_events=traduire(prets.loans,evt["base"],16*evt["places"],64,2,2),
                n_events=evt["places"],index_evt=evt["index"],cycle_evt=libere[4],
                expiration_tsc=debut+100_000_000_000,dernier_tag=int(succes[-1],16),acheve=libere[2],
                reservation=index,taille_bloc=512,defi_tsc=debut)
    droits.update(j["implantation_vtd"])
    droits.update(j["inventaire_pci"])
    for nom,ty in (("out",2),("in",6)):
        ep,=[ep for ep in slot["endpoints"] if ep["type"]==ty]
        p=ep["dequeue"]
        gpa=traduire(prets.loans,p,17*16,16,4,1)
        pr,=[l for l in prets.loans if l["role"]==4 and l["iova"]<=p<l["iova"]+l["octets"]]
        places=(pr["iova"]+pr["octets"]-p)//16-1
        exiger(places>=17,"Chevauchement du Link TRB")
        droits.update({f"dci_{nom}":ep["dci"],f"ptr_{nom}":p,f"gpa_{nom}":gpa,
                       f"cycle_{nom}":ep["dcs"],f"places_{nom}":places})
    for nom,role,perms in (("rx",7,2),("tx",8,1)):
        p=min(l["iova"] for l in prets.loans if l["role"]==role)
        droits[nom]=p; droits["gpa_"+nom]=traduire(prets.loans,p,2048,16,role,perms)
    now=time.monotonic()
    session=session_type(faits["vm"],faits["boot"],instance,defi,now+45)
    if cas=="expire": droits["expiration_tsc"]=debut+1
    reference=session.signer(key,faits,droits)
    blob=reference
    if cas=="signature":blob=reference[:-1]+bytes([reference[-1]^1])
    if cas=="rejeu":
        exiger(precedent is not None,"Reçu du démarrage précédent requis")
        blob=precedent.read_bytes()
        key.public_key().verify(blob[-64:],blob[:-64])
    attentes=dict(droits)
    if cas=="incoherent":
        # Simuler une divergence du second observateur, sans signer de droit excédentaire.
        attentes["incarnation"]+=1
    admis=False
    try:
        session.prendre(blob,key.public_key(),faits,attentes,debut+1)
        admis=True
    except (ValueError,InvalidSignature):
        pass
    if cas in ("nominal","coupure","retrait-apres-bail"):
        exiger(admis,"Reçu nominal refusé")
        try:
            session.prendre(blob,key.public_key(),faits,droits,debut+1)
        except ValueError:
            j["seconde_consommation_refusee"]=True
        else:
            raise AssertionError("Reçu réutilisable")
        serveur.admettre(bail5q.epoque,session.fin)
    else:
        exiger(not admis,"Reçu négatif admis")
        serveur.revoquer()
    # Une non-concordance de portée rend la remise extérieure impossible,
    # y compris si sa signature serait authentique pour un autre support.
    livraison=bytes(TAILLE) if cas=="incoherent" else blob
    exiger(dbg.command(f"M{adresse+40:x},{TAILLE:x}:"+livraison.hex())=="OK","Remise bornée au seul tampon de réponse")
    Path("recu6c.bin").write_bytes(blob)
    j["autorite_6c"]=dict(admis=admis,cas=cas,defi=defi.hex(),vm=str(vm_id),epoch=bail5q.epoque.hex(),
                           contrat5q=faits["contrat5q"].hex(),zones=serveur.zones,liberation=libere)
    return session
