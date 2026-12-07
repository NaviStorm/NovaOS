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


def main():
    q = read("qualification.json")
    h = read("comparaison.json")
    a = read("acteurs.json")
    c = read("construction.json")
    check(q["image"]=="668323329c3b28e3a227fbe0ffd3bd964879ffcc1df4cbb04507f69f785f9135" and
          c["base"]=="ccd78628b0c2e969dd0606ac6e4ce4157172b581" and
          c["main"]=="ffb8272289813a784238fc5f5bbea067f9d1795f" and
          c["source"]=="5ed7763da0ae53bf3a82e5e6f6cda0a43cb09c06" and
          c["outils_comparaison"]=="6b4215988d6dc68c2834f2f6ef14d441c3e9c229" and
          c["lecteur"]=="ed80beb326e16ebdcdc8265541e5635223b4dafe", "Révisions")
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
              "37d834c0fb6e1c392a74714edf27e3ea0c4fd48c3f56c4f8cbff36d2e956d7d8"
              and len(m["lba_modifies"]) == 29 and m["fsync"] == 8
              and sum(f["octets"] for f in m["fichiers"].values()) == 12417, "BOT")
    print("Q35 11 + 3 + 1 + 13 + 8, ArmVirt 4, PK/KEK/db/dbx OK")
    print("PEG simulé / simulated. A8 fermé / closed.")


if __name__ == "__main__":
    main()
