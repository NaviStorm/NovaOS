"""Create deterministic, bounded-size offline search and detail shards from the catalogues."""
import argparse
import base64
import csv
import gzip
import hashlib
import itertools
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import shutil
from collections import Counter, defaultdict

from site_data import datasets,projected_rows
from coverage import page as coverage_page
from corpus import BASE, OUT, digest, json_bytes, packed, write

WEB=BASE.parent/"reference"
ASSETS=Path(__file__).resolve().parent
DOMAINS={
    "graphics":{"GL","GLX","WGL","CoreGraphics","QuartzCore","Cairo","cairo","QtGui","Windows.Win32.Graphics.Gdi"},
    "gpu":{"Vulkan","Metal","MetalKit","Windows.Win32.Graphics.Direct3D12","Windows.Win32.Graphics.Direct3D11"},
    "parallel":{"OpenCL","QtConcurrent","Accelerate"},
    "ui":{"Gtk","Gdk","AppKit","SwiftUI","QtWidgets","QtQuick","QtQml"},
    "audio":{"CoreAudio","AudioToolbox","AVFAudio"}, "video":{"VideoToolbox","CoreVideo"},
    "multimedia":{"AVFoundation","QtMultimedia"},"network":{"Network","QtNetwork"},
    "security":{"Security","LocalAuthentication"},"storage":{"DiskArbitration","QtSql"},
    "devices":{"IOKit","CoreBluetooth"},"ai":{"CoreML","NaturalLanguage"},"accessibility":{"Accessibility","Atk","Atspi"},
    "printing":{"PrintCore","QtPrintSupport"},"virtualization":{"Hypervisor","Virtualization"}}


def domain(m):
    for d,names in DOMAINS.items():
        if m["module"] in names:
            return d
    return ""


class Destination:
    def __init__(self,out,check):
        self.out,self.check=out,check
        self.names=set()

    def put(self,name,data):
        file=self.out/name
        if self.check:
            if not file.exists() or file.read_bytes()!=data:
                raise ValueError("stale output "+name)
        else:
            write(file,data)
        self.names.add(name)

    def payload(self,name,items):
        data=base64.b64encode(packed(json_bytes(items)))
        self.put("integral/"+name+".js",b'NovaPacked("'+name.encode()+b'","'+data+b'");\n')


