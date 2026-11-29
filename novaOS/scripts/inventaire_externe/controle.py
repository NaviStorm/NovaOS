"""Valide les relations et la publication cohérente du catalogue, hors ligne."""
import argparse
import csv
import hashlib
import json
import os
from collections import Counter
from datetime import date
from pathlib import Path
import re
import sys

from archivage import by_key, check as retain_snapshot
from collecte import BASE, ROOT, LOCK, read_csv
from historique import records, timeline_events
from politique import LEDGER, check_ledger, need

SEAL=BASE/"empreintes.json"


def check_coverage():
    for path in [BASE/"couverture.csv",*sorted(BASE.glob("*-couverture.csv"))]:
        for row in read_csv(path):
            if row["expected"]=="":
                need(not any(row[k] for k in ("matched","missing","additional","percent")),
                     "pourcentage sans dénominateur")
                continue
            expected,extracted,matched,missing,extra=(int(row[k]) for k in
                ("expected","extracted","matched","missing","additional"))
            need(min(expected,extracted,matched,missing,extra)>=0 and
                 matched+missing==expected and matched+extra==extracted,"décompte incohérent")
            need(row["percent"]==(f"{100*matched/expected:.2f}" if expected else ""),"taux incorrect")


def verify_catalogue():
    conf=json.loads(LOCK.read_text())
    for name,spec in conf["inputs"].items():
        need(Path(name).name==name and spec["url"].startswith("https://") and spec["bytes"]>0 and
             re.fullmatch(r"[0-9a-f]{64}",spec["sha256"]),"source non verrouillée : "+name)
    by_key(conf["jobs"],("provider","edition","module"))
    for job in conf["jobs"]:
        need(job["inputs"] and all(i in conf["inputs"] for i in job["inputs"]),"source de module inconnue")
    native={r["id"] for r in read_csv(BASE.parent/"registre.csv")}
    profiles=read_csv(BASE/"rapprochements.csv")
    for p in profiles:
        need(all(p[k] for k in ("profile","difference_fr","difference_en","authority")) and
             (p["native_ids"]=="-" or set(p["native_ids"].split())<=native),"correspondance sans fournisseur")
    rows=list(records())
    by_key(rows,("provider","edition","module","id","architecture"))
    ids={r["id"] for r in rows}
    for row in rows:
        need(row["id"] and (row["declaration"] or row["kind"]=="index-entry") and row["reference"].startswith("https://") and row["evidence"],
             "fait sans déclaration ou provenance : "+row["id"])
        if row["deprecated_date"]:
            date.fromisoformat(row["deprecated_date"])
        if row["replacement"]:
            need(row["replacement"] in ids,"remplacement sans identité : "+row["id"])
        if row["behavior_digest"]:
            need(re.fullmatch("[0-9a-f]{64}",row["behavior_digest"]),"empreinte comportementale invalide")
    for event in timeline_events():
        need(event["id"] in ids,"événement orphelin : "+event["id"])
    check_coverage()
    return len(rows),len(ids)


def seal():
    files=[p for p in sorted(BASE.iterdir()) if p.is_file() and p.suffix in {".json",".csv",".toml"} and p!=SEAL]
    for directory in ("temoins","licences"):
        files.extend(p for p in sorted((BASE/directory).iterdir()) if p.is_file())
    return {p.relative_to(BASE).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in files}


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--seal",action="store_true",help="actualiser le manifeste après revue des données")
    cli.add_argument("--against",help="SHA complet d'une édition Git à conserver")
    cli.add_argument("--release",help="version candidate officielle")
    cli.add_argument("--artifacts",type=Path,default=ROOT)
    args=cli.parse_args()
    n,ids=verify_catalogue()
    registry=read_csv(BASE.parent/"registre.csv")
    ledger=json.loads(LEDGER.read_text())
    # Guard both explicit candidates and versions already labelled as shipped by distribution.
    for manifest in sorted((ROOT/"distribution/manifests").glob("novaos-*.json")):
        data=json.loads(manifest.read_text())
        if data.get("statut")=="Livraison officielle":
            check_ledger(ledger,args.artifacts,registry,data["novaos"])
    notices,releases=check_ledger(ledger,args.artifacts,registry,args.release)
    if args.against:
        retain_snapshot(args.against)
    actual=seal()
    if args.seal:
        SEAL.write_text(json.dumps(actual,indent=2,sort_keys=True)+"\n")
    else:
        need(actual==json.loads(SEAL.read_text()),"empreintes du catalogue divergentes")
    print(f"{n} observations, {ids} identifiants, {notices} avis natifs, {releases} livraisons admises dès v0.30.0")


if __name__=="__main__":
    try:
        main()
    except (KeyError,OSError,ValueError,csv.Error) as error:
        sys.exit(str(error))
