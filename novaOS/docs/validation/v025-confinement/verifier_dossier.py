# SPDX-License-Identifier: MIT
"""Contrôles croisés sans VM / Offline consistency checks."""
from pathlib import Path
import json
import re
import subprocess
import sys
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
    check([(x["photo"], x["pages"], x["octets"], x["bilan"]["fonctions"],
            x["bilan"]["retraits"], x["bilan"]["retrait_incertain"]) for x in p] == [
        (5696, 2, 14854, 16, 996, False), (5697, 19, 14854, 16, 996, False),
        (5700, 3, 19339, 21, 11384, False), (5701, 25, 19339, 21, 11384, False)],
        "Projection publique / public summary")
    old = json.loads((D.parent / "v025-attribution-pi/physique.json").read_bytes())
    for i, digest in enumerate((
            "23ecbeb9e031d7d59c166a54298c896438550c6eddced7e2f89faa4aca220c81",
            "bae5f1bad7424a0d674058a1d11137b667216c46c882826d3eb0e42de20ddaad")):
        u, v = p[2*i:2*i+2]
        check(u["sha256"] == digest and u["efi"] == old[1-i]["prefixe_efi"]
              and dict(u, photo=v["photo"], pages=v["pages"]) == v, "Deux transports")
        check(sum(bool(f["commande_012"] & 4) for f in u["fonctions"].values()) == 10+i
              and len(u["affectations"]["00000000fed91000"]) == (15, 18)[i]
              and not u["usb"]["ecriture_physique_autorisee"], "Périmètre")
    check(all(x["controle"] is None for x in p[0]["acs"].values())
          and len(p[0]["acs"]) == 2, "ACS inconnu")
    units = {int(x["base"], 16): x for x in p[2]["unites"]}
    check(units.pop(0xfed90000).get("refus") == "version VT-d non reconnue"
          and set(units) == {0xfed91000, 0xfed84000, 0xfed85000}
          and all(x["lecture_passive"] == dict(VER=16, GSTS=1<<30, FSTS=0,
                  CAP=0xd2008c40660462, ECAP=0xf050da) for x in units.values()), "DRHD")
    incident = read("incident-comparateur.json")
    check(incident["copie_supprimee"] and incident["cas"] == {}
          and set(incident["banques"]) == {"standard"}
          and all(incident[k] == q[k] for k in ("original","firmware","image")), "Reprise")
    bank(incident["banques"]["standard"])
    sys.path.insert(0, str(D.parents[2] / "boot/preparation-a8"))
    from pixels_regression import comparer
    font, = Path.home().glob(".cargo/registry/src/*/font8x8-0.3.1/src/legacy.rs")
    ppm = subprocess.check_output(["magick", D / "incident.png", "-depth", "8", "ppm:-"])
    lines = (D / "incident.txt").read_text().splitlines()
    pixels = comparer(ppm, lines, font)
    check(pixels["pixels"] == 4194304 and pixels["divergents"] == 0, "Incident")
    altered = ppm[:-1] + bytes([ppm[-1] ^ 1])
    check(comparer(altered, lines, font)["divergents"] == 1, "Pixel altéré")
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
              "43e538214be6173bdeba32641d9b3d055ef01077c67d6d3daddb2f3c253cade7"
              and len(m["lba_modifies"]) == 29 and m["fsync"] == 8
              and sum(f["octets"] for f in m["fichiers"].values()) == 12417, "BOT")
    print("Q35 incident + 11 + 3 + 1 + 13 + 8, ArmVirt 4, PK/KEK/db/dbx OK")
    print("Les photos originales restent nécessaires à la relecture optique physique.")
    print("Physical optical replay also needs the private originals.")


if __name__ == "__main__":
    main()
