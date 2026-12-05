"""Reconstitution hors ligne, vérification SHA-256 et décodage sans accès matériel."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import sys

MAXIMUM = (1 << 20) + 16
CHUNK = 480
HEADER = struct.Struct("<BBHIQ")
NOMS = ("", "enumeration", "racine", "appel", "descripteur", "fin_liste",
        "refus", "fonction", "configuration_pci", "diagnostic", "parent", "refus_initial",
        "bilan_natif", "fonction_native", "unite_native")


def exiger(condition, message):
    if not condition:
        raise ValueError(message)


V2 = struct.Struct(">4sBBHHHII32s")
FORMATS = (800, 1200, 1800, 2250)


def decompresser(flux, taille):
    # Une trame ordinaire sans dictionnaire. Taille de sortie imposée même
    # si le compresseur a omis Frame_Content_Size. Pas de chaîne de trames.
    import ctypes as c
    exiger(16 <= taille <= MAXIMUM and 6 <= len(flux) < taille and
           flux[:4] == b"\x28\xb5\x2f\xfd" and not flux[4] & 0x1b, "En-tête Zstandard")
    if not flux[4] & 32:
        exiger(flux[5] <= 80, "Fenêtre Zstandard supérieure à 1 Mio")
    # Pas de recherche de dylib relative au dossier des photos.
    for nom in ("/opt/homebrew/opt/zstd/lib/libzstd.1.dylib",
                "/usr/local/opt/zstd/lib/libzstd.1.dylib",
                "/usr/local/lib/libzstd.1.dylib", "libzstd.so.1" if sys.platform.startswith("linux") else None):
        if nom:
            try:
                z = c.CDLL(nom)
                break
            except OSError:
                pass
    else:
        raise ValueError("libzstd absente | utiliser le lecteur avec Zstandard ou le mode QR brut")
    pointeur, nombre = c.c_void_p, c.c_size_t
    z.ZSTD_findFrameCompressedSize.argtypes = (pointeur,nombre)
    z.ZSTD_findFrameCompressedSize.restype = nombre
    z.ZSTD_getFrameContentSize.argtypes = (pointeur,nombre)
    z.ZSTD_getFrameContentSize.restype = c.c_ulonglong
    z.ZSTD_decompress.argtypes = (pointeur,nombre,pointeur,nombre)
    z.ZSTD_decompress.restype = nombre
    exiger(z.ZSTD_findFrameCompressedSize(flux,len(flux)) == len(flux) and
           z.ZSTD_getFrameContentSize(flux,len(flux)) in (taille,(1<<64)-1), "Trame ou longueur Zstandard")
    sortie = c.create_string_buffer(taille)
    exiger(z.ZSTD_decompress(sortie,taille,flux,len(flux)) == taille, "Décompression ou taille divergente")
    return sortie.raw


def page(ligne):
    if ligne.startswith("NVP2:"):
        # L'hexadécimal est uniquement le canal local Swift -> Python.
        s = ligne[5:]
        exiger(2*V2.size < len(s) <= 2*(V2.size+max(FORMATS)) and re.fullmatch("[0-9a-fA-F]+",s),
               "Transport local NVP2")
        bloc = bytes.fromhex(s)
        magic, codec, flags, i, n, pas, taille, brut, sha = V2.unpack_from(bloc)
        data = bloc[V2.size:]
        exiger(magic == b"NVP2" and not flags and codec in (0,1) and pas in FORMATS and
               16 <= brut <= MAXIMUM and 0 < taille <= brut and (taille < brut) == bool(codec) and
               n == (taille+pas-1)//pas and i < n and len(data) == min(pas,taille-i*pas),
               "Bornes ou format NVP2")
        return (2,sha,n,codec,pas,taille,brut),i,data
    m = re.fullmatch(r"NVP1:([0-9A-F]{64}):(0|[1-9][0-9]{0,3}):([1-9][0-9]{0,3}):([0-9A-F]{2,960})", ligne)
    exiger(m, "Page optique invalide")
    sha, index, total, contenu = m.groups()
    i, n, data = int(index), int(total), bytes.fromhex(contenu)
    exiger(0 <= i < n <= (MAXIMUM + CHUNK-1)//CHUNK and i*CHUNK+len(data)<=MAXIMUM and
           (len(data) == CHUNK or i == n-1), "Bornes de page")
    return (1,bytes.fromhex(sha),n,0,CHUNK,None,None),i,data


def assembler(lignes):
    pages = {}
    ident = None
    for ligne in lignes:
        exiger(len(ligne)<=4620, "Ligne optique trop longue")
        cle,i,data = page(ligne.strip())
        if ident is None:
            ident = cle
        exiger(ident == cle and pages.setdefault(i,data)==data, "Collectes mélangées ou page contradictoire")
    exiger(ident, "Aucune page optique")
    version,sha,n,codec,_,taille,brut = ident
    if len(pages)!=n:
        raise ValueError("Collecte incomplète | photos manquantes " +
                         ", ".join(str(i+1) for i in range(n) if i not in pages))
    flux = b"".join(pages[i] for i in range(n))
    exiger(version==1 or len(flux)==taille, "Taille optique divergente")
    data = decompresser(flux,brut) if codec else flux
    exiger(hashlib.sha256(data).digest()==sha, "SHA-256 divergent")
    return data


def champs_descripteur(data):
    tag=data[0]
    champs={"tag": f"{tag:02x}"}
    largeur={0x88:2, 0x87:4, 0x8a:8, 0x8b:8}.get(tag)
    if largeur:
        debut=8 if tag==0x8b else 6
        exiger(len(data)==(56 if tag==0x8b else 6+5*largeur), "Taille du descripteur adresse")
        champs.update(espace=data[3],flags=data[4],attributs=data[5])
        for nom in ("granularite","minimum","maximum","translation_brute","longueur"):
            champs[nom]=int.from_bytes(data[debut:debut+largeur],"little")
            debut+=largeur
    elif tag in (0x81,0x85,0x86):
        largeur=2 if tag==0x81 else 4
        noms=("base","longueur") if tag==0x86 else ("minimum","maximum","alignement","longueur")
        exiger(len(data)==4+largeur*len(noms),"Taille du descripteur mémoire")
        champs.update(attributs=data[3],unite_adresse=256 if tag==0x81 else 1)
        for i,nom in enumerate(noms):
            debut=4+largeur*i
            champs[nom]=int.from_bytes(data[debut:debut+largeur],"little")
    else:
        raise ValueError("Format descripteur hors version 1")
    return champs


def topologie(enregistrements):
    """Interprétation du seul en-tête PCI ; les lectures EFI en échec restent absentes."""
    fonctions = []
    fonction = None
    for r in enregistrements:
        if r["type"] == "fonction":
            fonction = {"ordinal": r["index"], "bdf": r.get("bdf"), "registres": {}}
            fonctions.append(fonction)
        elif fonction is not None and r["type"] == "parent":
            fonction["racine"] = r.get("valeur")
        elif fonction is not None and r["type"] == "configuration_pci" and "valeur" in r:
            fonction["registres"][f"{r['index']:02x}"] = r["valeur"]
    for f in fonctions:
        reg = f["registres"]
        if "00" in reg:
            f["vendeur"], f["peripherique"] = reg["00"] & 0xffff, reg["00"] >> 16
        if "08" in reg:
            f["revision"], f["classe"] = reg["08"] & 0xff, reg["08"] >> 8
        if "0c" not in reg:
            continue
        entete = reg["0c"] >> 16 & 127
        f["type_entete"] = entete
        if entete == 0 and "2c" in reg:
            f["sous_vendeur"], f["sous_systeme"] = reg["2c"] & 0xffff, reg["2c"] >> 16
        if entete == 1:
            f["pont"] = {nom: reg.get(offset) for nom, offset in (
                ("bus", "18"), ("io_bas_et_statut", "1c"), ("memoire", "20"),
                ("prefetchable", "24"), ("prefetch_base_haute", "28"),
                ("prefetch_limite_haute", "2c"), ("io_haut", "30"))}
        nombre = {0: 6, 1: 2}.get(entete, 0)
        barres = []
        index = 0
        while index < nombre:
            offset = 16 + 4 * index
            valeur = reg.get(f"{offset:02x}")
            bar = {"dword": index, "offset": offset, "bas": valeur}
            barres.append(bar)
            index += 1
            if valeur is None:
                # La largeur de ce BAR est inconnue ; le DWORD suivant pourrait être sa partie haute.
                bar["type"] = "lecture_indisponible"
                break
            if valeur & 1:
                bar.update(type="io", base_pci=valeur & ~3)
                continue
            typ = valeur >> 1 & 3
            bar["type"] = ("memoire32", "memoire_sous_1M", "memoire64", "reserve")[typ]
            bar["prefetchable"] = bool(valeur & 8)
            if typ == 2:
                haut = reg.get(f"{offset+4:02x}") if index < nombre else None
                bar["haut"] = haut
                if haut is not None:
                    bar["base_pci"] = (haut << 32) | (valeur & ~15)
                index += 1
            elif typ != 3:
                bar["base_pci"] = valeur & ~15
        f["barres_configuration"] = barres
    return fonctions


def decoder(brut, *, transport="QR"):
    exiger(16 <= len(brut) <= MAXIMUM and brut[:8] == b"NVPCID01", "En-tête de collecte")
    taille, perte = struct.unpack_from("<II", brut, 8)
    exiger(taille == len(brut) and perte in (0, 1), "Longueur de collecte")
    sortie = decoder_enregistrements(brut, taille)
    doc=dict(schema="NovaOS/PCI/1", sha256=hashlib.sha256(brut).hexdigest(), topologie=topologie(sortie),
             octets=taille, budget_epuise=bool(perte), entete=brut[:16].hex(), enregistrements=sortie)
    debut=next((i for i,r in enumerate(sortie) if r["type"]=="bilan_natif"),None)
    if debut is not None:
        annexe=sortie[debut:]
        b=annexe[0]
        b["mode"]=transport
        fs=[r for r in annexe if r["type"]=="fonction_native"]
        us=[r for r in annexe if r["type"]=="unite_native"]
        exiger(len(fs)==b["fonctions"] and len(us)==b["unites"] and annexe==[b,*fs,*us],
               "Annexe native incomplète ou désordonnée")
        exiger(len({r["bdf"] for r in fs})==len(fs),"BDF natif dupliqué")
        exiger(b["veto"] or all(r["indicateur"]==0 for r in fs),"Refus sans veto")
        exiger(not (b["veto"] or b["indicateur"]) or not any(r["indicateur"]==0 for r in us),
               "Admission contradictoire")
        doc.update(schema="NovaOS/PCI/1+natif1",sha256_efi=hashlib.sha256(prefixe_efi(brut,b)).hexdigest())
    return doc


def prefixe_efi(brut,bilan):
    n=bilan["octets_efi"]
    return brut[:8]+struct.pack("<I",n)+brut[12:n]


def natif(r,kind,cause,index,adresse,data,pos):
    # Les textes proviennent des motifs constants du lecteur. Aucune
    # interprétation de ces observations comme autorisation matérielle.
    r.pop("statut_efi")
    r["champ_natif"]=f"{adresse:016x}"
    if kind==12:
        exiger(index==1 and cause<=1 and len(data)>=16,"Version du bilan natif")
        fin,n,m,v,a=struct.unpack_from("<IIIHH",data)
        exiger(fin==pos and len(data)==16+v+a,"Frontière EFI ou longueur du bilan")
        r.update(octets_efi=fin,fonctions=n,unites=m,retraits=adresse,retrait_incertain=bool(cause),
                 veto=data[16:16+v].decode(),arret=data[16+v:].decode())
    elif kind==13:
        exiger(not index and cause<=2 and adresse<1<<32 and len(data)>=10,"Fonction native")
        ident,classe,n=struct.unpack_from("<IIH",data)
        exiger(10+n<=len(data) and (len(data)-10-n)%6==0 and bool(n)==bool(cause),"Motif ou mots ECAM")
        mots=[{"offset":p,"brut":f"{x:08x}"} for p,x in struct.iter_unpack("<HI",data[10+n:])]
        exiger(all(m["offset"]<=4092 and m["offset"]%4==0 for m in mots) and
               (cause!=2 or not mots),"Offset ECAM ou fonction non lue")
        r.update(bdf=f"{adresse>>16:04x}:{adresse>>8&255:02x}:{adresse>>3&31:02x}.{adresse&7}",
                 ident_efi=f"{ident:08x}",classe_efi=f"{classe:08x}",mots=mots,
                 resultat=("observation_locale","refus","sans_observation")[cause],motif=data[10:10+n].decode())
    else:
        exiger(cause<=1 and (len(data)>0 if cause else len(data)==28),"Verdict DRHD")
        r.update(segment=index,base=f"{adresse:016x}")
        if cause:
            r["refus"]=data.decode()
        else:
            r["lecture_passive"]=dict(zip(("VER","CAP","ECAP","GSTS","FSTS"),struct.unpack("<IQQII",data)))


def decoder_enregistrements(brut, taille):
    """Décode les TLV jusqu'à une frontière vérifiée par l'appelant."""
    sortie = []
    contexte = {}
    annexe = False
    pos = 16
    while pos < taille:
        exiger(taille-pos >= HEADER.size, "En-tête tronqué")
        kind, cause, index, n, statut = HEADER.unpack_from(brut, pos)
        pos += HEADER.size
        exiger(0 < kind < len(NOMS) and n <= taille-pos, "Enregistrement hors limites")
        data = brut[pos:pos+n]
        pos += n
        r = dict(type=NOMS[kind], index=index, indicateur=cause, statut_efi=f"{statut:016x}", brut=data.hex())
        if kind>=12:
            exiger((kind==12)!=annexe,"Ordre de l'annexe native")
            annexe=True
            natif(r,kind,cause,index,statut,data,pos-n-HEADER.size)
            sortie.append(r)
            continue
        exiger(not annexe,"Donnée EFI après le bilan natif")
        if kind in (1,9,11): contexte={}
        if kind in (2,7): contexte={"protocole":"racine" if kind==2 else "fonction", "ordinal":index}
        if kind==11: contexte={"source":"refus_initial","liste":"racine" if index else "BAR"}
        if kind==3: contexte["appel"]="Configuration" if cause else "GetBarAttributes"
        if kind==3 and not cause: contexte["index_bar"]=index
        if kind==4:
            exiger(n>=3 and int.from_bytes(data[1:3],"little")==n-3,"Longueur ACPI")
            r["champs"]=champs_descripteur(data)
        if kind == 7 and n == 32:
            seg,bus,dev,fn = struct.unpack("<4Q",data)
            r["bdf"] = f"{seg:04x}:{bus:02x}:{dev:02x}.{fn}"
            contexte["bdf"]=r["bdf"]
        elif kind == 9:
            exiger(n == 136 and data[:8] == b"NVPCIR02", "Diagnostic historique invalide")
            r["modele"] = data[12:76].split(b"\0",1)[0].decode("ascii")
            r["etape"],r["detail"],r["segment"],r["bus"],r["devfn"],r["statut_normaliseur"],r["pciexbar"],r["mchbar"]=struct.unpack_from("<HHHBBQQQ", data,88)
            r["cause_normaliseur"]=data[123]
        elif kind in (1,2,3,8,10) and n:
            r["valeur"] = int.from_bytes(data,"little")
        if contexte: r["contexte"]=contexte.copy()
        sortie.append(r)
    return sortie


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("sortie",type=Path)
    cli.add_argument("--depuis-json",type=Path,help="Vérifier et restituer NVPCID01 depuis le rapport")
    args=cli.parse_args()
    if args.depuis_json:
        doc=json.loads(args.depuis_json.read_text())
        data=bytearray.fromhex(doc["entete"])
        for r in doc["enregistrements"]:
            brut=bytes.fromhex(r["brut"])
            data+=HEADER.pack(NOMS.index(r["type"]),r["indicateur"],r["index"],len(brut),int(r.get("champ_natif",r.get("statut_efi")),16))
            data+=brut
            exiger(len(data)<=MAXIMUM,"Rapport trop grand")
        exiger(decoder(data)==doc,"Rapport modifié")
        with os.fdopen(os.open(args.sortie,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),"wb") as f:
            f.write(data)
        return
    doc=decoder(assembler(iter(lambda:sys.stdin.readline(4621),"")))
    with os.fdopen(os.open(args.sortie,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),"w") as f:
        json.dump(doc,f,indent=2,ensure_ascii=False)
        f.write("\n")


if __name__=="__main__":
    main()
