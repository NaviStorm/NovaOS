# SPDX-License-Identifier: MIT
"""Reconcile every save from raw IPC and disk witnesses; reopen each captured image read-only."""
import argparse
from collections import Counter
import gzip
import json
from pathlib import Path, PurePosixPath
import re
import statistics
import subprocess
import sys
import tempfile
from types import SimpleNamespace
from zipfile import ZipFile

from evidence import ARCHES, BASE, CELLS, HERE, need, sha

sys.path[:0] = [str(HERE.parent / "novafs_t3"), str(HERE.parent / "nsh_6f1"),
                str(HERE.parent / "nsh_6f"), str(HERE.parent)]
from proofs import verify_p9
from read_meter import parse
from volume import fill_payload
from isolation import disk_domain
from oracle import inspect_trace
import vi_volumes


def verify_media(reader, data, sector, record, files, absent=()):
    need(sha(data) == record["image_sha256"] and record["verified"], "offline media identity")
    need(record["generation"] == max(record["anchors"].values()), "offline generation")
    for path, expected in record["content_sha256"].items():
        need(path in files and sha(files[path]) == expected, "missing published comparison " + path)
    extended = dict(record, confirmed_absent=list(set(record["confirmed_absent"]) | set(absent)))
    verify_p9(reader, data, sector, extended, files)


def protected(z, directory, b, arch):
    if arch == "aarch64":
        for target in ("internal", "other"):
            need(b[target+"_before"] == b[target+"_after"] == [0]*4, "protected Arm I/O")
        need(b["internal_sha256"] == sha(bytes(1<<20)) and b["other_sha256"] == sha(bytes(range(256))*4096),
             "protected Arm hashes")
        need(b["keyboard_observer"]["confined"], "HID confinement")
        apertures = b["storage_apertures"]
        bank = SimpleNamespace(root=apertures["keyboard_bank"], system_ram=apertures["ram"])
        need(disk_domain("\n".join(b["iommu_trace"]),bank,True) == b["storage_domain"],"independent Arm mappings")
    else:
        need(b["witness_hashes"] == b["after_hashes"] and b["reset"] == b["after"] == b["witnesses"]
             and len(b["after"])==3 and all(v==[0]*4 for v in b["after"].values()),"protected Q35 devices")
        packed = z.read(directory + "/" + b["trace_file"])
        need(sha(packed)==b["trace_sha256"],"trace hash")
        observed,_ = inspect_trace(gzip.decompress(packed),b["mounted"],b["end"],None,None)
        need(json.loads(json.dumps(observed))==b["hardware"], "independent Q35 trace")
        need(b["receipt"]["consumed"] and b["receipt"]["hardware_halt"] and b["final_lapic"]=={"IRR":[],"ISR":[]},
             "independent Q35 retirement")


