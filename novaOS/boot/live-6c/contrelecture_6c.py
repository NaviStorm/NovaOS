"""Archive publique sur liste fermée et contre-lecture hors VM avec la seule clé publique."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import tempfile
import uuid
import zipfile

from recu import decoder, Session, exiger

BOOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BOOT / "diagnostic-5q"))
from preuves import Registre, activite, anonymiser, canon, signe, source_usb, verif_tables

PUBLIC = (BOOT / "diagnostic-5m/autorite-laboratoire.pub").read_bytes()
NOMS = ("preuve.json", "contrat.bin", "tables.bin", "cpu.log", "recu6c.bin",
        "rapport.json", "JOURNAL.TXT", "VALIDES.SHA")
TRACES = (b"usb_xhci_xfer_", b"usb_xhci_slot_address ", b"usb_msd_cmd_", b"usb_port_detach ",
          b"vtd_dmar_fault ", b"pci_nvme_io_cmd", b"ide_bus_exec_cmd")
def empreinte(data):
    return sha256(data).hexdigest()


def archiver(destination, cellules):
    with zipfile.ZipFile(destination, "x") as z:
        for cellule in cellules:
            nom, chemin = cellule.split("=", 1)
            exiger(re.fullmatch(r"[a-z0-9-]+", nom), "Nom de cellule")
            source = Path(chemin)
            fichiers = {n: (source/n).read_bytes() for n in NOMS if (source/n).is_file()}
            lignes = (source/"trace.log").read_bytes().splitlines(keepends=True)
            fichiers["usb.log"] = anonymiser(b"".join(l for l in lignes if l.startswith(TRACES)))
            for n, data in fichiers.items():
                item = zipfile.ZipInfo(nom+"/"+n, (2000,1,1,0,0,0))
                item.external_attr = 0o100644 << 16
                z.writestr(item, data, zipfile.ZIP_DEFLATED, compresslevel=9)


def secteur(data):
    corps, sep, h = data.rstrip().rpartition(b"\nsha256 ")
    return len(data)==512 and sep and h==empreinte(corps+b"\n").encode()


def verifier_cellule(lire, noms, travail):
    j = json.loads(lire("preuve.json"))
    a = j["autorite_6c"]
    cas = a["cas"]
    remis = a["admis"]
    succes = remis and cas!="retrait-apres-bail"
    ferme = cas=="coupure"
    exiger(remis==(cas in ("nominal","coupure","retrait-apres-bail")), "Admission inattendue")
    if cas=="retrait-apres-bail":
        exiger(j["revoque_avant_utilisation"] and j["seconde_consommation_refusee"],"Révocation tardive absente")
    exiger(j["tes"] and j["canaris_intacts"] and j["nova_start"] and j["keep_iommu_acquitte"]
           and j["statut_ebs"]==0, "Chaîne ou protections")
    for d in ("sata6c","interne"):
        exiger(j["compteurs_fin"][d]==j["compteurs_avant"][d] and
               not any(j["compteurs_fin"][d].values()), "E/S interne")
    if "clone6c" in j["compteurs_fin"]:
        exiger(not any(j["compteurs_fin"]["clone6c"].values()), "E/S sur le clone")
    cpu = lire("cpu.log").decode().splitlines()
    marqueurs = [l for l in cpu if l.startswith("marqueur")]
    exiger(marqueurs==[f"marqueur cpu=0 cellule={c} valeur={v}" for c,v in
                       [(27,1),(27,2),(29,1),(27,3)]]
           and all(l=="initialise" or l in marqueurs or re.fullmatch(r"vcpu observe=\d+",l) for l in cpu),
           "Témoin TCG ou écriture de table par un vCPU")
    n = j.get("vcpu_qmp",1)
    if n>1:
        exiger({l for l in cpu if l.startswith("vcpu")}=={f"vcpu observe={i}" for i in range(n)}, "vCPU")
    logs = lire("usb.log").decode().splitlines()
    exiger(not any(l.startswith(("vtd_dmar_fault","pci_nvme_io_cmd","ide_bus_exec_cmd")) for l in logs),
           "Commande interne ou faute VT-d")
    activ = activite(logs)
    for champ in ("anomalies","asyncs","termines","maximum","vols","luns","adresses"):
        exiger(canon(activ[champ])==canon(j["transferts_observes"][champ]), "Trace USB "+champ)
    contrat = lire("contrat.bin")
    exiger(contrat[:16]==b"NOVA5Q-USB-V1!!!" and signe(contrat,PUBLIC,travail), "Signature du contrat 5Q")
    co = json.loads(contrat[288:-64])
    exiger(canon(co)==contrat[288:-64] and co["epoque"]==contrat[16:32].hex()
           and co["pe"]==contrat[64:96].hex() and co["esp"]==contrat[32:64].hex()
           and empreinte(canon(co))==contrat[128:160].hex() and co["image"]==j["image"]
           and co["reste"]=="réemploi et export natif interdits", "Identités ou portée 5Q")
    chemin=co["source"]
    partitions=[x for x in chemin if x[0]=="partition"]
    exiger(len(partitions)==1 and source_usb(chemin,co["rid"],partitions[0])==co["port"], "Origine 5Q")
    tables = lire("tables.bin")
    exiger(empreinte(tables)==co["tables"]==j["tables_admission"]==j["tables_sha256"], "Tables altérées")
    registre = Registre(j["reserve"],co["rid"],co["epoque"])
    for pret in co["ressources"]:
        registre.confirmer(pret)
    exiger(registre.loans==j["prets"] and co["domaines"]==j["rids"], "Baux de pages")
    verif_tables(tables,dict(reserve=j["reserve"],unite=j["registres_entree"],rids=j["rids"]),registre)
    rel = j["remise_firmware"]
    exiger(rel==a["liberation"] and rel[0]==0x31434553424f4e and rel[1]==rel[2]>0 and
           rel[1]==j["etapes"]["demande_native"]["achevees"],"Remise post-EBS")
    io = j["journal_natif"]
    exiger(not io["refus"] and not io["secteur_hors_zone_modifie"], "Confinement du média")
    nb = 1 if ferme else 4 if succes else 0
    exiger(j["ecritures_natives"]==len(io["ecritures"])==io["synchronisations"]==nb
           and sum(q for _,q in io["ecritures"])*512==io["octets_usb"], "Écritures ou FLUSH")
    if "recu6c.bin" in noms:
        blob=lire("recu6c.bin")
        exiger(signe(blob,PUBLIC,travail)==(cas!="signature"), "Signature du reçu 6C")
        if cas!="signature":
            class Publique:
                def verify(self,sig,corps):
                    exiger(signe(corps+sig,PUBLIC,travail),"Signature Ed25519")
            dig, w=decoder(blob,Publique())
            meme = dig["boot"][:16].hex()==co["epoque"]
            exiger(meme==(cas!="rejeu"), "Époque rejouée")
            if meme:
                exiger(dig["vm"]==sha256(uuid.UUID(a["vm"]).bytes).digest() and dig["defi"].hex()==a["defi"]
                       and dig["contrat5q"].hex()==empreinte(contrat) and dig["pe"].hex()==co["pe"]
                       and dig["prets"].hex()==empreinte(canon(registre.loans)) and dig["tables"].hex()==empreinte(tables)
                       and dig["image"].hex()==j["image"] and w["rid"]==co["rid"] and w["port"]==co["port"]
                       and w["domaine"]==4 and w["generation"]==w["incarnation"]==1 and w["lun"]==0,
                       "Substitution de la portée signée")
                if cas=="expire":
                    exiger(w["expiration_tsc"]==w["defi_tsc"]+1,"Échéance du cas négatif")
            if succes:
                portees=[[w["texte"],1],[w["texte"]+1,1],[w["rapport"],4],[w["sceau"],1]]
                exiger(portees[:nb]==io["ecritures"] and [[p*512,k*512] for p,k in portees]==a["zones"],
                       "Secteurs hors reçu")
                for p,k in portees:
                    exiger(w["log_lba"]<=p<p+k<=w["log_lba"]+w["log_blocs"]<=w["blocs"],"Partition")
                session=Session(dig["vm"],dig["boot"],dig["media"],dig["defi"],10,delivre=True)
                session.prendre(blob,Publique(),dig,w,w["defi_tsc"],1)
                try:
                    session.prendre(blob,Publique(),dig,w,w["defi_tsc"],2)
                except ValueError:
                    pass
                else:
                    raise ValueError("Seconde consommation")
                exiger(j["seconde_consommation_refusee"],"Témoin du rejet en VM/banc")
    else:
        exiger(cas in ("absent","clone","substitution","lecture-seule","sature","partition-absente","fat-corrompue"),"Pièce 6C manquante")
    if succes:
        rapport, texte, sceau = (lire(n) for n in ("rapport.json","JOURNAL.TXT","VALIDES.SHA"))
        exiger(secteur(texte[:512]), "Préfixe déchiré")
        if ferme:
            exiger(j["extinction_pendant_ecriture"] and not j["commande_pendante"]["acquittee"]
                   and not any(rapport+texte[512:]+sceau), "Coupure non démontrée")
        else:
            r=json.loads(rapport)
            exiger(r["schema"]=="novaos.live/6c.2" and r["architecture"]=="x86_64" and r["pages_libres_init"]>0,"Schéma et mémoire du journal")
            cal=j["calibrage_noyau"]
            exiger(all(r["apic"][k]==cal[i] for k,i in (("reference_hz",5),("tsc_hz",11),("lapic_hz",12),("mesure_us",13),("irq_locales",15),("code",4))),"Calibrage différent du témoin mémoire")
            exiger(secteur(texte[512:]) and sceau.rstrip().decode()==
                   f"{empreinte(rapport)}  rapport.json\n{empreinte(texte)}  JOURNAL.TXT"
                   and r["complet"] and r["demarrage"]==co["epoque"] and r["image_sha256"]==j["image"]
                   and r["cpu"]==n and len(r["apic_id"])==n and r["ordonnanceur"]
                   and j["jalons_noyau"]==r["jalons"] and any(l.endswith(f"refus=R{r['refus']:02}") for l in j["terminal_serie"]),
                   "Journal, sceau ou témoins noyau")
    return j,co["epoque"]


def verifier(fichier):
    epoques=set()
    suite=None
    with zipfile.ZipFile(fichier) as z, tempfile.TemporaryDirectory() as d:
        noms=z.namelist()
        exiger(len(set(noms))==len(noms) and z.testzip() is None,"Archive invalide")
        for cellule in sorted({n.split("/")[0] for n in noms}):
            pieces={n.split("/")[1] for n in noms if n.startswith(cellule+"/")}
            lire=lambda p: z.read(cellule+"/"+p)
            exiger(pieces<=set(NOMS)|{"usb.log"}, "Pièce hors liste")
            j,epoque=verifier_cellule(lire,pieces,Path(d))
            exiger(epoque not in epoques,"Deux démarrages de même époque")
            epoques.add(epoque)
            if cellule.startswith("serie-"):
                if suite is not None:
                    exiger(j["historique_avant"]==suite,"Historique perdu entre démarrages")
                suite=j["historique_apres"]
            print(cellule, j["autorite_6c"]["cas"], j["ecritures_natives"], "écriture(s)")
        if suite is not None:
            exiger([s[0] for s in suite].count("interrompu")==1 and
                   all(s[0]!="libre" for s in suite),"Saturation ou récupération")
    return len(epoques)


def temoin_lecteurs(archive, destination):
    """Reconstituer le CD témoin depuis les preuves de chaque boot, sans lire le FAT à vérifier."""
    with zipfile.ZipFile(archive) as source, zipfile.ZipFile(destination,"x") as z:
        for i in range(1,9):
            d=f"serie-{i}/"
            j=json.loads(source.read(d+"preuve.json"))
            exiger(j["ecritures_natives"] in (1,4),"Réservation non exercée")
            for nom in ("rapport.json","JOURNAL.TXT","VALIDES.SHA"):
                item=zipfile.ZipInfo(f"BOOT{i:04d}/{nom}",(2000,1,1,0,0,0))
                z.writestr(item, source.read(d+nom),zipfile.ZIP_DEFLATED)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    actions=cli.add_subparsers(dest="action",required=True)
    a=actions.add_parser("archiver")
    a.add_argument("sortie",type=Path)
    a.add_argument("cellules",nargs="+")
    t=actions.add_parser("temoin-lecteurs")
    t.add_argument("archive",type=Path)
    t.add_argument("sortie",type=Path)
    v=actions.add_parser("verifier")
    v.add_argument("archive",type=Path)
    args=cli.parse_args()
    if args.action=="verifier":
        print(verifier(args.archive),"démarrages vérifiés")
    elif args.action=="temoin-lecteurs":
        temoin_lecteurs(args.archive,args.sortie)
    else:
        archiver(args.sortie,args.cellules)
