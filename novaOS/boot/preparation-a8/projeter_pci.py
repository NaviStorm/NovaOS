# SPDX-License-Identifier: MIT
"""Vérifier les projections publiques depuis les deux collectes privées, sans les recopier."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
import zipfile

A = Path(__file__).resolve().parent
sys.path.insert(0, str(A.parent / "collecte-pci"))
from prefixes import analyser


def exiger(ok):
    if not ok:
        raise ValueError("Collectes divergentes ou incomplètes")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def projection(archives, machine, nom):
    public = json.loads((A.parents[1]/"tests/fixtures/hardware"/nom/"inventaire.json").read_bytes())
    dossier = archives/"vtd-collecte-descripteurs"/machine
    meta, prefixe, qr = analyser((dossier/"pages.txt").read_text().splitlines())
    exiger(prefixe == (dossier/"prefixe.bin").read_bytes() and
           qr == json.loads((dossier/"prefixe.json").read_bytes()) and meta["pages_manquantes_base_1"])
    with zipfile.ZipFile(archives/"inventaires-vtd-20261201"/(nom+".zip")) as z:
        sommes = {n: h for h, n in (r.split() for r in z.read("SHA256SUMS").decode("utf-8-sig").splitlines())}

        def lire(n):
            b = z.read(n)
            exiger(sha(b) == sommes[n])
            return b

        def table(sig):
            b = lire("ACPI/"+sig+".bin")
            exiger(b[:4] == sig.encode() and sum(b)%256 == 0 and struct.unpack_from("<I",b,4)[0] == len(b))
            return b

        w = json.loads(lire("inventaire.json").decode("utf-8-sig"))
        d, m = table("DMAR"), table("MCFG")
    yield "# Toutes les valeurs sont hexadécimales. QR partiel SHA-256 " + sha(prefixe)
    yield "# DMAR " + sha(d) + " MCFG " + sha(m)
    base, seg, premier, dernier = struct.unpack_from("<QHBB",m,44)
    exiger(len(m)==60 and seg==premier==0)
    yield f"mcfg {base:x} {dernier:x}"
    i=48
    while i<len(d):
        t,n=struct.unpack_from("<HH",d,i)
        exiger(4<=n<=len(d)-i)
        if t in (0,1):
            exiger(d[i+6:i+8]==bytes(2))
            b=struct.unpack_from("<Q",d,i+8)[0]
            if t==1:
                fin=struct.unpack_from("<Q",d,i+16)[0]
                yield f"rmrr {b:x} {fin+1-b:x}"
            elif d[i+4]&1:
                yield f"defaut {b:x}"
            else:
                exiger(n==24 and d[i+17]==8 and d[i+21]==0)
                yield f"direct {b:x} {d[i+16]:x} {d[i+22]:x} {d[i+23]:x}"
        i+=n
    connus={f["adresse"]: f for f in public["pci"]}
    vus=set()
    for x in w["Topologie"]["Fonctions"]:
        if x["BusType"]!="PCI":
            continue
        p=x["PositionPCI"]
        a="{Segment:04x}:{Bus:02x}:{Device:02x}.{Fonction:x}".format(**p)
        f=connus[a]
        exiger(a not in vus and f["produit"]==x["Materiel"]["DEV"] and f["vendeur"]==x["Materiel"]["VEN"])
        vus.add(a)
        yield f"pci {a} "+(f["produit"]+f["vendeur"]+" "+f["classe"]+f["revision"]).lower()
        for r in x["Ressources"]["Liste"] or []:
            if r["Type"] in ("Memoire","Port"):
                b=int(r["Debut"])
                yield f"windows-{r['Type']} {a} {b:x} {int(r['Fin'])+1-b:x}"
    exiger(vus==set(connus))
    for x in qr["topologie"]:
        a=x["bdf"]
        mots=x["registres"]
        exiger(a in vus and list(mots)==[f"{4*i:02x}" for i in range(len(mots))])
        yield "qr "+a+" "+" ".join(f"{v:08x}" for v in mots.values())
    for x in qr["enregistrements"]:
        c=x.get("champs",{})
        if x["type"]!="descripteur" or c.get("espace")!=0 or not c.get("longueur"):
            continue
        exiger(c["translation_brute"]==0)
        k=x["contexte"]
        if k.get("protocole")=="racine":
            cle="racine"
        elif k.get("protocole")=="fonction":
            cle=f"efi {k['bdf']} {k['index_bar']:x}"
        else:
            continue  # copie de la liste racine du refus initial
        yield f"{cle} {c['minimum']:x} {c['longueur']:x}"


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archives",type=Path)
    cli.add_argument("--sortie",type=Path,help="Écrire uniquement dans un répertoire neuf au lieu de comparer")
    args=cli.parse_args()
    if args.sortie:
        args.sortie.mkdir()
    for machine,nom in (("MSI","msi-ge62-6qc"),("Dynabook","dynabook-tecra-a50-j")):
        brut=("\n".join(projection(args.archives,machine,nom))+"\n").encode()
        nom=machine.lower()+".pci"
        if args.sortie:
            (args.sortie/nom).write_bytes(brut)
        else:
            exiger(brut==(A/"rejeu_bar"/nom).read_bytes())
        print(nom,sha(brut))
