# SPDX-License-Identifier: MIT
"""Archive and independently replay the synthetic T3 observations. Python 3.11+."""
import argparse
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BASE = "15dd44e8f610abcdd018f5f92cf1fbd9d05e01fd"
ARCHES = ("aarch64", "x86_64")
MODES = ("nominal", "prepare-death", "publication-death")
CELLS = [(case, arch, sector) for case in MODES for arch in ARCHES for sector in (512, 4096)]
CELLS += [(case, arch, 512) for arch in ARCHES for case in ("baseline", "historical", "full")]
CELLS += [("hid-first", "x86_64", 512), ("disk-first", "x86_64", 512), ("withdraw", "aarch64", 512)]
CELLS += [("full", arch, 4096) for arch in ARCHES]
MODES += ("baseline", "historical")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encoded(value):
    return (json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n").encode()


def mode(case):
    return case if case in MODES else "nominal"


def cell_name(case, arch, sector):
    return f"t3-{case}-{arch}-{sector}"


def expected_contents(case):
    result = {"/t3a": b"alphaT3", "/t3b": b"bravoT3"} if case not in ("baseline","historical") else {}
    if case == "publication-death":
        result["/peerpub"] = b"afterF1"
    if case == "hid-first":
        result["/after"] = (b"A" * 126 + b"Z\n") * 32768
    if case in ("baseline", "historical", "full"):
        result["/trace"] = b"persistant\n"
    return result


def pack(work, output):
    require(not output.exists(), "refuse to overwrite an evidence archive")
    members = {}
    kernels = {}
    for scenario in MODES:
        kernels[scenario] = {arch: digest((work/"frozen"/scenario/arch/"novaos.elf").read_bytes()) for arch in ARCHES}
    for case, arch, sector in CELLS:
        stem = cell_name(case, arch, sector)
        row = json.loads((work/(stem+".json")).read_bytes())
        require(row["kernel"] == kernels[mode(case)][arch], stem + ": stale executable")
        members[stem+".json"] = encoded(row)
        members[stem+".img.gz"] = (work/(stem+".img.gz")).read_bytes()
        if arch == "x86_64":
            name = f"trace-t3-{case}-{sector}-0.txt.gz"
            require(row["boot"]["trace_file"] == name, stem + ": trace name")
            members[name] = (work/name).read_bytes()
    for arch in ARCHES:
        name = f"measure-{arch}.json"
        members[name] = encoded(json.loads((work/name).read_bytes()))
        name = f"tests-{arch}-apple-darwin.log"
        # Only test observations. Cargo's local build paths have no evidentiary value.
        lines = [line for line in (work/name).read_text().splitlines() if line.startswith(("test ", "T3_"))]
        members[name] = ("\n".join(lines)+"\n").encode()
    for name in ("6f.log","6f1.log","t1-arm64.log","t1-x86_64.log","t1-sha.log","t2-sha.log",
                 "t2-aarch64-apple-darwin.log","t2-x86_64-apple-darwin.log"):
        lines = (work/"prior"/name).read_text().splitlines()
        if name.startswith("t2-") and "darwin" in name:
            lines = [line for line in lines if line.startswith("test ")]
        members["prior-"+name] = ("\n".join(lines)+"\n").encode()
    observations = {}
    for line in (work/"coexistence.jsonl").read_text().splitlines():
        row = json.loads(line)
        observations[row["case"]] = row
    members["resources.json"] = encoded([observations[f"T3/{case}/{arch}/{sec}"] for case,arch,sec in CELLS])
    members["exclusive.json"] = encoded(json.loads((work/"exclusive.jsonl").read_text().splitlines()[-1]))
    members["manifest.json"] = encoded({"base":BASE,"kernels":kernels,"files":{name:digest(data) for name,data in members.items()}})
    with zipfile.ZipFile(output, "x", compression=zipfile.ZIP_DEFLATED) as z:
        for name, data in sorted(members.items()):
            info = zipfile.ZipInfo(name, (1980,1,1,0,0,0))
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, data)


