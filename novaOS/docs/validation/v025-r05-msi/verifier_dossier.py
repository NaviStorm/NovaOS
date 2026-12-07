# SPDX-License-Identifier: MIT
"""Contrôles croisés sans VM / Offline consistency checks."""
from pathlib import Path
import json
import re
import hashlib
from zipfile import ZipFile

D = Path(__file__).resolve().parent


def check(ok, message):
    if not ok:
        raise ValueError(message)


def read(name):
    return json.loads((D / name).read_bytes())


def bank(record):
    a, b = (record[k]["bases"] for k in ("avant", "apres"))
    check(a == b and {"PK", "KEK", "db", "dbx"} <= a.keys(), "UEFI")


def regression(q):
    r = read("comparaison-r05.json")
    abandon = read("refus-chemin.json")
    bank(abandon["precedent"]["banque"])
    check(abandon["copie_supprimee"] and r["copie_supprimee"]
          and r["original"] == abandon["original"] == q["original"]
          and r["firmware"] == abandon["firmware"] == q["firmware"], "Originaux R05")
    precedent = r["original"]
    for nom in ("court", "precedent-16384", "temoin-16384", "corrige-16384"):
        cas = r[nom]
        b = cas["banque"]
        bank(b)
        check(b["avant"]["fichier"] == precedent, "Continuité du magasin")
        precedent = b["apres"]["fichier"]
        check(cas["ram_mio"] == (384 if nom == "court" else 16384), nom)
        check(cas["entree"] == cas["sortie"] and set(cas["entree"]) ==
              {"media1", "interne", "temoin_nvme"} and
              all(s["wr_bytes"] == 0 for s in cas["entree"].values()), nom)
        check(hashlib.sha256((D / f"r05-{nom}.png").read_bytes()).hexdigest()
              == cas["capture"], nom)
        s = "\n".join(cas["lignes"])
        check("VSEC NVIDIA" in s, "Veto GM107")
        if nom == "temoin-16384":
            check("Etape SMP 2" in s and "motif=delai SMP" in s and "en_ligne=0x1" in s
                  and "refus=R05" in s and "R05LAB fin=" not in s, nom)
            continue
        check("A8 VERDICT PASSIF OK" in s and "A8 CPU en ligne 000f / 4" in s
              and "A8 Pilotes actifs 0" in s, nom)
        ancien = nom == "precedent-16384"
        check(f"R05LAB fin={996 if ancien else 4999} " in s, nom)
        for p in ("fed91000", "fed90000"):
            check("R05LAB " + p + (" Err(" if ancien else " Ok(16)") in s, nom)
        if nom == "corrige-16384":
            irq = re.search(r"ancien seuil atteint sur IRQ [|] cycles (\d+) [|] dernier retrait (\d+)", s)
            check(irq and int(irq[1]) >= 2**35 and 0 < int(irq[2]) < 4999, nom)
    check(r["court"]["noyau"] == r["temoin-16384"]["noyau"], "Témoin RAM")
    check(len({r[k]["noyau"] for k in ("court", "precedent-16384", "corrige-16384")}) == 3,
          "Révisions distinctes")
    photos = (D / "releves.txt").read_text().splitlines()
    for n, pages, taille, digest in [
        (5712, 2, 14866, "93f5bb93e13a63b1c07514c17a39cbcba9c4639a8de04d5c14e83840cf71117b"),
        (5713, 19, 14866, "93f5bb93e13a63b1c07514c17a39cbcba9c4639a8de04d5c14e83840cf71117b"),
        (5719, 3, 19424, "52a257efaa4d2d2f01caa119df223ada261858c8585bbb3dbe38238eee3b0d7f"),
        (5720, 25, 19424, "52a257efaa4d2d2f01caa119df223ada261858c8585bbb3dbe38238eee3b0d7f"),
    ]:
        check(f"{n} {pages} {taille} {digest}" in photos, "Index privé")
    print("R05 reproduit et corrigé sur parcours instrumenté Q35, quatre démarrages contrôlés")


