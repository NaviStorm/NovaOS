"""Verified streams shared by offline documentation and edition queries."""
import gzip
import hashlib
import json
from corpus import OUT,digest


def datasets():
    for path in sorted(OUT.glob("*.json")):
        d=json.loads(path.read_bytes())
        if "modules" in d and "fields" in d:
            yield path,d


def projected_rows(m):
    if m["expected"]!=m["unique"]+m["repeated"]+sum(m["skipped"].values()):
        raise ValueError("denominator: "+m["module"])
    if m["unique"]==0:
        if m["sha256"]!=digest(b""):
            raise ValueError("empty digest")
        return
    previous=""
    h=hashlib.sha256()
    count=0
    with gzip.open(OUT/"objects"/(m["sha256"]+".jsonl.gz"),"rb") as f:
        for line in f:
            h.update(line)
            row=json.loads(line)
            if len(row)!=5 or row[0]<=previous or not isinstance(row[4],dict):
                raise ValueError("invalid or unsorted record")
            previous=row[0]
            count+=1
            yield row
    if h.hexdigest()!=m["sha256"] or count!=m["unique"]:
        raise ValueError("invalid corpus "+m["module"])
