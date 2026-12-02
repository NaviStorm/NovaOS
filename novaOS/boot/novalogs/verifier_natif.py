"""Archivage sur liste fermée et contrelecture indépendante du dépôt natif Q35."""
import argparse
import hashlib
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys
import uuid
import zipfile

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.exceptions import InvalidSignature
from preuves import image_ordinaire
from implantation import verifier as implantation
from verifier5n import geometry, fat_files
from lecture import CAPACITES, exiger, moderne

BOOT = Path(__file__).resolve().parents[1]
# Charger le vérificateur VT-d 5Q sans masquer le lecteur d’image NOVALOGS.
sys.path.insert(0, str(BOOT / "diagnostic-5q"))
spec = spec_from_file_location("preuves_5q", BOOT / "diagnostic-5q/preuves.py")
tables = module_from_spec(spec)
spec.loader.exec_module(tables)
sys.path.insert(0, str(BOOT / "live-6c"))
from recu import decoder

CAS = ("nominal","rejeu","expire","signature","incarnation","occupe","remplacement","flush")
DOMAINE = b"NovaOS/QEMU/NOVALOGS/post-EBS/v2"
PUBLIC = Ed25519PublicKey.from_public_bytes((BOOT / "diagnostic-5m/autorite-laboratoire.pub").read_bytes())


def sha(data):
    return hashlib.sha256(data).hexdigest()


def archiver(racine, destination):
    with zipfile.ZipFile(destination, "x", compression=zipfile.ZIP_DEFLATED) as z:
        def ajouter(nom, data):
            z.writestr(zipfile.ZipInfo(nom, (2000,1,1,0,0,0)),data,compress_type=zipfile.ZIP_DEFLATED)
        ajouter("banques-v2.json",(racine/"banques-v2.json").read_bytes())
        for cas in CAS:
            dossier=racine/("v2-"+cas)
            for nom in ("preuve.json","cpu.log","contrat.bin","tables.bin","serie.log"):
                ajouter(cas+"/"+nom,(dossier/nom).read_bytes())
            if cas != "occupe":
                ajouter(cas+"/recu.bin",(dossier/"recu6c.bin").read_bytes())
            mesure=(racine/("resultats-v2-"+cas+".json")).read_bytes()
            ajouter(cas+"/mesure.json",mesure)
            if cas in ("nominal","flush"):
                with (dossier/"support-natif.img").open("rb") as f:
                    for i,(lba,n) in enumerate(json.loads(mesure)["constat"]["ecritures"]):
                        f.seek(lba*512)
                        ajouter(f"{cas}/{i}.bin",f.read(n*512))


def verifier_bot(lignes, dernier, ecritures):
    """Le parseur SCSI, la couche USB et le gardien bloc observent des frontières distinctes."""
    attendues=[]
    for lba,n in ecritures:
        for op, direction, octets in ((42,2,512*n),(53,0,0),(40,1,512*n)):
            dernier += 1
            flags = 0x80 if direction==1 else 0
            attendues.extend([
                f"usb_msd_cmd_submit lun 0, tag {dernier:#x}, flags {flags:#010x}, len 10, data-len {octets}",
                f"scsi_req_parsed target 0 lun 0 tag {dernier} command {op} dir {direction} length {octets}",
                f"scsi_req_parsed_lba target 0 lun 0 tag {dernier} command {op} lba {lba}",
                f"usb_msd_cmd_complete status 0, tag {dernier:#x}"])
    exiger(attendues == lignes,"Commande, LBA, ordre ou acquittement BOT divergent")


