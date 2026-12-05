"""Qualification du courtier NOVALOGS natif sous QEMU avec le remappeur du banc 5Q."""
import argparse
from contextlib import ExitStack
import hashlib
import json
import mmap
import os
from pathlib import Path
import socket
import uuid
import struct
import subprocess
import sys
import time
import re
from observation_6c import observer
import emission

BOOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BOOT / "diagnostic-5q"))
import banc_usb as usb
from banc import Debug
from sonde import _register
from port_qemu import qualification
from verifier5n import fat_files
cle_autorisee = usb.cle_autorisee

def compteurs(q):
    return {x["device"]: {k:x["stats"][k] for k in ("rd_bytes","wr_bytes","rd_operations","wr_operations","flush_operations","unmap_operations")}
            for x in q.call("query-blockstats") if x.get("device") in ("usb5n","clone6c","sata6c","interne")}


def signer(q, hw, mots, boite, bail, cle, prets, ancien, empreintes, pe, esp, pos, part, firmware5j):
    base, taille = mots[24:26]
    opt = struct.unpack_from("<I",pe,60)[0]+24
    entree = base + struct.unpack_from("<I",pe,opt+16)[0]
    usb.exiger(taille == struct.unpack_from("<I",pe,opt+56)[0] and base+taille < hw.reserve,"PE en RAM")
    sections = usb.sections_chargees(pe,base)
    for rva,n,h in sections.values():
        usb.exiger(usb.empreinte(usb.ram(q,base+rva,n)) == h,"Section PE différente")
    chemin = hw.octets(boite+32*8,mots[16])
    noeuds = usb.chemin(lambda p,n: chemin[p:p+n],0)
    port = usb.source_usb(noeuds,prets.rid,part)
    usb.exiger(port == 1 and mots[23] == 0 and mots[27] == 2 and not mots[10],"Chemin ou firmware")
    prets.clore(mots[8],mots[9],1)
    ram = usb.ram(q,0,256*usb.MIO)
    reference = (firmware5j/"ovmf5j-b/Build/OvmfX64/RELEASE_CLANGDWARF/X64/QemuRamfbDxe.efi").read_bytes()
    surface = usb.decrire(q,usb.localiser(ram,reference),reference)
    del ram
    usb.exiger(list(surface)==list(mots[17:23]),"Surface")
    contrat = dict(version=1,epoque=bail.epoque.hex(),incarnation=1,source=noeuds,port=port,route=[],lun=0,
                   rid=prets.rid,domaines=hw.rids,ressources=prets.loans,transactions=dict(soumises=mots[8],achevees=mots[9]),
                   surface=list(surface),secure_boot="inactif",pe=usb.empreinte(pe),esp=usb.empreinte(esp),
                   image=empreintes["image"],sections=sections,tables=usb.empreinte(b"".join(ancien.values())),
                   proprietaire="firmware Q35 de cette époque",reste="réemploi et export natif interdits")
    payload=usb.canon(contrat)
    facts=[prets.rid,1,0,port,mots[8],mots[9],base,taille,*surface,pos,len(pe)]
    corps=b"NOVA5Q-USB-V1!!!"+bail.epoque+bytes.fromhex(contrat["esp"]+contrat["pe"]+usb.empreinte(chemin)+usb.empreinte(payload))+struct.pack("<16Q",*facts)+payload
    enveloppe=corps+cle.sign(corps)
    cle.public_key().verify(enveloppe[-64:],corps)
    usb.exiger(len(enveloppe)<=12000,"Contrat trop grand")
    usb.qbytes(hw,mots[12]+len(esp),enveloppe)
    hw.ecrire(boite+26*8,len(enveloppe))
    # Le PE STANDARD n'utilise pas le reçu d'affichage 5O. Aucun droit post-EBS émis.
    bail.prendre(bail.ancre)
    usb.qbytes(hw,boite+128*8,bail.ancre)
    Path("contrat.bin").write_bytes(enveloppe)
    return entree


