# SPDX-License-Identifier: MIT
"""Independently reread each archived crash image with the unchanged P9 CLI."""
from argparse import ArgumentParser
from collections import Counter
import gzip
import json
from pathlib import Path, PurePosixPath
import subprocess
import sys
import tempfile
from zipfile import ZipFile

from evidence import ARCHES, BASE, HERE, ROOT, SECTORS, artifacts, need, scenarios, sha

sys.path.insert(0, str(HERE.parent/"novafs_t3"))
from proofs import verify_p9
sys.path.insert(0, str(ROOT/"novaFS/lab/transactions_t4"))
from recover import examine


def zero_devices(before, after):
    need(bool(before) and before == after and all(x==[0]*4 for x in before.values()),
         "protected backend counters")


def check_boot(b, isa):
    if isa == "x86_64":
        zero_devices(b["witnesses"], b["after"])
    else:
        for key in ("internal","other"):
            need(b[key+"_before"] == b[key+"_after"] == [0]*4, key)


def flights(row, stage, kind):
    need(row["barrier"]==stage and row["loss"]==(kind=="loss"), "scenario mismatch")
    gate_at=row["serial"].index(f"T4 backend gate F{stage}")
    dispatch=row["serial"].index("T4 dispatch FLUSH", gate_at)
    need(row["serial"][:dispatch].count("T3 F1 confirmed")==stage-1,"barrier order")
    ring, gate = row["ring"], row["ring_at_gate"]
    need(ring["available"]==(gate["available"]+1)%65536 and gate["used"]==ring["used"]==gate["available"]
         and ring["opcode"]==4 and ring["status"]==255, "first pending FLUSH")
    need(row["baseline"][:2]==row["backend_at_wait"][:2]==row["data_after"][:2]
         and row["data_after"][2]==row["baseline"][2]+1, "FLUSH and write counters")
    need(row["storage"]==(7 if kind=="loss" else 8), "release/quarantine")
    need(row["notices"]==["Suspended request 't4'","Resuming request 't4'"], "missing backend stop")
    zero_devices(row["protected_before"], row["protected_after"])


