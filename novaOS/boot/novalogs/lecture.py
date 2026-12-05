"""Lecture seule et extraction privée des rapports NOVALOGS sous macOS."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import zlib

if __name__ == "nova_diagnostics.lecture":
    from nova_diagnostics.relire import decoder, MAXIMUM
else:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "collecte-pci"))
    from relire import decoder, MAXIMUM

BLOC = 512
ANCIEN = {"rapport.json": 2048, "JOURNAL.TXT": 1024, "VALIDES.SHA": BLOC}
CHARGES = ("RAPPORT.JSON", "JOURNAL.TXT", "COLLECTE.BIN")
# Capacités des fichiers préalloués du profil, tailles effectives dans le manifeste.
CAPACITES = dict(zip(CHARGES, (32768, 65536, ((MAXIMUM + 511) // 512) * 512)))
CAPACITES.update({"MANIFEST.JSON": 2048, "SHA256SUMS": BLOC})
DIR = os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY


def exiger(test, raison):
    if not test:
        raise ValueError(raison)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def somme(nom, data):
    return (sha(data) + "  " + nom + "\n").encode("ascii")


def json_strict(data):
    def objet(paires):
        obj = dict(paires)
        exiger(len(obj) == len(paires), "Champ JSON dupliqué")
        return obj
    def nombre_invalide(valeur):
        raise ValueError("Nombre JSON non fini")
    return json.loads(data.decode("utf-8"), object_pairs_hook=objet, parse_constant=nombre_invalide)


def contenu(fd, nom, taille):
    avant = os.stat(nom, dir_fd=fd, follow_symlinks=False)
    exiger(stat.S_ISREG(avant.st_mode) and avant.st_size == taille, "Type ou taille de " + nom)
    desc = os.open(nom, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
    with os.fdopen(desc, "rb") as f:
        s = os.fstat(desc)
        exiger(os.path.samestat(avant, s) and stat.S_ISREG(s.st_mode) and s.st_size == taille,
               "Fichier remplacé pendant l'ouverture de " + nom)
        data = f.read(taille + 1)
        exiger(len(data) == taille, "Lecture courte de " + nom)
        return data


def historique(blocs):
    rapport, texte, sceau = (blocs[k] for k in ANCIEN)
    attendu = somme("rapport.json", rapport) + somme("JOURNAL.TXT", texte)
    exiger(sceau == attendu.ljust(511, b" ") + b"\n", "Sceau historique divergent")
    doc = json_strict(rapport)
    exiger(isinstance(doc, dict), "Rapport JSON historique")
    fichiers = {"rapport.json": rapport, "JOURNAL.TXT": texte}
    if doc.get("schema") == "NovaOS/PCI/1":
        taille = doc.get("octets")
        exiger(type(taille) is int and 16 <= taille <= MAXIMUM, "Taille de la collecte")
        flux = zlib.decompressobj()
        packed = doc.get("zlib_base64")
        exiger(isinstance(packed, str), "Encodage de collecte absent")
        raw = flux.decompress(base64.b64decode(packed, validate=True), taille + 1)
        exiger(len(raw) == taille and flux.eof and not flux.unused_data and not flux.unconsumed_tail
               and sha(raw) == doc.get("sha256"), "Collecte compressée divergente")
        decoder(raw)
        fichiers["COLLECTE.BIN"] = raw
    fichiers["VALIDES.SHA"] = sceau
    return doc, fichiers


def moderne(slot, blocs):
    manifest = blocs["MANIFEST.JSON"].rstrip(b" ")
    meta = json_strict(manifest)
    exiger(isinstance(meta, dict) and meta.get("format") == "NovaOS/NOVALOGS/2"
           and meta.get("slot") == slot and isinstance(meta.get("session"), str)
           and re.fullmatch("[0-9a-f]{32}", meta["session"]) and int(meta["session"], 16),
           "Identité du manifeste")
    tailles = meta.get("octets")
    exiger(isinstance(tailles, dict) and set(tailles) == set(CHARGES), "Liste des fichiers")
    fichiers = {}
    for nom in CHARGES:
        n = tailles[nom]
        maximum = MAXIMUM if nom == "COLLECTE.BIN" else CAPACITES[nom]
        exiger(type(n) is int and 0 < n <= maximum, "Taille de " + nom)
        data = blocs[nom]
        exiger(not any(data[n:]), "Queue non vierge de " + nom)
        fichiers[nom] = data[:n]
    fichiers["MANIFEST.JSON"] = manifest
    lignes = b"".join(somme(nom, data) for nom, data in fichiers.items())
    exiger(blocs["SHA256SUMS"] == lignes.ljust(BLOC, b" "), "Marqueur SHA256SUMS divergent")
    doc = json_strict(fichiers["RAPPORT.JSON"])
    exiger(isinstance(doc, dict) and doc.get("session") == meta["session"], "Session contradictoire")
    fichiers["JOURNAL.TXT"].decode("utf-8")
    decoder(fichiers["COLLECTE.BIN"])
    fichiers["SHA256SUMS"] = lignes
    return doc, fichiers


def lire(racine, slot):
    exiger(re.fullmatch("BOOT[0-9]{4}", slot), "Nom de rapport")
    fd = os.open(slot, DIR, dir_fd=racine)
    try:
        # Ne jamais ouvrir de chemin issu du JSON ou du contenu d'un marqueur.
        entrees = os.listdir(fd)
        noms = {n.upper(): n for n in entrees if n.isascii()}
        exiger(len(noms) == sum(n.isascii() for n in entrees), "Noms de fichiers ambigus")
        formats = [f for f in (ANCIEN, CAPACITES) if all(n.upper() in noms for n in f)]
        exiger(len(formats) == 1, "Format absent ou ambigu")
        fmt, = formats
        marqueur = "VALIDES.SHA" if fmt is ANCIEN else "SHA256SUMS"
        avant = contenu(fd, noms[marqueur.upper()], BLOC)
        blocs = {n: contenu(fd, noms[n.upper()], t) for n, t in fmt.items() if n != marqueur}
        blocs[marqueur] = contenu(fd, noms[marqueur.upper()], BLOC)
        exiger(blocs[marqueur] == avant, "Publication en cours")
        if not any(avant):
            return ("interrompu" if any(any(b) for b in blocs.values()) else "libre"), {}, {}
        doc, fichiers = historique(blocs) if fmt is ANCIEN else moderne(slot, blocs)
        return "valide", doc, fichiers
    finally:
        os.close(fd)


def extraire(destination, fichiers):
    destination.mkdir(mode=0o700, exist_ok=False)
    crees = []
    try:
        for nom, data in fichiers.items():
            path = destination / nom
            with os.fdopen(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "wb") as f:
                crees.append(path)
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
    except BaseException:
        for p in crees:
            p.unlink()
        destination.rmdir()
        raise


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("verifier", "extraire", "analyser"))
    p.add_argument("volume", type=Path)
    p.add_argument("--boot", help="BOOT0001, etc.")
    p.add_argument("--sortie", type=Path, help="Nouveau dossier privé hors du volume")
    a = p.parse_args()
    if a.action == "extraire":
        if not a.boot or not a.sortie:
            p.error("--boot et --sortie requis")
        dest = a.sortie.resolve()
        exiger(a.volume.resolve() not in (dest, *dest.parents), "Extraction sur le volume source")
    elif a.sortie:
        p.error("--sortie est réservé à extraire")
    fd = os.open(a.volume, DIR)
    erreurs = 0
    try:
        slots = [a.boot] if a.boot else sorted(n for n in os.listdir(fd) if re.fullmatch("BOOT[0-9]{4}", n))
        exiger(slots, "Aucun emplacement BOOT")
        for slot in slots:
            try:
                etat, doc, fichiers = lire(fd, slot)
                resultat = dict(rapport=slot, etat=etat)
                if etat == "interrompu" or (etat != "valide" and a.action != "verifier"):
                    erreurs += 1
                if etat == "valide":
                    resultat["octets"] = {n: len(b) for n, b in fichiers.items()}
                    if a.action == "extraire":
                        extraire(dest, fichiers)
                    if a.action == "analyser":
                        resultat["diagnostic"] = doc
                        if fichiers.get("COLLECTE.BIN"):
                            resultat["pci"] = decoder(fichiers["COLLECTE.BIN"], transport="NOVALOGS")
            except (ValueError, KeyError, OSError, zlib.error, RecursionError) as err:
                erreurs += 1
                resultat = dict(rapport=slot, etat="refus", motif=str(err))
            print(json.dumps(resultat, ensure_ascii=True))
    finally:
        os.close(fd)
    return int(bool(erreurs))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError) as exc:
        sys.exit(str(exc))
