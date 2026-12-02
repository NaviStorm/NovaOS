"""Rejeu hors ligne des listes et fonctions entièrement présentes dans les QR privés."""
import argparse
import ctypes as c
import json
from pathlib import Path
from prefixes import analyser


class Fonction(c.Structure):
    _fields_ = [("segment", c.c_uint16), ("bus", c.c_uint8), ("devfn", c.c_uint8),
                ("ident", c.c_uint32), ("classe", c.c_uint32), ("header", c.c_uint8),
                ("primaire", c.c_uint8), ("secondaire", c.c_uint8), ("dernier", c.c_uint8)]


class Donnee(c.Structure):
    _fields_ = [("p", c.c_char_p), ("n", c.c_size_t), ("statut", c.c_uint64)]


def listes(records):
    """Ne pas traiter une liste sans End Tag comme une réponse vide."""
    appels = []
    courant = None
    for r in records:
        if r["type"] in ("appel", "refus_initial"):
            courant = dict(appel=r, brut=b"", termine=False)
            appels.append(courant)
        elif courant is not None and r["type"] in ("descripteur", "fin_liste"):
            courant["brut"] += bytes.fromhex(r["brut"])
            if r["type"] == "fin_liste":
                courant["termine"] = True
                courant = None
        else:
            courant = None
    return appels


def relire(lib, pages):
    meta, _, doc = analyser(pages)
    regs = doc["enregistrements"]
    top = doc["topologie"]
    appels = listes(regs)
    racines = {r["index"]: r.get("valeur") for r in regs if r["type"] == "racine"}
    fonctions = (Fonction * len(top))()
    barres = {}
    sorties = []
    initiaux = []
    for i, f in enumerate(top):
        cfg = f["registres"]
        seg, bus, devfn = (int(s, 16) for s in f["bdf"].replace(".", "").split(":"))
        # BDF se termine par deux chiffres de device et un chiffre de fonction.
        busreg = cfg.get("18", 0)
        fonctions[i] = Fonction(seg, bus, (devfn >> 4)*8 + (devfn & 15), cfg.get("00", 0),
                                cfg.get("08", 0), f.get("type_entete", 255), busreg & 255,
                                (busreg >> 8) & 255, (busreg >> 16) & 255)
        if f.get("type_entete") == 1 and "18" not in cfg:
            fonctions[i].header = 255
    lib.demarrer(fonctions, len(top))
    racines_valides = set()
    for a in appels:
        r = a["appel"]
        if r["type"] == "refus_initial":
            if a["termine"]:
                initiaux.append(dict(capture=r["indicateur"], rejeu_liste=lib.liste_initiale(
                    a["brut"], len(a["brut"]), r["index"] != 0)))
        elif r["indicateur"]:
            id = r["contexte"]["ordinal"]
            if a["termine"] and racines.get(id) is not None and not int(r["statut_efi"], 16):
                cause = lib.racine(id, racines[id], a["brut"], len(a["brut"]))
                if not cause:
                    racines_valides.add(id)
                sorties.append(dict(racine=id, cause=cause))
        else:
            barres[r["contexte"]["ordinal"], r["index"]] = a
    lib.fin_racines()
    for i, f in enumerate(top):
        cfg = f["registres"]
        n = {0: 6, 1: 2}.get(f.get("type_entete"), 0)
        resultat = dict(bdf=f["bdf"])
        sorties.append(resultat)
        if f.get("racine") not in racines_valides:
            resultat["non_rejoue"] = "racine non admise"
            continue
        indices = [barres.get((f["ordinal"], j)) for j in range(n)]
        if len(cfg) != 16 or not n or any(not v or not (int(v["appel"]["statut_efi"], 16)
                                                          or v["termine"]) for v in indices):
            resultat["non_rejoue"] = "fonction incomplète"
            continue
        mots = (c.c_uint32 * 16)(*(cfg[f"{j*4:02x}"] for j in range(16)))
        vals = (Donnee * 6)()
        for j, v in enumerate(indices):
            vals[j] = Donnee(v["brut"], len(v["brut"]), int(v["appel"]["statut_efi"], 16))
        detail = c.c_uint16()
        refus = lib.fonction(i, f["racine"], mots, 65535, vals, c.byref(detail))
        resultat.update(etape=refus >> 16, cause=refus & 65535)
        if 13 <= resultat["etape"] <= 17:
            resultat.update(index_bar=detail.value >> 8, offset_pci=detail.value & 255)
    entrees = []
    for i in range(lib.nombre()):
        v = (c.c_uint64 * 11)()
        lib.entree(i, v)
        entrees.append(list(v))
    recouvrements = []
    for i, a in enumerate(entrees):
        for j, b in enumerate(entrees[:i]):
            if a[1] == b[1] == 0 and a[3] < b[3]+b[5] and b[3] < a[3]+a[5]:
                recouvrements.append(dict(a=i, b=j, parent=bool(lib.ancetre(i,j) or lib.ancetre(j,i))))
    lib.terminer()
    return dict(couverture=meta, initiaux=initiaux, parcours=sorties, entrees=entrees,
                recouvrements=recouvrements, listes_terminees=sum(a["termine"] for a in appels),
                appels_par_statut={s: sum(r["type"] == "appel" and r["statut_efi"] == s for r in regs)
                                   for s in sorted({r["statut_efi"] for r in regs if r["type"] == "appel"})})


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("bibliotheque", type=Path)
    cli.add_argument("pages", type=Path)
    args = cli.parse_args()
    lib = c.CDLL(str(args.bibliotheque.resolve()))
    lib.liste_initiale.argtypes = [c.c_char_p, c.c_size_t, c.c_bool]
    lib.racine.argtypes = [c.c_uint, c.c_uint, c.c_char_p, c.c_size_t]
    lib.demarrer.argtypes = [c.POINTER(Fonction), c.c_size_t]
    lib.demarrer.restype = lib.fin_racines.restype = lib.terminer.restype = None
    lib.fonction.argtypes = [c.c_size_t, c.c_uint, c.POINTER(c.c_uint32), c.c_uint32,
                             c.POINTER(Donnee), c.POINTER(c.c_uint16)]
    lib.fonction.restype = lib.racine.restype = lib.liste_initiale.restype = c.c_uint
    lib.entree.argtypes = [c.c_size_t, c.POINTER(c.c_uint64)]
    lib.entree.restype = None
    lib.ancetre.argtypes = [c.c_size_t, c.c_size_t]
    lib.ancetre.restype = c.c_bool
    lib.nombre.restype = c.c_size_t
    print(json.dumps(relire(lib, args.pages.read_text().splitlines()), indent=2))