def stopped_save(reader, data, sector, source):
    # The P9 implementation supplied to the verifier can predate every T5 change.
    with tempfile.TemporaryFile() as vol:
        vol.write(data)
        def run(cmd, *args):
            vol.seek(0)
            return subprocess.run([reader, cmd, str(len(data)//4096), str(sector), *args],
                                  stdin=vol,capture_output=True,check=True).stdout
        info = run("inspect")
        fs,lv = re.search(rb"FS=([0-9a-f]{32}) LV=([0-9a-f]{32})",info).groups()
        slots = re.findall(r"slot=(\d+) génération=(\d+)".encode(),info)
        need(len(slots)==2 and len({s for s,g in slots})==2,"two anchors")
        slot = max(slots,key=lambda sg:int(sg[1]))[0]
        run("verify",fs,lv)
        need(run("salvage",fs,lv,slot,"/f4194304")==source, "save source")
        need(run("salvage",fs,lv,slot,"/c4194304")==b"X"+source, "save destination")


def monitor(r):
    need(not r["errors"] and r["samples"]>0 and r["min_disk_free_bytes"] >= 30<<30, "sample/reserve")
    if r["official_timing"]:
        need(r["mode"]=="exclusive" and r["peak"]["external_vms"]==0, "non-exclusive timing")


def series(z, reader, obj, source):
    resources = obj("save/exclusive.json")
    selection = obj("save/selection.json")
    accepted = selection["accepted"]
    need(len(accepted)==len(set(accepted))==5 and not set(accepted).intersection(selection["excluded"]),"independent boots")
    cells = []
    for a,s in CELLS:
        for version in ("base","t5"):
            readings=[]
            for i in accepted+selection["excluded"]:
                label=f"series-{i:02}-{version}-{a}-{s}"
                name="save/"+label
                raw = obj(name+".json")
                measured = parse(z.read(name+".serial").decode(),raw)
                row = obj(name+".result.json")
                need(all(row[k]==v for k,v in measured.items()) and row["kernel_sha256"]==raw["kernel_sha256"]
                     and (row["boot"],row["arch"],row["sector"],row["build"])==(i,a,s,version), "meter replay " + name)
                monitor(resources[label])
                need(raw["source_and_destination_verified"] and row["bytes_source"]==len(source),"save size")
                data=gzip.decompress(z.read(name+".img.gz"))
                need(sha(data)==raw["volume_sha256"],"save medium")
                stopped_save(reader,data,s,source)
                if i in accepted:
                    readings.append(row)
            wall=[r["wall_save_ms"] for r in readings]
            counts=[sum(r["round_trips"].values()) for r in readings]
            cells.append(dict(arch=a,sector=s,build=version,boots=len(wall),wall_ms=wall,
                median_ms=statistics.median(wall),min_ms=min(wall),max_ms=max(wall),
                median_MiB_s=round(4000/statistics.median(wall),4),
                guest_window_ms=[r["guest_save_ms"] for r in readings],
                synchronous=counts,with_gifts=[r["total_with_acknowledged_gifts"] for r in readings],
                rounds_per_boot=[r["round_trips"] for r in readings],device_per_boot=[r["disk_ops"] for r in readings],
                groups=readings[0]["groups"],editor_kib=readings[0]["editor_resident_kib"],
                guest_peak_rss_kib=max(resources[f"series-{i:02}-{version}-{a}-{s}"]["peak"]["guest_rss_kib"] for i in accepted),
                guest_peak_host_cpu_percent=max(resources[f"series-{i:02}-{version}-{a}-{s}"]["peak"]["guest_cpu_percent"] for i in accepted),
                mailbox=[[r["puts"],r["takes"],*r["mailbox_retries"]] for r in readings],
                asynchronous_deposits=[r["asynchronous"]["deposit"] for r in readings],
                passed=sum(r["passes_ipc"] and r["passes_time"] for r in readings),
                kernel_sha256=readings[0]["kernel_sha256"]))
            need(all(r["kernel_sha256"]==readings[0]["kernel_sha256"] for r in readings),"changed kernel in series")
    return cells


def check_meter_refusals(z):
    index=json.loads(z.read("save/selection.json"))["accepted"][0]
    name=f"save/series-{index:02}-t5-x86_64-512"
    serial=z.read(name+".serial").decode()
    raw=json.loads(z.read(name+".json"))
    parse(serial,raw)
    row=re.search(r"SAVE stream=\[[^\]]+\] retries=\[[^\]]+\]",serial).group(0)
    pair=re.search(r"SAVE from=\d+ vers=(\[[^\]]+\])",serial)
    values=json.loads(pair[1])
    index=next(i for i,n in enumerate(values) if n>0)
    values[index]+=1
    take=re.search(r"\btake=(\d+)\b",serial)
    bad={
        "missing_group_reply":serial.replace(row,"",1),
        "duplicate_group_reply":serial.replace(row,row+"\n"+row,1),
        "asymmetric_control":serial[:pair.start(1)]+json.dumps(values)+serial[pair.end(1):],
        "unconsumed_page":serial[:take.start(1)]+str(int(take[1])-1)+serial[take.end(1):],
    }
    for kind,text in bad.items():
        try:
            parse(text,raw)
        except ValueError:
            continue
        raise ValueError("meter accepted malformed capture: "+kind)
    return sorted(bad)


def verify(path, reader):
    source=vi_volumes.contents(4<<20)
    small={"/trace":b"persistant\n", "/t3a":b"alphaT3","/t3b":b"bravoT3"}
    with ZipFile(path) as z:
        obj=lambda name: json.loads(z.read(name))
        manifest=obj("manifest.json")
        names=z.namelist()
        need(manifest["base"]==BASE and len(names)==len(set(names)) and set(names)==set(manifest["files"])|{"manifest.json"},"archive inventory")
        for name,h in manifest["files"].items():
            p=PurePosixPath(name)
            need(not p.is_absolute() and ".." not in p.parts and sha(z.read(name))==h,"member " + name)
        hashes=manifest["kernels"]
        old=[obj(f"before/boot-{i}.json")["boot"]["saturation"] for i in range(1,11)]
        failed=sum(b["remove_status"]==b["create_status"]==23 for b in old)
        need(failed and all(b["copies_before_full"]==20 and b["status"]==23 for b in old),"baseline counterexample")
        traced=obj("before/traced-3.json")
        raw=traced["boot"]["serial"]
        need("tmp record-write error=NoSpace" in raw and "admission NoSpace available=6 reserve=128 deferred=6" in raw,
             "baseline allocation site")
        verify_media(reader,gzip.decompress(z.read("before/traced-3.img.gz")),512,traced["after"],small)
        full=[]; cuts=[]; commits=[]; copies=[]; windows=[]
        for a,s in CELLS:
            for i in range(1,4):
                directory=f"saturation/{i}"
                stem=f"{directory}/t3-full-{a}-{s}"
                r=obj(stem+".json"); b=r["boot"]; f=b["saturation"]
                need(r["kernel"]==hashes["nominal/"+a] and r["arch"]==a and r["sector"]==s,"saturation binary")
                n=f["copies_before_full"]
                need(n>0 and f["status"]==23 and f["remove_status"]==f["create_status"]==0 and f["space_recovered"],"freeing operation")
                data=gzip.decompress(z.read(stem+".img.gz"))
                files=dict(small,**{"/reprise":b"", "/charge":fill_payload(), "/bloc1":fill_payload()})
                verify_media(reader,data,s,r["after"],files,(f"/bloc{n}",f"/bloc{n+1}"))
                protected(z,directory,b,a)
                full.append([a,s,i,n,f["remove_status"],f["create_status"]])
            for prefix in ("t5-tx","tx-cost","hid-copy"):
                stem=f"guest/{prefix}-{a}-{s}"; r=obj(stem+".json"); b=r["boot"]
                profile = "costs" if prefix == "tx-cost" else "nominal"
                need(r["kernel_sha256"]==hashes[profile+"/"+a] and (r["arch"],r["sector"])==(a,s),"transaction kernel")
                m=re.fullmatch(r"T5 explicit bytes=4194304 objects=2 before=(\d+) generation=(\d+) commit_replay=1",r["marker"])
                need(m and int(m[2])==int(m[1])+1 and r["commit_costs"][-1][3]==2,"atomic publication")
                files={"/t3a":small["/t3a"],"/t3b":small["/t3b"],"/f4194304":source,"/t5out":source,"/t5mark":b"4MiBdone"}
                if prefix=="hid-copy":
                    files["/copy"]=source
                    item,=[v for v in b["large_io"] if v["command"]=="cp /f4194304 copy"]
                    need(item["device_delta"]["flush_operations"]>0 and item["elapsed_ms"]>0,"HID copy")
                    copies.append(dict(arch=a,sector=s,**item))
                elif prefix == "tx-cost":
                    w = r["window"]
                    raw = re.findall(r"T5 window calls=(\d+) io=(\[[^\]]+\]) phases=(\[[^\]]+\])", b["serial"])
                    need(len(raw)==1 and int(raw[0][0])==w["application_rounds"]==11 and
                         json.loads(raw[0][1])==w["io"] and json.loads(raw[0][2])==w["block_phases"] and
                         sum(w["block_phases"])==w["io"][3] and w["block_phases"][2]==r["commit_costs"][-1][4] and w["io"][2]==2,
                         "transaction service counters")
                    windows.append(dict(arch=a,sector=s,**w))
                else: commits.append([a,s,int(m[1]),int(m[2]),r["commit_costs"][-1]])
                verify_media(reader,gzip.decompress(z.read(stem+".img.gz")),s,r["after"],files)
                protected(z,"guest",b,a)
            for stage in range(1,5):
                stem=f"guest/cut-{a}-{s}-{stage}";r=obj(stem+".json");b=r["boot"]
                need((r["arch"],r["sector"],r["stage"])==(a,s,stage) and r["kernel_sha256"]==hashes["cuts/"+a],"cut provenance")
                new=r["observed_pair"]=="new"
                need(r["observed_pair"] in ("old","new") and (stage==3 or new==(stage==4)), "cut state")
                need(b["exit"]==92+stage and re.search(r"PROC pid="+str(b["service_pid"])+r" niveau=\S+ pc=0x[0-9a-f]+ sortie="+str(b["exit"]),b["serial"])
                     and "T5 explicit bytes=" not in b["serial"], "death before confirmation")
                need(b["witnesses_before"]==b["witnesses_after"] and all(v==[0]*4 for v in b["witnesses_after"].values()),"protected cut backend")
                verify_media(reader,gzip.decompress(z.read(stem+".img.gz")),s,r["after"],
                             {"/f4194304":source,"/t5out":source if new else b"","/t5mark":b"4MiBdone" if new else b""})
                cuts.append([a,s,stage,r["observed_pair"],r["after"]["generation"]])
        comparison=[]
        for a,s in CELLS:
            name=f"comparison/tx-cost-{a}-{s}.json"
            if name in names:
                record=obj(name)
                measured=record["window"]
                need(measured["io"]==[1042,1047,2,1048] and measured["application_rounds"]==11
                     and measured["block_phases"]==[1040,0,6,2],"first-pass service comparison")
                need("T5 window calls=11 io=[1042, 1047, 2, 1048] phases=[1040, 0, 6, 2]" in record["boot"]["serial"], "comparison trace")
                protected(z,"comparison",record["boot"],a)
                verify_media(reader,gzip.decompress(z.read(name.removesuffix(".json")+".img.gz")),s,record["after"],
                             {"/t3a":small["/t3a"],"/t3b":small["/t3b"],"/f4194304":source,"/t5out":source,"/t5mark":b"4MiBdone"})
                comparison.append(dict(arch=a,sector=s,**measured,kernel=record["kernel_sha256"]))
        resources=obj("guest/resources.json")+obj("host/exclusive.json")
        for r in resources:monitor(r)
        need("48 sélecteurs" in z.read("host/catalog.txt").decode(), "public catalogue")
        host={}
        for a in ARCHES:
            raw=z.read(f"host/host-{a}-apple-darwin.log").decode()
            rows=re.findall(r"test result: ok\. (\d+) passed; (\d+) failed; (\d+) ignored",raw)
            need(rows and all(int(n[1])==0 for n in rows) and raw.count("T5_LARGE")==2 and
                 "grouped_copy_crosses_extents_holes_and_reads_its_own_write ... ok" in raw,"host tests")
            need("2 passed; 0 failed" in z.read(f"host/block-wire-{a}-apple-darwin.log").decode(),"block wire")
            heap=[json.loads(line) for line in z.read(f"host/heap-{a}.jsonl").splitlines()]
            need(Counter(r["sector"] for r in heap)=={512:5,4096:5} and all(r["bytes"]==4<<20 and r["heap_peak_increment_bytes"]>=r["heap_retained_increment_bytes"]>0 for r in heap),"heap measurement")
            host[a]={"tests_passed":sum(int(n[0]) for n in rows),"tests_ignored":sum(int(n[2]) for n in rows),
                     "wire_passed":2,"heap":heap}
        return dict(base=BASE,reader_sha256=sha(reader.read_bytes()),members=len(names),
                    series_selection=obj("save/selection.json"),meter_negative_controls=check_meter_refusals(z),baseline_attempts=len(old),baseline_recovery_failures=failed,
                    saturation=full,transactions=commits,service_cuts=cuts,hid_copy=copies,explicit_costs=windows,comparison=comparison,host=host,
                    saves=series(z,reader,obj,source))


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("archive",type=Path)
    parser.add_argument("--reader",required=True,type=Path)
    args=parser.parse_args()
    print(json.dumps(verify(args.archive,args.reader.resolve(strict=True)),indent=2))