def verifier(initial, archive):
    with zipfile.ZipFile(archive) as z, image_ordinaire(initial.resolve(strict=True), prive=True) as image:
        exiger(z.testzip() is None and len(z.namelist())==len(set(z.namelist())), "Pièces ambiguës")
        vierge = sha(image)
        zones = implantation(image)[0]
        banque=json.loads(z.read("banques-v2.json"))
        ancien=banque["original_apres"]
        exiger(banque["image"]==vierge and list(banque["banques"])==["v2-"+c for c in CAS],
               "Campagne OVMF ou image divergente")
        for cellule in banque["banques"].values():
            avant,apres=cellule["avant"],cellule["apres"]
            exiger(avant["fichier"]==ancien and all(avant["bases"][k]==apres["bases"][k] for k in ("PK","KEK","db","dbx")),
                   "Continuité des variables OVMF")
            ancien=apres["fichier"]
        esp=fat_files(image,geometry(image)["NOVAOS"],"NOVAOS")
        empreinte_elf=sha(esp["NOVAOS.ELF"])
        empreinte_pe=sha(esp["EFI/BOOT/BOOTX64.EFI"])
        epoques=set()
        defis=set()
        for cas in CAS:
            def lire(nom):
                return z.read(cas+"/"+nom)
            j=json.loads(lire("preuve.json"))
            d=json.loads(lire("mesure.json"))["constat"]
            a=j["autorite_6c"]
            exiger(a["admis"] == (cas in ("nominal","remplacement","flush")) and
                   j["signature_5q"] and j["entree_efi"] and j["keep_iommu_acquitte"],
                   "Admission ou chaîne EFI divergente")
            contrat=lire("contrat.bin")
            PUBLIC.verify(contrat[-64:],contrat[:-64])
            co=json.loads(contrat[288:-64])
            exiger(contrat[:16]==b"NOVA5Q-USB-V1!!!" and co["epoque"]==contrat[16:32].hex()
                   and sha(tables.canon(co))==contrat[128:160].hex() and co["image"]==j["image"]
                   and co["epoque"] not in epoques and j["statut_ebs"]==0 and j["entrees_bs_surveillees"]==43
                   and j["nova_start"] and j["tes"] and j["canaris_intacts"],"Chaîne du démarrage")
            epoques.add(co["epoque"])
            brut=lire("tables.bin")
            exiger(sha(brut)==j["tables_admission"]==j["tables_sha256"]==co["tables"],"Tables différentes")
            registre=tables.Registre(j["reserve"],co["rid"],co["epoque"])
            for p in co["ressources"]:
                registre.confirmer(p)
            tables.verif_tables(brut,dict(reserve=j["reserve"],unite=j["registres_entree"],rids=j["rids"]),registre)
            exiger(all(not any(j["compteurs_fin"][s].values()) for s in ("sata6c","interne"))
                   and not j["transferts_observes"]["vols"] and not j["transferts_observes"]["anomalies"],
                   "E/S interne ou transaction incertaine")
            if cas!="occupe":
                blob=lire("recu.bin")
                exiger(a["defi"] not in defis and len(bytes.fromhex(a["defi"]))==32,"Défi réutilisé")
                defis.add(a["defi"])
                try:
                    ident,w=decoder(blob,PUBLIC,domaine=DOMAINE)
                except InvalidSignature:
                    exiger(cas=="signature","Signature invalide")
                else:
                    exiger(cas!="signature","Reçu altéré déclaré authentique")
                    if cas=="rejeu":
                        exiger(blob==z.read("nominal/recu.bin") and ident["defi"].hex()!=a["defi"],"Rejeu non établi")
                    else:
                        exiger(ident["defi"].hex()==a["defi"] and ident["vm"].hex()==sha(uuid.UUID(a["vm"]).bytes)
                               and ident["boot"]==bytes.fromhex(co["epoque"])+bytes(16)
                               and w["route"]==0 and w["lun"]==0 and w["slot"]==d["controleur_initial"]["slots"][0]["slot"]
                               and w["log_lba"]*512==geometry(image)["NOVALOGS"][0]
                               and w["log_blocs"]*512==geometry(image)["NOVALOGS"][1]
                               and ident["elf"].hex()==empreinte_elf and ident["pe"].hex()==empreinte_pe
                               and ident["tables"].hex()==sha(brut) and ident["contrat5q"].hex()==sha(contrat)
                               and ident["prets"].hex()==sha(tables.canon(co["ressources"])) and ident["image"].hex()==j["image"]
                               and w["port"]==co["port"] and w["rid"]==co["rid"] and w["domaine"]==4
                               and w["generation"]==w["incarnation"]==1 and w["reservation"]==0
                               and [w[k]*512 for k in ("rapport","texte","sceau")]==[zones[i][0] for i in (0,1,4)],
                               "Portée du reçu")
                        if cas=="expire":
                            exiger(w["expiration_tsc"]==w["defi_tsc"]+1,"Échéance absente")
            if cas=="flush":
                exiger(d["panne_flush"] and len(d["ecritures"])==1 and d["fsync"]==0 and
                       j["historique_apres"][0][0]=="interrompu" and d["ecritures"][0][0]==zones[0][0]//512
                       and j["journal_natif"]["refus"] and b"NVQR " in lire("serie.log"),"Échec du FLUSH non contenu")
                lba,n=d["ecritures"][0]
                with image_ordinaire(initial.resolve(strict=True), prive=True) as coupe:
                    bloc=lire("0.bin")
                    exiger(1<=n<=4 and len(bloc)==512*n and sha(coupe)==d["sha256_avant"],"Écriture incomplète")
                    coupe[lba*512:(lba+n)*512]=bloc
                    p,t=zones[-1]
                    exiger(sha(coupe)==d["sha256_apres"] and not any(coupe[p:p+t]),"Marqueur présent ou autre secteur modifié")
                continue
            if cas!="nominal":
                attendu=sha(image) if cas=="occupe" else vierge
                exiger(d["sha256_avant"]==d["sha256_apres"]==attendu and not d["ecritures"]
                       and not d["lba_modifies"] and b"NVQR " in lire("serie.log"),"Refus et secours")
                if cas=="occupe":
                    exiger(j["historique_avant"][0][0]=="valide" and not a["admis"],"Occupation non établie")
                if cas=="remplacement":
                    exiger(j["revoque_avant_utilisation"] and d["sha256_clone_final"]==vierge and not any(j["compteurs_fin"]["clone6c"].values()),
                           "Substitution non refusée")
                continue
            exiger(b"NOVALOGS BOOT0001 | export verifie" in lire("serie.log") and d["nanosecondes_premier_write_derniere_relecture"]>0,
                   "Verdict nominal ou mesure absente")
            e=d["ecritures"]
            exiger(d["sha256_avant"]==vierge and e==d["relectures"] and d["fsync"]==len(e)>0
                   and e[-1]==[zones[-1][0]//512,1] and j["seconde_consommation_refusee"], "Durabilité")
            verifier_bot(d["commandes"], w["dernier_tag"], e)
            modifies=[]
            for i,(lba,n) in enumerate(e):
                p,t=lba*512,n*512
                bloc=lire(f"{i}.bin")
                exiger(1<=n<=4 and len(bloc)==t and any(a<=p and p+t<=a+b for a,b in zones),"Étendue")
                modifies.extend(lba+k for k in range(n) if image[p+512*k:p+512*(k+1)]!=bloc[512*k:512*(k+1)])
                image[p:p+t]=bloc
            exiger(modifies==d["lba_modifies"] and sha(image)==d["sha256_apres"],"Comparaison intégrale")
            rapport,fichiers=moderne("BOOT0001",{k:image[p:p+n] for k,(p,n) in zip(CAPACITES,zones)})
            exiger(rapport["session"]==co["epoque"] and d["fichiers"]=={k:dict(octets=len(v),sha256=sha(v))
                   for k,v in fichiers.items()}, "Fichiers exportés")
            fin=d["controleur_final"]
            debut=d["controleur_initial"]
            for dci in (w["dci_in"],w["dci_out"]):
                def endpoint(controleur):
                    return next(e for s in controleur["slots"] for e in s["endpoints"] if e["dci"]==dci)
                a_ep,b_ep=endpoint(debut),endpoint(fin)
                exiger(b_ep["dequeue"]==a_ep["dequeue"]+4*16*len(e) and b_ep["dcs"]!=b_ep["prochain_cycle"],
                       "Curseur ou prochain TRB de l'endpoint")
            exiger(fin["arrete"] and not fin["actif"] and not fin["interruptions_controleur"]
                   and fin["evenements"][0]["index"]-debut["evenements"][0]["index"]==8*len(e)
                   and j["compteurs_fin"]["usb5n"]["flush_operations"]-d["compteurs_remise"]["usb5n"]["flush_operations"]==len(e),
                   "Anneaux ou FLUSH")
        print(f"{len(epoques)} démarrages relus, cinq fichiers, support intégral et commandes BOT vérifiés")


if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("archiver","verifier"))
    cli.add_argument("source",type=Path)
    cli.add_argument("archive",type=Path)
    args=cli.parse_args()
    (archiver if args.action=="archiver" else verifier)(args.source,args.archive)
