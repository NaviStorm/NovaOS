"""Independently inspect normalized objects, privacy markers and offline distribution."""
import argparse
import base64
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import re

from corpus import OUT, BASE, file_hash

SENSITIVE = re.compile(rb"/Users/[^/\s]+/|/private/var/folders/|/home/[^/\s]+/|-----BEGIN (?:[A-Z]+ )*PRIVATE KEY-----|github_pat_[A-Za-z0-9_]{25,}|gh[pousr]_[a-zA-Z0-9]{30,}|AKIA[A-Z0-9]{16}")
MAIL = re.compile(rb"[\w.+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")


def allmods():
    for p in sorted(OUT.glob("*.json")):
        d=json.loads(p.read_bytes())
        for m in d.get("modules",[]):
            yield p.name,m


def audit():
    seen={}
    emails=Counter()
    expected_objects=set()
    fields=Counter()
    groups=Counter()
    for source,m in allmods():
        assert m["reference"].startswith("https://") and re.fullmatch("[0-9a-f]{64}",m["evidence"])
        assert m["expected"]==m["unique"]+m["repeated"]+sum(m["skipped"].values())
        groups[source]+=1
        if not m["unique"]:
            continue
        sha=m["sha256"]
        expected_objects.add(sha+".jsonl.gz")
        if sha not in seen:
            f=OUT/"objects"/(sha+".jsonl.gz")
            raw=gzip.decompress(f.read_bytes())
            assert hashlib.sha256(raw).hexdigest()==sha,sha
            matches=SENSITIVE.findall(raw)
            if matches:
                raise ValueError("local path/credential pattern; inspect object privately: "+sha)
            for match in re.finditer(b"@",raw):
                start=max(0,match.start()-64)
                stop=match.end()+255
                email=MAIL.search(raw,start,stop)
                if email and email.start()<=match.start()<email.end():
                    emails[hashlib.sha256(email.group()).hexdigest()]+=1
            last=""
            n=0
            for line in raw.splitlines():
                row=json.loads(line)
                ident,name,kind,decl,facts=row
                assert ident>last and re.fullmatch(r"[a-z.]+\.[0-9a-f]{32}",ident) and name and kind
                last=ident
                n+=1
                if decl: fields["declaration"]+=1
                for field in facts:fields[field]+=1
            seen[sha]=n
        assert seen[sha]==m["unique"],source
    extras={p.name for p in (OUT/"objects").glob("*.jsonl.gz")}-expected_objects
    if extras:
        raise ValueError(f"{len(extras)} unreferenced intermediate objects")
    print(json.dumps(dict(objects=len(seen),modules=sum(groups.values()),email_pattern_hashes=emails,fields_in_distinct_objects=fields),
                     sort_keys=True))


def website():
    folder=BASE.parent/"reference"
    m=json.loads((folder/"integral/meta.js").read_text().split("=",1)[1][:-2])
    def unpack(k):
        s=(folder/"integral"/(k+".js")).read_bytes()
        prefix=b'NovaPacked("'+k.encode()+b'","'
        assert s.startswith(prefix) and s.endswith(b'");\n')
        return json.loads(gzip.decompress(base64.b64decode(s[len(prefix):-4],validate=True)))
    # A bounded identity set verifies uniqueness across the alphabetical and detail shards.
    ids=set()
    observations=0
    for name,count,*_ in m["search"]:
        rows=unpack(name)
        assert len(rows)==count
        for n,ident,ps,kind in rows:
            assert ident not in ids and n and ps and all(0<=p<len(m["profiles"]) for p in ps)
            ids.add(ident)
    assert len(ids)==m["total"]
    for i in range(256):
        k=f"{i:02x}"
        for ident,views in unpack("d"+k).items():
            assert ident[-32:-30]==k and ident in ids
            ids.remove(ident)
            ps=[p for v in views for p in v[0]]
            assert len(ps)==len(set(ps)) and all(0<=p<m["legacyStart"] for p in ps)
            observations+=len(ps)
    historical=json.loads((folder/"data/index.js").read_text().split("=",1)[1][:-2])
    assert ids=={e[0] for e in historical["entries"]} and observations==m["observations"]
    total_observations=observations+sum(len(entry[3]) for entry in historical["entries"])
    assert total_observations==m["totalObservations"]
    files=[p for p in folder.rglob("*") if p.is_file()]
    assert max(p.stat().st_size for p in files)<100*1024**2
    assert sum(p.stat().st_size for p in files)<1024**3
    print(json.dumps(dict(ids=m["total"],historical=len(ids),observations=observations,total_observations=total_observations,files=len(files),
                     bytes=sum(p.stat().st_size for p in files),largest=max(p.stat().st_size for p in files))))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=["objects","website"])
    a=p.parse_args()
    audit() if a.action=="objects" else website()