def main():
    q = read("qualification.json")
    h = read("comparaison.json")
    a = read("acteurs.json")
    c = read("construction.json")
    check(q["image"]=="e4b568fcaa4b6bf960d6c04398a7d28a43cfcc818b69cc63f34f14ee5404a9b5" and
          c["base"]=="9807388900efac81e686fbcc8a0a46d65b0f59c2" and
          c["main"]=="ffb8272289813a784238fc5f5bbea067f9d1795f" and
          c["source"]=="4b918caca3f00981efab436a09b8ca5dd5549698" and
          c["controles"]=="205cf2d6aa448cd1c30f5bf796b9bff0daaea399" and
          c["premier"]=="5ed7763da0ae53bf3a82e5e6f6cda0a43cb09c06", "Révisions")
    regression(q)
    check(hashlib.sha256((D/"peg-simulation.bin").read_bytes()).hexdigest() ==
          "462c2d1cf0363e2f1d30a62a32da646f09d0faab5f6b666e8c2f35234cc94460", "Simulation")
    p = json.loads((D.parent/"v025-confinement/physique.json").read_bytes())
    check(p[0]["sha256"] == p[1]["sha256"] ==
          "23ecbeb9e031d7d59c166a54298c896438550c6eddced7e2f89faa4aca220c81"
          and len(p[0]["affectations"]["00000000fed91000"]) == 15
          and all(x["cap"] == 15 and x["controle"] is None for x in p[0]["acs"].values())
          and len(p[0]["acs"]) == 2, "MSI historique")
    for key, case in q["cas"].items():
        if key == "ancien_fragment":
            continue
        lines = case["serie"]
        rows = [s for s in lines if s.startswith("A8 Temps inclusifs")]
        labels = re.findall(r"[|] ([A-Za-z]+) [0-9]+/[0-9]+", " ".join(rows))
        check(labels == ["PCI","MMIO","excl","VTd","alias","pose","retrait"]
              and case["pixels"]["divergents"] == 0, key)
        stamps = [s for s in lines if s.startswith("NVCHRONO ")]
        if key.startswith("qr"):
            check(len(stamps) == 1 and re.fullmatch(
                r"NVCHRONO Zstd [0-9]+ us [|] rendu [0-9]+ us", stamps[0]), key)
            if key == "qr_brut":
                check(stamps[0].startswith("NVCHRONO Zstd 0 us "), key)
        else:
            check(not stamps, key)
    arm = q["arm"]
    check(set(q["cas"]) == set(q["banques"]) and len(q["cas"]) == 11
          and q["copie_supprimee"] and h["retrait"] and a["retrait"]
          and len(h["banques"]) == 3 and h["original"] == q["original"]
          and set(arm["magasins"]) == {"1", "2", "4", "8"}
          and arm["retrait"]["copie_supprimee"], "Périmètre firmware")
    for v in [a, *q["banques"].values(), *h["banques"].values(), *arm["magasins"].values()]:
        bank(v)
    with ZipFile(D / "ethernet.zip") as z:
        e = json.loads(z.read("ovmf.json"))
        check(e["original"] == q["original"] and e["copie_supprimee"] and e["verrou_libere"]
              and len(e["controles"]) == len({x["essai"] for x in e["controles"]}) == 13
              and all(x["bases_verifiees"] for x in e["controles"]), "Ethernet")
    with ZipFile(D / "preuves-natives-v2.zip") as z:
        n = json.loads(z.read("banques-v2.json"))
        check(n["original_apres"] == q["original"] and n["image"] != q["image"]
              and c["retrait_usb"] and len(n["banques"]) == 8, "NOVALOGS")
        for name, v in n["banques"].items():
            bank(v)
            case = name.removeprefix("v2-")
            if case != "nominal":
                log = z.read(case + "/serie.log")
                check(b"NVPILE 196608 temoin intact" in log and b"refus=R05" not in log, case)
        m = json.loads(z.read("nominal/mesure.json"))["constat"]
        check(m["sha256_avant"] == n["image"] and m["sha256_apres"] ==
              "2d538b1499f757f8b0128a361f0cccea70bf4793901c5505b019b18a9285bc33"
              and len(m["lba_modifies"]) == 29 and m["fsync"] == 8
              and sum(f["octets"] for f in m["fichiers"].values()) == 12417, "BOT")
    print("Q35 11 + 3 + 1 + 13 + 8, ArmVirt 4, PK/KEK/db/dbx OK")
    print("PEG simulé / simulated. A8 fermé / closed.")


if __name__ == "__main__":
    main()
