"""Conserve les éditions, traces d'extraction et événements de la référence publiée."""
import argparse
import csv
import io
import json
from pathlib import Path
import re
import subprocess
import sys

from collecte import BASE, ROOT

PREFIX = BASE.relative_to(ROOT).as_posix()+"/"


def retain(previous, current, label):
    for key,value in previous.items():
        if key not in current or current[key]!=value:
            raise ValueError(f"{label}: historique modifié ou perdu : {key}")


def by_key(rows, columns):
    mapped={}
    for row in rows:
        key=tuple(row[name] for name in columns)
        if key in mapped:
            raise ValueError("clé historique dupliquée : "+str(key))
        mapped[key]=row
    return mapped


def check(reference):
    if not re.fullmatch("[0-9a-f]{40}",reference):
        raise ValueError("SHA de référence complet requis")
    paths=subprocess.check_output(["git","ls-tree","-r","--name-only",reference,"--",PREFIX],cwd=ROOT,text=True).splitlines()
    for path in paths:
        name=Path(path).name
        cols=None
        if name in {"observations.csv","historique-natif.csv","sdk-apple.csv","sdk-nova.csv","winmd.csv","udp-v1.csv","tcp-v1.csv","configuration-ip-v1.csv","dhcp-dns-v1.csv"} or re.fullmatch(r"sdk-apple-[0-9.]+\.csv",name):
            cols=("provider","edition","module","id","architecture")
        elif name=="entrees.csv":
            cols=("id",)
        elif name not in {"cycles-natifs.json","evenements.json","collecte.lock.json"}:
            continue
        prior=subprocess.check_output(["git","show",reference+":"+path],cwd=ROOT,text=True)
        current=(ROOT/path).read_text()
        if cols:
            old=by_key(csv.DictReader(io.StringIO(prior)),cols)
            new=by_key(csv.DictReader(io.StringIO(current)),cols)
            if name=="entrees.csv":
                # A curated porting assessment may progress; historical IDs must survive.
                retain(dict.fromkeys(old),dict.fromkeys(new),name)
            else:
                retain(old,new,name)
        else:
            old,new=json.loads(prior),json.loads(current)
            if name=="collecte.lock.json":
                for source,meta in old["inputs"].items():
                    retain(meta,new["inputs"].get(source,{}),source)
                keys=("provider","edition","module")
                retain(by_key(old["jobs"],keys),by_key(new["jobs"],keys),name)
                for group in ("packages","indexes","domains"):
                    retain(old.get("winmd",{}).get(group,{}),new.get("winmd",{}).get(group,{}),name)
            elif name=="cycles-natifs.json":
                retain(by_key(old["releases"],("version",)),by_key(new["releases"],("version",)),name)
                retain(by_key(old.get("delivery_dates",[]),("version",)),by_key(new.get("delivery_dates",[]),("version",)),name)
                # A notice gains an effective withdrawal later; populated facts are immutable.
                notices=by_key(new["notices"],("id",))
                for item in old["notices"]:
                    retain({k:v for k,v in item.items() if v is not None},notices.get((item["id"],),{}),name)
            elif name=="evenements.json":
                key=("id","event","axis","edition")
                retain(by_key(old["events"],key),by_key(new["events"],key),name)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("reference")
    try:
        check(cli.parse_args().reference)
        print("Historique de référence conservé.")
    except (ValueError,OSError,subprocess.CalledProcessError) as error:
        sys.exit(str(error))
