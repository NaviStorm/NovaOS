"""Profil post-EBS du seul banc Q35 instrumenté et contrôle du dépôt sur disque."""
import hashlib
from pathlib import Path
import time

from lecture import CAPACITES, moderne, exiger
from recu import Session
from media import Serveur


class SessionV2(Session):
    domaine = b"NovaOS/QEMU/NOVALOGS/post-EBS/v2"


class GardienChronometre(Serveur):
    debut_ns = None
    fin_ns = None
    panne_flush = False

    def traiter(self, op, pos, n, data):
        if op == 1 and self.debut_ns is None:
            self.debut_ns = time.monotonic_ns()
        resultat = super().traiter(op, pos, n, data)
        if op == 0 and self.etat == "actif" and self.role == 4 and resultat[0] == 0:
            self.fin_ns = time.monotonic_ns()
        return resultat


class EchecFlush(GardienChronometre):
    def synchroniser(self, fd):
        self.panne_flush = True
        raise OSError("FLUSH du média jetable refusé avant fsync")


class Profil:
    session_type = SessionV2

    @staticmethod
    def reserver(serveur):
        # Cette campagne délègue exclusivement BOOT0001. Aucun repli sur BOOT0002.
        if serveur.media.controle()[0][0] != "libre":
            raise FileExistsError("BOOT0001 occupé")
        index, zones = serveur.reserver()
        exiger(index == 0 and [n for _,n in zones] == list(CAPACITES.values())
               and all(p%512 == 0 for p,_ in zones)
               and all(p+n == q for (p,n),(q,_) in zip(zones,zones[1:])),
               "Étendues exactes du format v2")
        return index, (zones[0],zones[1],zones[-1])


def observer_fin(j,srv,offset,original):
    fin=j["etapes"]["apres_noyau"]
    c=fin["controleur"]
    exiger(j["statut_ebs"]==0 and j["entrees_bs_surveillees"]>0 and j["keep_iommu_acquitte"]
           and j["tes"] and not fin["faute"] and j["canaris_intacts"] and c["arrete"] and not c["actif"]
           and not c["interruptions_controleur"] and (not srv.refus or srv.panne_flush), "Arrêt et isolation")
    actif=j["autorite_6c"]["admis"] and not j.get("revoque_avant_utilisation") and not srv.panne_flush
    h=lambda b:hashlib.sha256(b).hexdigest()
    apres=Path("support-natif.img").read_bytes()
    avant=original.read_bytes()
    if j["autorite_6c"]["cas"]=="occupe":
        avant=Path("../v2-nominal/support-natif.img").read_bytes()
    exiger(len(apres)==len(avant) and h(avant)==j["image"],"Support initial")
    differents=[p//512 for p in range(0,len(avant),512) if avant[p:p+512]!=apres[p:p+512]]
    permis={a+i for a,n in srv.ecritures for i in range(n)}
    # Après device_del QMP retire aussi le backend nommé usb5n. Le fichier NBD
    # reste ouvert par le gardien, et sa comparaison intégrale couvre le retrait.
    dernier=j.get("compteurs_avant_retrait",j["compteurs_fin"])["usb5n"]
    exiger(set(differents)<=permis and dernier["wr_bytes"]==512*sum(n for _,n in srv.ecritures),
           "Secteur modifié étranger ou compteur divergent")
    preuve=dict(sha256_avant=h(avant),sha256_apres=h(apres),lba_modifies=differents,
                ecritures=srv.ecritures,fsync=srv.fsync,controleur_final=c,
                entrees_bs=j["entrees_bs_surveillees"],tables_sha256=j["tables_sha256"],
                compteurs_fin=j["compteurs_fin"],compteurs_initial=j["compteurs_avant"])
    if actif:
        exiger(srv.fsync==len(srv.ecritures)>0 and srv.relues==srv.ecritures
               and not srv.dirty and srv.attente is None and srv.ecritures[-1]==(srv.zones[-1][0]//512,1)
               and j["historique_apres"][0][0]=="valide","Durabilité ou historique")
        doc,fichiers=moderne("BOOT0001",{k:apres[p:p+n] for k,(p,n) in zip(CAPACITES,srv.zones)})
        exiger(doc["session"]==j["autorite_6c"]["epoch"] and doc["image_sha256"]==h(avant),"Autre rapport")
        trace=Path("trace.log").read_bytes()[offset:].decode().splitlines()
        preuves=[s for s in trace if s.startswith(("usb_msd_cmd_submit","usb_msd_cmd_complete","scsi_req_parsed"))]
        tags=[s.split("tag ")[1].split(",")[0] for s in preuves if s.startswith("usb_msd_cmd_submit")]
        acquittes=[s.split("tag ")[1] for s in preuves if s.startswith("usb_msd_cmd_complete status 0,")]
        exiger(tags==acquittes and len(set(tags))==len(tags)==3*srv.fsync, "Commandes BOT incomplètes")
        exiger(not j["transferts_observes"]["vols"] and not j["transferts_observes"]["anomalies"]
               and all(e["dcs"]!=e["prochain_cycle"] for s in c["slots"] for e in s["endpoints"]),
               "Transactions non drainées")
        exiger(srv.fin_ns is not None and srv.debut_ns < srv.fin_ns,"Chronométrage NBD")
        preuve["nanosecondes_premier_write_derniere_relecture"] = srv.fin_ns-srv.debut_ns
        preuve.update(relectures=srv.relues,commandes=preuves,
                      fichiers={k:dict(octets=len(v),sha256=h(v)) for k,v in fichiers.items()})
    elif srv.panne_flush:
        exiger(srv.refus and len(srv.ecritures)==1 and not srv.fsync and not srv.relues
               and not any(apres[srv.zones[-1][0]:sum(srv.zones[-1])])
               and j["historique_apres"][0][0]=="interrompu","Sceau publié malgré le FLUSH incertain")
        preuve["panne_flush"] = True
    else:
        if j.get("revoque_avant_utilisation"):
            preuve["nouvelle_incarnation"] = j["incarnation_apres_retrait"]
            preuve["sha256_clone_final"] = h(Path("clone.img").read_bytes())
            exiger(preuve["sha256_clone_final"]==h(avant),"Clone altéré")
            exiger(not any(j["compteurs_fin"]["clone6c"].values()), "Accès au nouveau média")
        exiger(not differents and not srv.ecritures and not srv.fsync,"Refus avec écriture")
    return preuve