def compare_guest(z, reader, tmp, kind, isa, sector, stage, stem):
    row = json.loads(z.read(stem+".json"))
    image = gzip.decompress(z.read(stem+".img.gz"))
    need((row["arch"],row["sector"])==(isa,sector), stem)
    files = {}
    if kind in ("service","relay"):
        crash, second = row["stopped_service"], row["fresh_vm"]
        check_boot(second,isa)
        zero_devices(crash["witnesses_before"],crash["witnesses_after"])
        need(crash["exit"] == stage+(90 if kind=="relay" else 80), "wrong actor")
        need(crash["epoch_sha256"] != second["epoch_sha256"], "same incarnation")
        if kind=="relay":
            state=8 if stage==1 else 10
            need(f"query_error=0 state={state}" in crash["serial"], "ledger contradicts barrier")
        record=row["offline"]
        files["/peerpub"]=b"initial" if stage==1 else b"afterF1"
    elif kind in ("loss","withdraw"):
        flights(row,stage,kind)
        record=row["offline"]
        files["/peerpub"]=b"initial" if stage==1 else b"afterF1"
    elif kind=="replay":
        first,second=row["boots"]
        check_boot(first,isa)
        check_boot(second,isa)
        need(first["epoch_sha256"]!=second["epoch_sha256"] and "T4 application saved exact confirmed reply" in first["serial"]
             and "T4 stale QUERY COMMIT ABORT ACK history=33 current colliding ticket intact" in second["serial"], "epoch replay")
        record=row["after"]
        files["/peerpub"]=b"afterF1"
        path=tmp/"offline.raw"
        path.write_bytes(image)
        with path.open("rb") as f:
            saved=subprocess.check_output([reader,"salvage",str(len(image)//4096),str(sector),record["fs"],record["lv"],
                    max(record["anchors"],key=record["anchors"].get),"/saved-reply"],stdin=f,stderr=subprocess.PIPE)
        need(len(saved)==128 and sha(saved)==row["recorded_receipt_sha256"],"receipt bytes")
    else:
        check_boot(row["boot"],isa)
        need("pending_replies=8 commits_without_wait=10" in row["marker"], "lost replies and termination credits")
        record=row["after"]
        files.update({"/t3a":b"alphaT3","/t3b":b"bravoT3"})
        if kind=="publication-death":
            files["/peerpub"]=b"afterF1"
    need(sha(image)==record["image_sha256"], "image identity")
    verify_p9(reader,image,sector,record,files)
    path=tmp/"offline.raw"
    path.write_bytes(image)
    triage=examine(reader,path,sector,record["fs"],record["lv"])
    need(triage["volume"]=="VerifiedPair" and triage["transaction"]=="Indeterminate" and
         triage["freshness"]=="Unknown", "administrative conclusions")
    if kind in ("service","relay"):
        measured=record["diagnostics"]
        for field in ("space","check","sha256"):
            need(triage[field]==measured[field],"independent accounting "+field)
        for slot in (0,1):
            with path.open("rb") as f:
                content=subprocess.check_output([reader,"salvage",str(len(image)//4096),str(sector),
                        record["fs"],record["lv"],str(slot),"/peerpub"],stdin=f,stderr=subprocess.PIPE)
            need(content.decode()==measured["peerpub_by_slot"][str(slot)],"previous generation")
    return list(artifacts(row,kind,isa,stage))


def verify(path, reader):
    counts=Counter()
    builds=set()
    with ZipFile(path) as z, tempfile.TemporaryDirectory() as scratch:
        tmp=Path(scratch)
        manifest=json.loads(z.read("manifest.json"))
        names=z.namelist()
        need(manifest["base"]==BASE and manifest["format"]=="novafs-t4-evidence-1", "source and schema")
        need(len(names)==len(set(names)) and set(names)=={"manifest.json",*manifest["sha256"]}, "inventory")
        for name,digest in manifest["sha256"].items():
            member=PurePosixPath(name)
            need(not member.is_absolute() and ".." not in member.parts and sha(z.read(name))==digest,name)
        for kind,isa,sector,stage,stem in scenarios():
            builds.update(compare_guest(z,reader,tmp,kind,isa,sector,stage,stem))
            counts[kind]+=1
        need(sorted(builds)==list(map(tuple,manifest["binaries"])), "actual media and kernels")
        for isa in ARCHES:
            def raw(name):
                return z.read("host/"+isa+"/"+name)
            for sector in SECTORS:
                need(raw(f"history-restored-{sector}.raw")==raw(f"history-aborted-{sector}.raw")
                     !=raw(f"history-confirmed-{sector}.raw") and raw(f"history-confirmed-{sector}.receipt")[24]==7,
                     "rollback counterexample")
                for slot in (0,1):
                    values=json.loads(raw(f"boundaries-{sector}-{slot}.json"))
                    need(len(values)==189 and len({(v["event"],v["persistence"]) for v in values})==189
                         and all(v["caller_error"] for v in values),"injection coverage")
                    counts["host_"+isa]+=len(values)
                    need(Counter(v["volume"] for v in values)=={"old":160,"new":23,"RecoveryRequired":6}, "oracle counts")
                    for view in ("old","new","RecoveryRequired"):
                        sample=tmp/"sample.raw"
                        sample.write_bytes(raw(f"crash-{sector}-{slot}-{view}.raw"))
                        result=examine(reader,sample,sector,"01"*16,"02"*16)
                        expected="RecoveryRequired" if view=="RecoveryRequired" else "VerifiedPair"
                        need(result["volume"]==expected,"host sample")
            cells=json.loads(raw("costs.json"))["cells"]
            need({(c["sector"],c["view"],c["operation"]) for c in cells}==
                 {(s,v,o) for s in SECTORS for v in ("old","new","RecoveryRequired") for o in ("mount","check_pair")}
                 and len(cells)==12 and all(len(c["samples"])==128 for c in cells), "timing cells")
        resources=json.loads(z.read("functional-monitor.json"))
        exclusive=json.loads(z.read("exclusive-monitor.json"))
        need(len(resources)==len({r["case"] for r in resources})==44 and
             all(r["min_disk_free_bytes"]>=30<<30 and not r["errors"] and r["samples"] for r in resources+[exclusive])
             and exclusive["official_timing"] and exclusive["mode"]=="exclusive" and exclusive["peak"]["external_vms"]==0,
             "resource guard")
        two_boots = sum(counts[k] for k in ("service", "relay", "replay"))
        one_boot = sum(counts[k] for k in ("loss", "withdraw", "prepare-death", "publication-death"))
        return dict(cells=dict(counts), guest_images=one_boot+two_boots, boots=one_boot+2*two_boots,
                    boot_artifact_pairs=len(builds), members=len(names), archive_sha256=sha(path.read_bytes()))


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("archive",type=Path)
    p.add_argument("--reader",type=Path,required=True)
    args=p.parse_args()
    print(json.dumps(verify(args.archive,args.reader.resolve(strict=True)),indent=2,sort_keys=True))
