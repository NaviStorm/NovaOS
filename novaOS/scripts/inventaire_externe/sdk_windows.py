"""Rapproche les pages publiques Microsoft Learn et les assemblies Win32Metadata du paquet officiel."""
import argparse
import json
from pathlib import Path
import sys

from collecte import BASE, LOCK, FIELDS, COVER, GAPS, Inventory, csv_bytes, digest, obtain, read_csv, summarize
from winmd import inspect

MODULES="edition assembly namespace types fields methods".split()


def build(cache,config):
    docs={}
    files=config["winmd"]["indexes"]
    for module,filename in files.items():
        tree=json.loads((cache/filename).read_text())
        if tree["truncated"]:
            raise ValueError("truncated Learn index")
        prefix="nf-"+module+"-"
        docs[module]={e["path"][len(prefix):-3] for e in tree["tree"] if e["type"]=="blob" and
                      e["path"].startswith(prefix) and e["path"].endswith(".md")}
    modules,rows,summaries,gaps=[],[],[],[]
    seeds={r["id"]:r for r in read_csv(BASE/"entrees.csv")}
    profiles={key:r for r in read_csv(BASE/"rapprochements.csv") for key in r["symbols"].split()}
    for edition,filename in config["winmd"]["packages"].items():
        totals,decoded,unresolved=inspect(cache/filename,docs)
        modules.extend(dict(edition=edition,**m) for m in totals)
        for module,expected in docs.items():
            inventory=Inventory(expected=expected)
            for slug in sorted(expected & decoded.keys()):
                facts=decoded[slug]
                identities={(ns,symbol) for ns,symbol,_ in facts}
                if len(identities)!=1 or unresolved[slug]:
                    continue
                namespace,symbol=next(iter(identities))
                declarations=sorted({f[2] for f in facts})
                inventory.add(slug," | ".join(declarations))
                key="win."+symbol
                review=profiles.get(key) or seeds.get(key,{})
                row=dict.fromkeys(FIELDS,"")
                row.update(id=key,provider="winmd",edition=edition,module=module,kind="method" if "." in symbol else "function",
                           domain=config["winmd"]["domains"][module],declaration=inventory.facts[slug]["declaration"],
                           availability=namespace,limits="CLI metadata signature; architecture attributes unreviewed",
                           native_ids=review.get("native_ids","-"),assessment=review.get("assessment","unassessed"),
                           implementation="unimplemented",qualification="not-run",
                           semantic_profile=review.get("profile","seed:"+key if key in seeds else "unreviewed"),
                           reference=f"https://learn.microsoft.com/en-us/windows/win32/api/{module}/nf-{module}-{slug}",
                           evidence=filename+" "+files[module])
                rows.append(row)
            scope=dict(provider="winmd",edition=edition,module=module,format="metadata")
            top,missing=summarize(scope,inventory,"Learn nf pages / public top-level WinMD methods; all packaged assemblies")
            for g in missing:
                slug=g["symbol"]
                if unresolved[slug]:
                    g["status"]="signature-pending"
                elif slug in decoded:
                    g["status"]="ambiguous-namespace"
            summaries.append(top)
            gaps.extend(missing)
    return {"winmd.csv":csv_bytes(FIELDS,sorted(rows,key=lambda r:(r["edition"],r["module"],r["id"]))),
            "winmd-couverture.csv":csv_bytes(COVER,summaries),"winmd-ecarts.csv":csv_bytes(GAPS,gaps),
            "winmd-modules.csv":csv_bytes(MODULES,sorted(modules,key=lambda r:(r["edition"],r["assembly"],r["namespace"])))}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=("build","verify"))
    parser.add_argument("cache",type=Path)
    args=parser.parse_args()
    config=json.loads(LOCK.read_text())
    required=set(config["winmd"]["packages"].values())|set(config["winmd"]["indexes"].values())
    obtain(args.cache,{n:config["inputs"][n] for n in required},False)
    for name,data in build(args.cache,config).items():
        if args.mode=="build":
            (BASE/name).write_bytes(data)
        elif (BASE/name).read_bytes()!=data:
            sys.exit("WinMD differs: "+name)
        print(name,digest(data))
