# SPDX-License-Identifier: MIT
"""Contrôles croisés sans VM / Offline consistency checks."""
from pathlib import Path
import json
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


def main():
    q = read("qualification.json")
    h = read("comparaison.json")
    a = read("acteurs.json")
    c = read("construction.json")
    p = read("physique.json")
    check([(x["photo"], x["pages"], x["pages_brutes"], x["identiques"],
            x["fonctions"], x["retraits"], x["incertains"], x["sha256"]) for x in p] == [
        ("IMG_5690", 3, 22, True, 21, 2519, 0,
         "821be0ddccbfd0c22b0479c0a3e6f6fb2cd8a722972834dcbf3035c410bbf87c"),
        ("IMG_5693", 2, 18, True, 16, 996, 0,
         "0d5dfb3bb4ef28eae2f892b6ead2730150ff10f18d6109cf4d318c06d17857ce")],
        "Projection publique / public summary")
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
              "abb4b3257b85d674da780932d4caca95ad99a4facac14b83e3e7c6f70484d6f9"
              and len(m["lba_modifies"]) == 29 and m["fsync"] == 8
              and sum(f["octets"] for f in m["fichiers"].values()) == 12417, "BOT")
    print("Q35 11 + 3 + 1 + 13 + 8, ArmVirt 4, PK/KEK/db/dbx OK")
    print("Les photos originales restent nécessaires à la relecture optique physique.")
    print("Physical optical replay also needs the private originals.")


if __name__ == "__main__":
    main()