def executer(args, support_suite=None, *, diagnostic=None):
    racine=Path.cwd()
    out, media, fw, plugin, j, build = [v.resolve() for v in (args.sortie,args.media,args.fw,args.plugin,args.base5j,args.build)]
    natif=args.natif is not None
    precedent=args.recu_anterieur.resolve() if args.recu_anterieur else None
    vm_id=uuid.uuid4()
    ELF_SYM=args.symboles.resolve() if args.symboles else None
    clone_requis=args.reconnexion or args.natif in ("clone","substitution","retrait-apres-bail")
    if natif and (not args.terminal or ELF_SYM is None or args.reconnexion):
        raise ValueError("Le courtier exige un ELF symbolisé et l’observation terminale")
    signe=cle_autorisee(Path(os.environ["CLE_RECUS_LABO"]))
    exe=usb.k.exact(j/"modele5j/build/qemu-system-x86_64","085ed32ca433172258c779258f435cb44388e5e6f64d9d8fd816c1fd4f27791e")
    attendu=args.sha_firmware
    usb.k.exact(fw,attendu)
    usb.exiger(usb.empreinte(plugin.read_bytes())==args.sha_plugin,"Plugin TCG")
    pe=(build/"stage/BOOTX64.EFI").read_bytes()
    elf=(build/"stage/NOVAOS.ELF").read_bytes()
    nm=subprocess.check_output(["llvm-nm","--defined-only",build/"stage/NOVAOS.ELF"],text=True)
    nova,=[int(x.split()[0],16) for x in nm.splitlines() if x.endswith(" nova_start")]
    out.mkdir(mode=0o700)
    worktrees = racine.parent if racine.parent.name == "OS-worktrees" else BOOT.parents[2]/"OS-worktrees"
    with qualification(worktrees,{}), usb.directory(out), ExitStack() as stack:
        f=stack.enter_context(usb.lecteur(media))
        taille=os.fstat(f.fileno()).st_size
        usb.exiger(taille>=68*usb.MIO and taille%512==0 and taille//512<=0xffffffff,"Géométrie BOT/WRITE(10)")
        disk=stack.enter_context(mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ))
        h=usb.empreinte(disk)
        usb.exiger(h==args.sha_image,"Image de référence")
        parts=usb.geometry(disk)
        esp=bytes(disk[slice(parts["NOVAOS"][0],sum(parts["NOVAOS"]))])
        usb.exiger(fat_files(disk,parts["NOVAOS"],"NOVAOS")["EFI/BOOT/BOOTX64.EFI"]==pe and esp.count(pe)==1,"Image EFI")
        pos=esp.index(pe)
        part=usb.partition(f)
        bail=usb.Bail("inactif",hashlib.sha256(pe).digest(),pos,len(pe),signe)
        reserve=1<<32
        boite=reserve+24*4096
        Path("locator.bin").write_bytes(struct.pack("<Q",boite))
        Path("ramfb.cfg").write_bytes(bytes(28))
        if diagnostic is None:
            Path("variables.fd").write_bytes(usb.public_member("inactif.fd",usb.STORES["inactif"]))
        for n in ("interne.raw","sata.raw"):
            Path(n).write_bytes(bytes(range(256))*16384)
        fds=[f.fileno()]
        cmd=usb.arguments_usb(exe,fw,f,media,"nominal",plugin,stack,fds)
        if diagnostic is not None:
            diagnostic.flash(cmd, fds, stack)
        if clone_requis:
            with Path("clone.img").open("xb") as nouveau:
                nouveau.write(disk)
            clone=stack.enter_context(usb.lecteur(Path("clone.img")))
            usb.exiger(not os.path.samestat(os.fstat(clone.fileno()),os.fstat(f.fileno()))
                       and usb.empreinte(clone.read())==h,"Clone de référence")
            fds.append(clone.fileno())
            cmd+=["-add-fd",f"fd={clone.fileno()},set=2,opaque=clone6c",
                  "-drive","if=none,id=clone6c,format=raw,readonly=on,file.driver=file,file.filename=/dev/fdset/2,file.locking=off"]
        if natif:
            from media_borne import Fichier,MediaBorne
            support=support_suite or (diagnostic.media if diagnostic is not None else Fichier)(Path("support-natif.img"),disk,stack)
            defaut=args.natif in ("partition-absente","fat-corrompue")
            if defaut:
                from defaut_media import Invalide
                support=Invalide(support,args.natif)
            avant_hist=support.controle()
            with mmap.mmap(support.f.fileno(),0,access=mmap.ACCESS_READ) as present:
                if defaut:
                    usb.exiger(present[parts["NOVAOS"][0]:sum(parts["NOVAOS"])]==esp,"ESP de la fixture différente")
                else:
                    usb.exiger(support.hors_zones(present)==support.hors_zones(disk),"Historique étranger au média")
                h=usb.empreinte(present)
            serveur=stack.enter_context(diagnostic.serveur(support,Path(".")) if diagnostic is not None
                                       else MediaBorne(support,Path("."),args.natif=="coupure"))
            drive,=[a for a in cmd if isinstance(a,str) and a.startswith("if=none,id=usb5n,")]
            cmd[cmd.index(drive)]="if=none,id=usb5n,format=raw,cache=writeback,file.driver=nbd,file.server.type=unix,file.server.path=novalogs.sock"
            if args.natif=="lecture-seule":
                i=next(i for i,a in enumerate(cmd) if isinstance(a,str) and a.startswith("if=none,id=usb5n,"))
                cmd[i]+=",readonly=on"
            opt=cmd.index("-add-fd")
            del cmd[opt:opt+2]
            fds.remove(f.fileno())
            cmd+=["-uuid",str(vm_id)]
            hook,boite_noyau=emission.symboles(ELF_SYM,elf)
        if args.cpus!=1:
            usb.exiger(args.cpus>=2 and args.cpus%args.threads==0,"Topologie vCPU")
            i=cmd.index("-smp")+1
            cmd[i]=f"{args.cpus},sockets=1,cores={args.cpus//args.threads},threads={args.threads}"
        idx=cmd.index("-machine")+1
        cmd[idx]=cmd[idx].replace("sata=off","sata=on")
        cmd += ["-serial","file:serie.log","-drive","if=none,id=sata6c,format=raw,file=sata.raw","-device","ide-hd,drive=sata6c,bus=ide.0",
                "-trace","ide_bus_exec_cmd","-trace","usb_port_detach"]
        trace=stack.enter_context(Path("trace.log").open("xb"))
        proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=trace,pass_fds=fds,bufsize=0)
        def fermer():
            if proc.poll() is None:
                proc.terminate()
                try: proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
        stack.callback(fermer)
        q=usb.k.Qmp(proc)
        pci=list(usb.devices(q.call("query-pci")))
        ids={v["qdev_id"]:v["slot"]*8+v["function"] for v in pci if v.get("qdev_id")}
        rid=ids["xhci"]
        dimm,=q.call("query-memory-devices")
        usb.exiger(dimm["data"]["addr"]==reserve and dimm["data"]["size"]==2*usb.MIO and all(v["bus"]==0 for v in pci),"Topologie")
        unite,=usb.state(q)["unites"]
        sock=stack.enter_context(socket.socket(socket.AF_UNIX))
        sock.connect("qt")
        io=stack.enter_context(sock.makefile("rwb",buffering=0))
        usb.k.couverture(usb.k.dmar(io),int(unite,16),{v["slot"]*8+v["function"] for v in pci})
        hw=usb.k.Materiel(q,io,int(unite,16),reserve,ids)
        prets=usb.Registre(reserve,rid,bail.epoque.hex())
        old=usb.initial(hw,rid)
        def tables():
            return usb.live(hw,usb.state(q)["unites"][unite],old,prets)
        tables()
        def etape():
            maintenant=usb.state(q)
            if not maintenant["unites"][unite]["gsts"] & (1 << 31):
                return dict(tes=False, compteurs=compteurs(q), refus="Traduction VT-d inactive")
            tables()
            pci_usb, = [d for d in usb.devices(q.call("query-pci")) if d.get("qdev_id") == "xhci"]
            temps = usb.arm_words(hw,boite)
            etat=maintenant
            try:
                controleur = observer(q,hw,prets.loans,pci_usb,etat,_register)
            except ValueError as err:
                controleur = {"refus": str(err)}
            return dict(controleur=controleur, soumises=temps[8], achevees=temps[9],
                        faute=temps[10], tes=bool(etat["unites"][unite]["gsts"] & (1 << 31)),
                        compteurs=compteurs(q))
        initial=compteurs(q)
        usb.exiger(set(initial)==({"usb5n","sata6c","interne"} | ({"clone6c"} if clone_requis else set())) and len(usb.media_path(q))==1,"Supports")
        hw.ecrire(boite,0x3542514F564F4E)
        hw.ecrire(boite+8,rid)
        usb.qbytes(hw,boite+48*8,bytes.fromhex(part[4]))
        usb.qbytes(hw,boite+52*8,bail.epoque)
        hw.ecrire(boite+11*8,1)
        q.call("cont")
        limite=time.monotonic()+100
        resultat=dict(image=h,firmware=attendu,signature_5q=False,entree_efi=False,nova_start=False,
                      capacite=taille,domaine_natif=False,ecritures_natives=0,public_sha256=usb.empreinte(signe.public_key().public_bytes_raw()))
        if natif:
            resultat["historique_avant"]=avant_hist
            if defaut:
                resultat["refus_geometrie"]=support.motif
        prepare=None
        while time.monotonic()<limite:
            status=hw.lire(boite+16)
            if status==1:
                w=usb.arm_words(hw,boite)
                op=usb.publish(hw,prets,*w[3:6])
                hw.ecrire(boite+48,op["gpa"])
                hw.ecrire(boite+56,op["iova"])
                hw.ecrire(boite+16,2)
            elif status==7:
                q.call("stop")
                w=usb.arm_words(hw,boite)
                usb.exiger(prepare is None and w[13]==len(esp) and w[8]==w[9] and not w[10] and usb.ram(q,w[12],len(esp))==esp,"ESP ou transfert")
                prepare=tables()
                regs_entree=usb.state(q)["unites"][unite]
                hw.ecrire(boite+14*8,pos)
                hw.ecrire(boite+15*8,len(pe))
                hw.ecrire(boite+16,8)
                q.call("cont")
            elif status==4:
                q.call("stop")
                w=usb.arm_words(hw,boite)
                usb.exiger(prepare is not None and tables()==prepare,"Traductions avant StartImage")
                entree=signer(q,hw,w,boite,bail,signe,prets,prepare,resultat,pe,esp,pos,part,j)
                dbg=Debug()
                stack.callback(dbg.sock.close)
                dbg.watch(entree)
                hw.ecrire(boite+16,5)
                dbg.resume()
                usb.exiger(dbg.pc()==entree and hw.lire(boite+29*8)==1 and tables()==prepare,"Premier EFI")
                resultat.update(signature_5q=True,entree_efi=True)
                resultat["etapes"]={"premier_efi":etape()}
                def lire_gdb(adresse,n):
                    donnees=bytes.fromhex(dbg.command(f"m{adresse:x},{n:x}"))
                    usb.exiger(len(donnees)==n,"Lecture CPU incomplète")
                    return donnees
                def pointeur(adresse):
                    return int.from_bytes(lire_gdb(adresse,8),"little")
                regs=bytes.fromhex(dbg.command("g"))
                st=int.from_bytes(regs[24:32],"little")
                usb.exiger(lire_gdb(st,8)==b"IBI SYST","Table EFI")
                bs=pointeur(st+96)
                ebs=pointeur(bs+24+26*8)
                surveiller_bs = getattr(diagnostic, "surveiller_bs", False)
                fonctions_bs = {pointeur(bs+24+i*8) for i in range(44) if i!=17} if surveiller_bs else set()
                fonctions_bs.discard(0)
                dbg.remove(entree)
                dbg.watch(ebs)
                dbg.watch(nova)
                retour=None
                q.call("cont")
                limite2=time.monotonic()+35
                while time.monotonic()<limite2:
                    if not q.call("query-status")["running"]:
                        pc=dbg.pc()
                        if pc==ebs:
                            resultat["etapes"]["avant_ebs"]=etape()
                            rsp=int.from_bytes(bytes.fromhex(dbg.command("g"))[56:64],"little")
                            retour=pointeur(rsp)
                            dbg.remove(ebs)
                            dbg.watch(retour)
                            q.call("cont")
                            continue
                        if retour is not None and pc==retour:
                            statut=int.from_bytes(bytes.fromhex(dbg.command("g"))[:8],"little")
                            resultat["statut_ebs"]=statut
                            resultat["etapes"]["retour_ebs"]=etape()
                            dbg.remove(retour)
                            if statut:
                                break
                            for fonction in fonctions_bs:
                                dbg.watch(fonction)
                            if surveiller_bs:
                                resultat["entrees_bs_surveillees"]=len(fonctions_bs)
                            q.call("cont")
                            continue
                        resultat["nova_start"]=pc==nova
                        if pc==nova:
                            resultat["etapes"]["nova_start"]=etape()
                            if diagnostic is not None and hasattr(diagnostic,"surface_limine"):
                                diagnostic.surface_limine(dbg,ELF_SYM)
                            requete=struct.pack("<6Q",0xc7b1dd30df4c8b88,0x0a82e883a194f07b,0x8ebaabe51f490179,0x2aa86a59ffb4ab0f,0,0)
                            if requete in elf:
                                usb.exiger(elf.count(requete)==1,"Requête Keep IOMMU ambiguë")
                                pos_req=elf.index(requete)
                                phoff,=struct.unpack_from("<Q",elf,32)
                                ent,nph=struct.unpack_from("<HH",elf,54)
                                segs=[struct.unpack_from("<IIQQQQ",elf,phoff+n*ent) for n in range(nph)]
                                loc,=[va+pos_req-off for typ,flags,off,va,_,n in segs if typ==1 and off<=pos_req<=off+n-len(requete)]
                                usb.exiger(lire_gdb(loc,40)==requete[:40] and pointeur(loc+40)!=0,"Acquittement absent")
                                resultat["keep_iommu_acquitte"]=True
                            if natif:
                                if args.r05:
                                    faute,=[int(x.split()[0],16) for x in nm.splitlines() if x.endswith(" NOVA6B_PANNE")]
                                    usb.exiger(lire_gdb(faute,1)==bytes(1) and dbg.command(f"M{faute:x},1:05")=="OK" and
                                               lire_gdb(faute,1)==bytes([5]),"Injection R05 hors image de panne")
                                dbg.remove(nova)
                                dbg.watch(hook)
                                dbg.resume()
                                usb.exiger(dbg.pc()==hook,"Point de remise absent")
                                instant=etape()
                                resultat["etapes"]["demande_native"]=instant
                                pages=tables()
                                resultat["tables_admission"]=usb.empreinte(b"".join(pages[p] for p in sorted(pages)))
                                rac=usb.state(q)["unites"][unite]["rtaddr"]
                                resultat["registres_entree"]=regs_entree
                                resultat["implantation_vtd"]=dict(unite=int(unite,16),racine=rac,pages_tables=sum(1 << ((p-rac)//4096) for p in pages))
                                inventaire=dict(usb_pci=0,reseau_pci=0,graphique_pci=0,stockage_pci=0,autres_pci=0)
                                for d in pci:
                                    classe=d["class_info"]["class"]
                                    typ=("usb_pci" if classe==0x0c03 else {1:"stockage_pci",2:"reseau_pci",3:"graphique_pci"}.get(classe>>8,"autres_pci"))
                                    inventaire[typ]+=1
                                resultat["inventaire_pci"]=inventaire
                                libere=list(struct.unpack("<6Q",hw.octets(boite+192*8,48)))
                                if args.natif in ("clone","substitution"):
                                    port_clone="2"
                                    if args.natif=="substitution":
                                        resultat["compteurs_avant_retrait"]=compteurs(q)
                                        q.call("device_del",id="cle")
                                        usb.exiger(not usb.media_path(q),"Retrait non observé")
                                        port_clone="1"
                                    q.call("device_add",driver="usb-storage",id="clone",bus="xhci.0",port=port_clone,drive="clone6c")
                                    resultat["identites_usb_apres"]=usb.media_path(q)
                                (diagnostic.remettre if diagnostic is not None else emission.emettre)(q,dbg,boite_noyau,signe,vm_id,bail,resultat,instant,libere,prets,support,serveur,args.natif,usb,elf,precedent)
                                if args.natif=="retrait-apres-bail":
                                    serveur.revoquer()
                                    resultat["compteurs_avant_retrait"]=compteurs(q)
                                    q.call("device_del",id="cle")
                                    usb.exiger(not usb.media_path(q),"Retrait après émission non observé")
                                    q.call("device_add",driver="usb-storage",id="clone",bus="xhci.0",port="1",drive="clone6c")
                                    presents=usb.media_path(q)
                                    usb.exiger(len(presents)==1 and "ID: clone" in presents[0],"Incarnation après émission")
                                    resultat["incarnation_apres_retrait"]=presents
                                    resultat["revoque_avant_utilisation"]=True
                                dbg.remove(hook)
                            if args.reconnexion:
                                # Même image, même port physique simulé. La nouvelle
                                # instance ne peut acquérir le bail de l'ancienne.
                                avant=usb.media_path(q)
                                resultat["compteurs_avant_retrait"]=compteurs(q)
                                q.call("device_del",id="cle")
                                usb.exiger(not usb.media_path(q),"Retrait indémontré")
                                q.call("device_add",driver="usb-storage",id="clone",bus="xhci.0",port="1",drive="clone6c")
                                apres=usb.media_path(q)
                                usb.exiger(len(apres)==len(avant)==1 and "ID: cle" in avant[0] and "ID: clone" in apres[0],"Reconnexion non confirmée")
                                resultat["reconnexion"]=dict(meme_image=h,port=1,incarnation_origine=1,incarnation_apres=2)
                            if args.terminal:
                                if diagnostic is not None:
                                    diagnostic.terminal(q,dbg,ELF_SYM,resultat)
                                    resultat["etapes"]["apres_noyau"]=etape()
                                    break
                                if not natif:
                                    dbg.remove(nova)
                                q.call("cont")
                                delai=time.monotonic()+25
                                while time.monotonic()<delai:
                                    if natif and serveur.en_vol.is_set():
                                        # QMP stop attend le drainage NBD. Interrompre réellement le
                                        # processus pendant la seconde commande, sans l’acquitter.
                                        etat=compteurs(q)
                                        usb.exiger(serveur.index==1 and serveur.fsync==1 and
                                                   all(etat[d]==initial[d] for d in ("sata6c","interne")),
                                                   "État avant la coupure")
                                        pages=usb.pages(hw)
                                        usb.exiger(hw.registre(0x1c,n=4)&(1<<31) and hw.registre(0x20)==rac,
                                                   "Traduction ou racine à la coupure")
                                        cpu=len(q.call("query-cpus-fast"))
                                        proc.kill()
                                        proc.wait(timeout=5)
                                        usb.exiger(proc.returncode<0 and serveur.en_vol.is_set(),"Commande non pendante")
                                        hist=support.controle()
                                        usb.exiger(hist[serveur.slot][0]=="interrompu" and
                                            all(a==serveur.avant[i] for i,a in enumerate(hist) if i!=serveur.slot),
                                            "Journal interrompu ou historique")
                                        for nom,(p,n) in zip(("rapport.json","JOURNAL.TXT","VALIDES.SHA"),support.slots[serveur.slot]):
                                            Path(nom).write_bytes(os.pread(support.f.fileno(),n,p))
                                        usb.exiger(pages==prepare and not serveur.refus,"Protection pendant la coupure")
                                        resultat.update(extinction_pendant_ecriture=True,vcpu_qmp=cpu,
                                            commande_pendante=dict(lba=serveur.zones[1][0]//512,octets=512,acquittee=False),
                                            compteurs_avant=initial,compteurs_fin=etat,prets=prets.loans,rids=ids,reserve=reserve,
                                            tes=True,domaine_natif=True,ecritures_natives=1,tables_sha256=usb.empreinte(b"".join(pages.values())),
                                            remise_firmware=libere,transferts_observes=usb.activite(Path("trace.log").read_text().splitlines()),
                                            canaris_intacts=all(Path(p).read_bytes()==bytes(range(256))*16384 for p in ("sata.raw","interne.raw")),
                                            historique_apres=hist,journal_natif=dict(ecritures=serveur.ecritures,synchronisations=serveur.fsync,refus=serveur.refus,
                                                etat_hist=[a[0] for a in hist],secteur_hors_zone_modifie=False,octets_usb=etat["usb5n"]["wr_bytes"]))
                                        usb.exiger(resultat["canaris_intacts"],"Canari de stockage après coupure")
                                        usb.save_tables("tables.bin",pages)
                                        usb.save("preuve.json",resultat)
                                        print("Extinction QEMU avec un WRITE en vol, premier secteur durable",flush=True)
                                        return
                                    if b"NOVA6A journal=" in Path("serie.log").read_bytes():
                                        break
                                    if not hw.registre(0x1c,n=4) & (1<<31):
                                        break
                                    time.sleep(.05)
                                q.call("stop")
                                resultat["etapes"]["apres_noyau"]=etape()
                                jalon,=[int(x.split()[0],16) for x in nm.splitlines() if x.endswith(" NOVA6A_JOURNAL")]
                                resultat["jalons_noyau"]=pointeur(jalon)
                                if args.ecran:
                                    from ecran_6c import controler,png
                                    usb.exiger(args.natif in ("nominal","absent"),"Cas vidéo inconnu")
                                    from console_ram import projeter
                                    co=json.loads(Path("contrat.bin").read_bytes()[288:-64])
                                    projeter(q,co["surface"],"ecran.ppm")
                                    ppm=Path("ecran.ppm").read_bytes()
                                    texte="USB : journal verifie" if args.natif=="nominal" else "Journal RAM - USB sans bail"
                                    resultat["pixels"]=dict(source="lecture QMP de la surface GOP signée",**controler(ppm,texte))
                                    Path("ecran.png").write_bytes(png(ppm))
                                if natif:
                                    cal,=[int(x.split()[0],16) for x in nm.splitlines() if x.endswith(" NOVA6B1_CAL")]
                                    resultat["calibrage_noyau"]=list(struct.unpack("<18Q",lire_gdb(cal,18*8)))
                                resultat["terminal_serie"]=re.findall(r"NOVA6A journal=0x[0-9a-f]+ refus=R[0-9]+",Path("serie.log").read_text(errors="replace"))
                        break
                    if hw.lire(boite+16)==6:break
                    if not hw.registre(0x1c,n=4) & (1<<31):
                        break
                    time.sleep(0.05)
                q.call("stop")
                resultat["rip_final"]=hex(dbg.pc())
                # Le premier PE possède son arène de formatage. Lire uniquement ce PE
                # et exporter le motif ASCII borné issu de sa chaîne de refus.
                resultat["motifs_efi"]=[]
                if "retour_ebs" not in resultat["etapes"] and w[24] < dbg.pc() < w[24]+w[25]-4:
                    ram_pe=usb.ram(q,w[24],w[25])
                    motifs=set(re.findall(rb"NOVA5Z REFUS ([A-Z][A-Z0-9-]{1,23})",ram_pe))
                    resultat["motifs_efi"]=sorted(m.decode("ascii") for m in motifs)
                    resultat["octets_rip"]=lire_gdb(dbg.pc()-1,4).hex()
                resultat["etat_boite"]=usb.arm_words(hw,boite)
                break
            elif status==6:
                q.call("stop")
                resultat["etat_boite"]=usb.arm_words(hw,boite)
                break
            else:time.sleep(.002)
        else:raise TimeoutError("Transit DXE")
        fin=compteurs(q)
        if clone_requis:
            usb.exiger(all(not v for v in fin["clone6c"].values()),"Accès au support reconnecté")
        usb_orig=resultat.get("compteurs_avant_retrait",fin)["usb5n"]
        usb.exiger(all(fin[x]==initial[x] for x in ("sata6c","interne")),"E/S internes inattendues")
        if natif:
            serveur.revoquer()
            hist=support.controle()
            resultat["historique_apres"]=hist
            jn=Path("serie.log").read_text(errors="replace")
            resultat["journal_natif"]=dict(ecritures=serveur.ecritures,refus=serveur.refus,
                synchronisations=serveur.fsync,etat_hist=[a[0] for a in hist],
                serie=[l for l in jn.splitlines() if l.startswith("NOVA6C ")],
                secteur_hors_zone_modifie=False, octets_usb=usb_orig["wr_bytes"])
            resultat["ecritures_natives"]=len(serveur.ecritures)
            resultat["domaine_natif"]=bool(resultat.get("autorite_6c",{}).get("admis"))
            if serveur.ecritures:
                usb.exiger(all(a==serveur.avant[i] for i,a in enumerate(hist) if i!=serveur.slot),"Historique modifié")
            if serveur.ecritures:
                idx=serveur.slot
                for nom,(p,n) in zip(diagnostic.noms if diagnostic else ("rapport.json","JOURNAL.TXT","VALIDES.SHA"),support.slots[idx]):
                    Path(nom).write_bytes(os.pread(support.f.fileno(),n,p))
            usb.exiger(usb_orig["wr_bytes"]==sum(n*512 for _,n in serveur.ecritures),"Ecritures USB non rapprochées")
        else:
            usb.exiger(usb_orig["wr_bytes"]==0,"Écriture USB inattendue")
        regs_fin=usb.state(q)["unites"][unite]
        resultat["registres_fin"]=regs_fin
        resultat["reserve"]=reserve
        resultat["rids"]=ids
        resultat["registres_entree"]=regs_entree if prepare else None
        tes=bool(regs_fin["gsts"] & (1<<31))
        if tes:
            resultant=tables()
        else:
            # Conserver le contre-exemple. Aucune réactivation par le banc.
            resultant=usb.pages(hw)
            resultat["refus"]="Traduction VT-d perdue"
        activite=usb.activite(Path("trace.log").read_text().splitlines())
        resultat["transferts_observes"]=activite
        resultat["canaris_intacts"]=all(p.read_bytes()==bytes(range(256))*16384 for p in map(Path,("sata.raw","interne.raw")))
        usb.exiger(resultat["canaris_intacts"],"Canaris internes modifiés")
        resultat["remise_firmware"]=list(struct.unpack("<6Q",hw.octets(boite+192*8,48)))
        resultat.update(compteurs_avant=initial,compteurs_fin=fin,prets=prets.loans,
                        tables_sha256=usb.empreinte(b"".join(resultant.values())),tes=tes,
                        octets_esp_verifies=len(esp) if prepare else 0)
        if prepare:
            usb.exiger(resultant==prepare,"Pages des domaines modifiées")
        temoins_cpu=Path("cpu.log").read_text().splitlines()
        usb.exiger(all(l.startswith(("initialise","marqueur cpu=0 ","vcpu observe=")) for l in temoins_cpu),
                   "Écriture CPU dans une table protégée ou témoin inconnu")
        resultat["vcpu_qmp"]=len(q.call("query-cpus-fast"))
        if args.cpus!=1:
            observes={int(l.split("=")[1]) for l in temoins_cpu if l.startswith("vcpu observe=")}
            usb.exiger(observes==set(range(args.cpus)) and resultat["vcpu_qmp"]==args.cpus,"Observation TCG des vCPU")
        usb.save_tables("tables.bin",resultant)
        if diagnostic is not None:
            diagnostic.verifier(resultat,serveur)
        elif natif:
            cas=args.natif
            complet=(cas=="nominal")
            interrompu=(cas=="coupure")
            usb.exiger(resultat["ecritures_natives"]==(4 if complet else 1 if interrompu else 0),"Nombre d'écritures natives")
            usb.exiger(serveur.fsync==resultat["ecritures_natives"] and not serveur.refus,"Synchronisation ou confinement")
            if complet:
                rapport=json.loads(Path("rapport.json").read_bytes())
                usb.exiger(rapport["refus"]==(5 if args.r05 else 0),"Verdict du journal")
                cal=resultat["calibrage_noyau"]
                for k,i in (("reference_hz",5),("tsc_hz",11),("lapic_hz",12),("mesure_us",13),("irq_locales",15),("code",4)):
                    usb.exiger(rapport["apic"][k]==cal[i],"Journal et mémoire divergent sur "+k)
            if complet or interrompu:
                usb.exiger(hist[serveur.slot][0]==("valide" if complet else "interrompu"),"État du journal sur le média")
            usb.exiger(not interrompu,"La seconde commande n’a pas été interrompue")
        usb.save("preuve.json",resultat)
        print({k:resultat[k] for k in ("signature_5q","entree_efi","nova_start","ecritures_natives")},flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for nom in ("sortie","media","fw","plugin","base5j","build"):p.add_argument(nom,type=Path)
    p.add_argument("--sha-firmware",required=True)
    p.add_argument("--sha-image",required=True)
    p.add_argument("--sha-plugin",required=True)
    p.add_argument("--cpus",type=int,default=1)
    p.add_argument("--threads",type=int,default=1)
    p.add_argument("--natif",choices=("nominal","signature","expire","rejeu","incoherent","absent","coupure","sature","lecture-seule","clone","substitution","partition-absente","fat-corrompue","retrait-apres-bail"))
    p.add_argument("--symboles",type=Path)
    p.add_argument("--recu-anterieur",type=Path)
    p.add_argument("--ecran",action="store_true")
    p.add_argument("--terminal",action="store_true")
    p.add_argument("--reconnexion",action="store_true")
    p.add_argument("--suite",action="store_true",help="Neuf démarrages sur le même fichier neuf gardé ouvert")
    p.add_argument("--r05",action="store_true",help="Uniquement avec un ELF de panne doté du sélecteur historique")
    args=p.parse_args()
    if args.suite:
        from media_borne import Fichier
        usb.exiger(args.natif=="nominal" and not args.r05,"Profil de succession")
        racine=args.sortie.resolve()
        racine.mkdir(mode=0o700)
        with ExitStack() as pile:
            src=pile.enter_context(usb.lecteur(args.media.resolve()))
            donnees=pile.enter_context(mmap.mmap(src.fileno(),0,access=mmap.ACCESS_READ))
            support=Fichier(racine/"support-serie.img",donnees,pile)
            n=len(support.slots)
            for i in range(n+1):
                args.sortie=racine/f"boot-{i+1}"
                args.natif="sature" if i==n else "coupure" if i==1 else "nominal"
                executer(args,support)
    else:
        executer(args)