def verify_p9(reader, image, sector, record, files):
    # The existing independent Darwin CLI reads a regular file on stdin and never modifies it.
    with tempfile.TemporaryFile() as handle:
        handle.write(image)
        def run(op, *args, ok=True):
            handle.seek(0)
            return subprocess.run([reader, op, str(len(image)//4096), str(sector), *args],
                                  stdin=handle, capture_output=True, check=ok)
        info = run("inspect").stdout
        fs, lv = re.search(rb"FS=([0-9a-f]{32}) LV=([0-9a-f]{32})",info).groups()
        require([fs.decode(),lv.decode()]==[record["fs"],record["lv"]], "lineage of archived image")
        slots = {s.decode():int(g) for s,g in re.findall("slot=(\\d+) génération=(\\d+)".encode(),info)}
        require(slots==record["anchors"] and len(slots)==2, "archived anchors")
        require(run("verify",fs,lv).stdout.decode().strip()==record["verification"], "full graph")
        slot = max(slots, key=slots.get)
        for name,data in files.items():
            require(run("salvage",fs,lv,slot,name).stdout==data,"P9 content "+name)
        for name in record["confirmed_absent"]:
            r=run("salvage",fs,lv,slot,name,ok=False)
            require(r.returncode==1 and not r.stdout and r.stderr.splitlines()[-1:]==[b"NovaFS : NotFound"],"P9 absence "+name)


def verify(path, reader=None):
    # Reuse the independently implemented historical table and trace decoders.
    sys.path.insert(0, str(HERE.parent/"nsh_6f1"))
    from verify import check_snapshot
    from oracle import inspect_trace
    sys.path.insert(0, str(HERE.parent/"nsh_6f"))
    from isolation import disk_domain
    summary = Counter()
    with zipfile.ZipFile(path) as z:
        def obj(n):
            return json.loads(z.read(n))
        m=obj("manifest.json")
        require(m["base"]==BASE and len(z.namelist())==len(set(z.namelist())) and set(z.namelist())==set(m["files"])|{"manifest.json"}, "manifest inventory")
        for name, sha in m["files"].items():
            require(Path(name).name==name and digest(z.read(name))==sha, name+": hash")
        resources=obj("resources.json")
        require(len(resources)==len(CELLS) and {r["case"] for r in resources}=={f"T3/{c}/{a}/{s}" for c,a,s in CELLS}, "functional monitoring")
        for r in resources+[obj("exclusive.json")]:
            require(not r["errors"] and r["samples"] and r["min_disk_free_bytes"]>=30<<30, "disk reserve or workload changed")
        ex=obj("exclusive.json")
        require(ex["mode"]=="exclusive" and ex["official_timing"] and ex["peak"]["external_vms"]==0, "exclusive measurement")
        for arch, host in (("aarch64", "arm64"), ("x86_64", "x86_64")):
            host_log = z.read(f"tests-{arch}-apple-darwin.log").decode()
            require("12 passed; 0 failed" in host_log and "1 passed; 0 failed" in host_log
                    and "allocation_failure_reserves_neither_ticket_nor_volume ... ok" in host_log,
                    arch + ": host service and allocation suite")
            for size in (512, 4096):
                require(f"T3_SERIAL sector={size} complete=70" in host_log and
                        f"T3_FULL sector={size} confirmed=227 refused_before_io=1" in host_log,
                        arch + ": serial order and full volume")
            graph = json.loads(re.search(r"T3_GRAPH (\{[^\n]+\})",host_log)[1])
            require(graph["edges"] == [[3,1],[3,2],[4,3]] and graph["after_close_2"] == [[4,3]],
                    arch + ": wait graph")
            historical = z.read(f"prior-t2-{arch}-apple-darwin.log").decode()
            require("62 passed; 0 failed" in historical and "9 passed; 0 failed" in historical
                    and z.read(f"prior-t1-{host}.log").strip()==b"OK 23", arch + ": T1/T2 checks")
        require(b"38 functional cells, 22 reference suites" in z.read("prior-6f.log")
                and obj("prior-6f1.log")["boots"]==10, "historical 6F and 6F.1 evidence")
        epochs=set()
        for case, arch, sector in CELLS:
            stem=cell_name(case,arch,sector)
            record=obj(stem+".json")
            b=record["boot"]
            image=gzip.decompress(z.read(stem+".img.gz"))
            before,after=record["before"],record["after"]
            files=expected_contents(case)
            require(record["arch"]==arch and record["sector"]==sector and not record["exclusive_timing"], stem+": profile")
            require(record["kernel"]==m["kernels"][mode(case)][arch]==b.get("kernel",b.get("kernel_sha256")), stem+": binary")
            require(before["fs"]==after["fs"] and before["lv"]==after["lv"] and after["verified"] and
                    sorted(after["anchors"].values())==[after["generation"]-1,after["generation"]], stem+": head pair")
            require(digest(image)==after["image_sha256"] and after["content_sha256"]=={k:digest(v) for k,v in files.items()} and
                    "/t3-private" in after["confirmed_absent"], stem+": volume")
            if reader:
                verify_p9(reader,image,sector,after,files)
            serial=b["serial"]
            if case not in ("baseline","historical"):
                mark=record["marker"]
                g=re.search(r"before=(\d+) after=(\d+)",mark)
                require(mark in serial and g and int(g[2])==int(g[1])+1 and "T3 root subtree verified metadata BUSY private name aborted" in serial, stem+": atomic publication")
                require("T3 pinned remove aborted reservations released" in serial and "T3 decisions 8 retained quota refused 8 acknowledged" in serial and "pending_replies=8 commits_without_wait=10" in mark and "clients=3" in mark, stem+": backpressure")
                costs=record["commit_costs"]
                require(len(costs)==1+(case=="publication-death") and all(s==0 and w>=3 and f==2 and ipc>=r+w+f for s,r,w,f,ipc in costs),stem+": block requests")
                if case in ("prepare-death","publication-death"):
                    start,end=(("PREPARE first disk read","PREPARE returned peer revoked") if case=="prepare-death"
                               else ("F1 confirmed","F2 confirmed peer revoked"))
                    first=serial.index("T3 "+start)
                    last=serial.index("T3 "+end)
                    require(re.search(r"T3 CLIENT exit [^\r\n]+\r?\nPROC pid=5 niveau=(EL0|3|Ring3|CPL3)[^\n]*sortie=0",serial[first:last],re.I),
                            stem+": actual process exit inside boundary")
                else:
                    require("T3 PEER C11 C++20 READY exit" in serial,stem+": peer")
            else:
                require(record["marker"]=="file-v2" and not record["commit_costs"] and
                        "T3 PUBLICATION" not in serial and after["generation"]>before["generation"],stem+": legacy client")
            if case=="full":
                f=b["saturation"]
                require(f["status"]==23 and f["copies_before_full"]>=1,stem+": full")
            if arch=="x86_64":
                require(b["witness_hashes"]==b["after_hashes"] and b["reset"]==b["after"]==b["witnesses"] and
                        len(b["after"])==3 and all(v==[0]*4 for v in b["after"].values()),stem+": protected media")
                require(b["epoch_sha256"] not in epochs,stem+": epoch reuse")
                epochs.add(b["epoch_sha256"])
                for snap in (b["pre"], b["mounted"], b["end"]):
                    check_snapshot(snap)
                middle=b["independent"]
                if middle:
                    check_snapshot(middle["peer"])
                require(b["receipt"]["hardware_halt"] and b["receipt"]["consumed"] and b["final_lapic"]=={"IRR":[],"ISR":[]},stem+": retirement")
                packed=z.read(b["trace_file"])
                require(digest(packed)==b["trace_sha256"],stem+": trace digest")
                trace=gzip.decompress(packed)
                line=b["hardware"]["peer_line"]
                offset=None if line is None else sum(map(len,trace.splitlines(keepends=True)[:line]))
                key={"hid-first":"hid_rid","disk-first":"disk_rid"}.get(case)
                hw,_=inspect_trace(trace,b["mounted"],b["end"],b["mounted"][key] if key else None,offset)
                require(json.loads(json.dumps(hw))==b["hardware"],stem+": independent trace")
                summary["q35_translations"] += sum(sum(group.values()) for group in hw["translations"].values())
                summary["q35_irqs"]+=sum(hw["interrupts"].values())
                summary["q35_waits"]+=len(hw["waits"])
            else:
                require(b["internal_after"]==b["internal_before"]==b["other_after"]==b["other_before"]==[0]*4,stem+": protected I/O")
                require(b["internal_sha256"] == digest(bytes(1<<20)) and
                        b["other_sha256"] == digest(bytes(range(256))*4096), stem+": protected file hashes")
                if case != "withdraw":
                    require(b["keyboard_observer"]["confined"] and b["keyboard_observer"]["requesters"]==1,
                            stem+": keyboard confinement")
                a=b["storage_apertures"]
                d=SimpleNamespace(root=a["keyboard_bank"],system_ram=a["ram"])
                domain=disk_domain("\n".join(b["iommu_trace"]),d,True)
                require(domain==b["storage_domain"],stem+": storage IOMMU")
                summary["arm_completed_unmaps"]+=domain["completed_unmaps"]
            summary["boots"]+=1
        for arch in ARCHES:
            samples=obj("measure-"+arch+".json")
            require(samples["architecture"]==arch, "benchmark ISA")
            cells=[(c["mode"],c["sector"]) for c in samples["cells"] if "samples" in c]
            require(set(cells)=={(m,s) for m in ("S","X") for s in (512,4096)} and len(cells)==4,"benchmark coverage")
            for c in samples["cells"]:
                if "samples" in c:
                    require(len(c["samples"])==128 and all(r[7][1:]==[0,0] and (c["mode"]=="S" or r[8][2]==2) for r in c["samples"]), "timing cells")
                    summary["host_samples"]+=128
                else:
                    require(len(c["fifo16_heap_delta"])==16 and c["fifo16_drain_ns"]>0,"FIFO progress")
    print(json.dumps(dict(summary,independent_p9_reader=bool(reader)),sort_keys=True))


def saturation(source, output=None, reader=None):
    stem = "t3-full-aarch64-512"
    names = (stem+".json", stem+".img.gz")
    with zipfile.ZipFile(source) as z:
        manifest = json.loads(z.read("manifest.json"))
        data = {n: z.read(n) for n in names}
        row = json.loads(data[names[0]])
        require(manifest["base"] == BASE and all(digest(v)==manifest["files"][k] for k,v in data.items()),
                "preliminary full-volume member hashes")
        require(row["kernel"] == manifest["kernels"]["nominal"]["aarch64"], "preliminary kernel")
        expected = {"copies_before_full":20, "status":23, "remove_status":23,
                    "create_status":23, "space_recovered":False}
        require(row["boot"]["saturation"] == expected, "expected failed recovery")
        image = gzip.decompress(data[names[1]])
        require(digest(image)==row["after"]["image_sha256"], "preliminary volume")
        if reader:
            verify_p9(reader,image,512,row["after"],expected_contents("full"))
        if output:
            meta = {"base":BASE, "source_archive_sha256":digest(source.read_bytes()),
                    "kernels":{"nominal":{"aarch64":row["kernel"]}},
                    "files":{n:digest(v) for n,v in data.items()},
                    "scope":"preliminary ArmVirt T3 build; not counted among final boots"}
            with zipfile.ZipFile(output,"x",compression=zipfile.ZIP_DEFLATED) as dst:
                for n,v in {**data, "manifest.json":encoded(meta)}.items():
                    dst.writestr(n,v)
        print(json.dumps({"kernel":row["kernel"],"result":expected,"independent_p9_reader":bool(reader)},sort_keys=True))

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    sub=ap.add_subparsers(dest="action",required=True)
    p=sub.add_parser("pack");p.add_argument("scratch",type=Path);p.add_argument("archive",type=Path)
    p=sub.add_parser("verify");p.add_argument("archive",type=Path);p.add_argument("--reader",type=Path)
    p=sub.add_parser("saturation");p.add_argument("archive",type=Path);p.add_argument("--output",type=Path);p.add_argument("--reader",type=Path)
    args=ap.parse_args()
    if args.action=="saturation":
        saturation(args.archive,args.output,args.reader)
    elif args.action=="pack":
        pack(args.scratch,args.archive)
    else:
        verify(args.archive,args.reader)
if __name__=="__main__":
    main()