def build(out,work,check=False):
    dest=Destination(out,check)
    profiles=[]
    stats={}
    with tempfile.TemporaryDirectory(dir=work) as temp:
        db=sqlite3.connect(Path(temp)/"site.sqlite3")
        db.executescript("""PRAGMA journal_mode=OFF; PRAGMA synchronous=OFF; PRAGMA temp_store=FILE;
        CREATE TABLE obs(id TEXT, p INTEGER, name TEXT, kind TEXT, decl TEXT, facts TEXT, PRIMARY KEY(id,p)) WITHOUT ROWID;
        CREATE TABLE idx(id TEXT PRIMARY KEY,name TEXT,sort TEXT,profiles TEXT,kind TEXT) WITHOUT ROWID;""")
        manifests=list(datasets())
        for path,d in manifests:
            if shutil.disk_usage(work).free<32*1024**3:
                raise ValueError("disk reserve")
            for m in d["modules"]:
                i=len(profiles)
                profiles.append([m["provider"],m["module"],m["edition"],m["architecture"],domain(m),m["reference"],m["evidence"],m.get("assembly","")])
                db.executemany("INSERT INTO obs VALUES(?,?,?,?,?,?)",
                               ((r[0],i,r[1],r[2],r[3],json_bytes(r[4]).decode()) for r in projected_rows(m)))
        old=json.loads((out/"data/index.js").read_text().split("=",1)[1].removesuffix(";\n"))
        oldprofiles=len(profiles)
        for system,component,mod,dom,version in old["profiles"]:
            def en(v):
                return v[1] if isinstance(v,list) else v
            profiles.append([en(system),en(mod),en(version),"",en(dom),"","",en(component)])
        for ident,name,_,ps in old["entries"]:
            db.execute("INSERT INTO idx VALUES(?,?,?,?,?)",(ident,name,name.casefold(),json_bytes([oldprofiles+p for p in sorted(set(ps))]).decode(),"reference"))
        # Group observations sharing exactly the same declaration; keep every independent profile.
        cur=db.execute("SELECT id,p,name,kind,decl,facts FROM obs ORDER BY id,p")
        for ident,observations in itertools.groupby(cur,lambda r:r[0]):
            rows=list(observations)
            name=rows[0][2]
            db.execute("INSERT INTO idx VALUES(?,?,?,?,?)",(ident,name,name.casefold(),json_bytes([r[1] for r in rows]).decode(),rows[0][3]))
        db.execute("CREATE INDEX alphabet ON idx(sort,id)")
        # Digest-sharded details allow a direct bookmarked ID to open without reading the search index.
        db.execute("CREATE INDEX details ON obs(substr(id,-32,2),id,p)")
        for bucket in (f"{i:02x}" for i in range(256)):
            rows=db.execute("SELECT id,p,name,kind,decl,facts FROM obs WHERE substr(id,-32,2)=? ORDER BY id,p",(bucket,))
            result={}
            for ident,observations in itertools.groupby(rows,lambda r:r[0]):
                group=defaultdict(list)
                for _,profile,name,kind,decl,facts in observations:
                    group[name,kind,decl,facts].append(profile)
                result[ident]=[[ps,n,k,s,json.loads(f)] for (n,k,s,f),ps in group.items()]
            dest.payload("d"+bucket,result)
        search=[]
        cur=db.execute("SELECT name,id,profiles,kind FROM idx ORDER BY sort,id")
        while rows:=cur.fetchmany(6000):
            name="s"+str(len(search))
            entries=[[n,i,json.loads(ps),kind] for n,i,ps,kind in rows]
            used=sorted({v for _,_,ps,_ in entries for v in ps})
            dest.payload(name,entries)
            search.append([name,len(rows),rows[0][0],rows[-1][0],used])
        for prov in sorted({p[0] for p in profiles[:oldprofiles]}):
            indices=[i for i,p in enumerate(profiles[:oldprofiles]) if p[0]==prov]
            placeholders=",".join("?" for i in indices)
            stats[prov]=list(db.execute("SELECT count(DISTINCT id),count(*) FROM obs WHERE p IN ("+placeholders+")",indices).fetchone())
        total=db.execute("SELECT count(*) FROM idx").fetchone()[0]
        obs=db.execute("SELECT count(*) FROM obs").fetchone()[0]
        db.close()
    with (BASE/"entrees.csv").open() as f:
        mappings={r["id"]:[r["assessment"],r["native_ids"],r["contract_fr"],r["contract_en"]]
                  for r in csv.DictReader(f)}
    with (BASE/"domaines.csv").open() as f:
        domain_labels={k:[r["fr"],r["en"]] for r in csv.DictReader(f) for k in (r["id"],r["en"])}
    enrichments=json.loads((ASSETS/"enrichment.json").read_bytes())
    metadata=dict(domainLabels=domain_labels,enrichments=enrichments,mappings=mappings,schema=1,total=total,observations=obs,legacy=len(old["entries"]),profiles=profiles,
                  search=search,stats=stats,legacyStart=oldprofiles,reviewed=sorted(e[0] for e in old["entries"]))
    dest.put("integral/meta.js",b"window.NOVA_CORPUS="+json_bytes(metadata)+b";\n")
    for lang in ("fr","en"):
        dest.put("couverture."+lang+".html",coverage_page(lang,manifests,stats,len(old["entries"]),total))
    for filename in ("catalogue.js","catalogue.fr.html","catalogue.en.html"):
        dest.put(filename,(ASSETS/"web"/filename).read_bytes())
    extras={p.relative_to(out).as_posix() for p in (out/"integral").glob("*.js")}-dest.names
    if extras:
        raise ValueError("unreferenced generated files "+str(sorted(extras)))
    print(json.dumps(dict(total=total,legacy=metadata["legacy"],observations=obs,providers=stats,files=len(dest.names)),ensure_ascii=False))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=["build","verify"])
    p.add_argument("--out",type=Path,default=WEB)
    p.add_argument("--work",type=Path,required=True)
    a=p.parse_args()
    build(a.out,a.work,a.action=="verify")
