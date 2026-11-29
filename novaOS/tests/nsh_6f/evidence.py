"""Collect 6F observations, preserving their input path and executable identity."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import re
from volume import require, digest

TARGETS={"aarch64":"aarch64-unknown-none-softfloat","x86_64":"x86_64-unknown-none"}
BASE="bcc84c7ea1916a2e56d7a6428666500e7f458b2b"

def safe(value):
    text=json.dumps(value,ensure_ascii=False,sort_keys=True)
    require(all(s not in text for s in ("/Users/","/private/","PRIVATE KEY-----","github_pat_","ghp_")),
            "unexpected private or host-specific data in public observations")
    return value

def percentile(values,p):
    ordered=sorted(values)
    return ordered[max(0,(p*len(ordered)+99)//100-1)]

def collect(tmp):
    hashes={a:digest(tmp/"cargo"/t/"release/novaos") for a,t in TARGETS.items()}
    result={"base":BASE,"kernels":hashes,"final":{},"intermediate":{},"references":{},"hosts":{}}
    metrics={}
    for ext in ("framed-*.json","native-*.json"):
        for path in sorted(tmp.glob(ext)):
            doc=safe(json.loads(path.read_text()))
            head=doc[0] if isinstance(doc,list) else doc
            if head.get("kernel_sha256")!=hashes[head["arch"]]:
                result["intermediate"][path.stem]=doc
                continue
            rows=doc if isinstance(doc,list) else [doc]+([doc["reboot"]] if "reboot" in doc else [])
            for r in rows:
                require(r["kernel_sha256"]==hashes[r["arch"]],"mixed kernel identities")
                require(re.fullmatch("[0-9a-f]{64}",r["boot_media_sha256"]),"missing boot media identity")
                if "internal_before" in r:
                    require(r["internal_before"]==r["internal_after"],"internal operations")
                    require(r["other_before"]==r["other_after"],"secondary media operations")
                else:
                    require(r["storage_state"]==7 and r["canaries_unchanged"],"missing refusal observation")
            versions=head.get("offline_verify")
            if versions:
                require(len(versions)==3 and len({(v["fs"],v["lv"]) for v in versions})==1 and
                        versions[0]["generation"]<=versions[1]["generation"]<=versions[2]["generation"],
                        "filesystem identity or generation receded across reboot")
            result["final"][path.stem]=doc
            if head.get("commands") and head["commands"][0].get("enter_prompt_ms") is not None:
                times=[c["enter_prompt_ms"] for c in head["commands"]]
                require(times and min(times)>0,"empty timing")
                m=dict(sample=len(times),enter_prompt_p50_ms=percentile(times,50),enter_prompt_p95_ms=percentile(times,95),
                       enter_prompt_max_ms=max(times),large_io=head.get("large_io",[]))
                cpu=head.get("first_vm_and_observer_child_cpu_s",head.get("vm_and_observer_child_cpu_s"))
                if cpu is not None:m["child_cpu_s"]=cpu
                m["guest"]=re.findall(r"(?:NOVA6F pages|INPUT6D pages|NSH6E pages|INPUT6D ticks)[^\r\n]*",head["serial"])
                samples=head.get("df_samples_ms")
                if samples:
                    require(len(samples)==64 and min(samples)>0,"invalid warmed df latency sample")
                    m["df_ms"]=dict(n=len(samples),p50=percentile(samples,50),p95=percentile(samples,95),max=max(samples))
                metrics[path.stem]=m
    for prefix in ("save-","save-ipc-","uart-","reg-6e-","reg-6d-"):
        for arch in TARGETS:
            path=tmp/(prefix+arch+".json")
            if path.is_file():result["references"][path.stem]=safe(json.loads(path.read_text()))
    for pattern in ("regressions.json","console-aarch64.json","hid-refusal-*.json","p9-faults-*.json","block-retirement-*.json","p9-contention-*.json"):
        for path in tmp.glob(pattern):
            rows=json.loads(path.read_text())
            if path.name.startswith("p9-faults"):
                for item in rows:
                    name=item.pop("dossier")
                    require(Path(name).name==name,"fault-cell directory")
                    directory=tmp/"pannes"/name
                    for boot in ("sauvegarde","reprise"):
                        run=json.loads((directory/(boot+".vm.json")).read_text())
                        require(run["elf_sha256"]==hashes[item["arch"]],"fault cell used another executable")
                        item[boot+"_iso_sha256"]=run["iso_sha256"]
                    item["kernel_sha256"]=hashes[item["arch"]]
                    for image,field in (("initiale.raw","initiale_sha256"),("data.raw","arret_sha256"),("reprise.raw","reprise_sha256")):
                        require(digest(directory/image)==item[field],"P9 raw image hash")
            result["references"][path.stem]=safe(rows)
    for path in sorted(tmp.glob("fs-host-*.log")):
        cases=re.findall(r"^test ([A-Za-z0-9_:]+) \.\.\. ok$",path.read_text(),re.M)
        sums=re.findall(r"^test result: ok\. (\d+) passed; 0 failed;",path.read_text(),re.M)
        require(len(cases)==sum(map(int,sums))>0,"host suite count")
        result["hosts"][path.stem]=dict(pass_count=len(cases),tests=cases)
    load=tmp/"coexistence.jsonl"
    if load.exists():result["resource_observations"]=[safe(json.loads(line)) for line in load.read_text().splitlines()]
    exclusive=tmp/"exclusive.jsonl"
    if exclusive.exists():
        result["exclusive_observations"]=[safe(json.loads(line)) for line in exclusive.read_text().splitlines()]
    benchmarks={}
    for arch in TARGETS:
        elapsed=result["references"].get("save-"+arch)
        ipc=result["references"].get("save-ipc-"+arch)
        if elapsed and ipc:
            benchmarks[arch]={
                "profile":"UART/P9 durable editor save, 4 MiB, 4096-byte sectors",
                "operations":ipc["disk_ops"],"round_trips":ipc["round_trips"],
                "with_acknowledged_gifts":ipc["total_with_acknowledged_gifts"],
                "bytes":elapsed["octets"],"save_wall_ms":elapsed["wall_save_ms"],
                "logical_MiB_s":round(elapsed["octets"] / (1<<20) * 1000 / elapsed["wall_save_ms"],4),
                "child_cpu_s_entire_run":elapsed["whole_run_child_cpu_s"],
                "editor_resident_kib_open_navigation_save":elapsed["resident_vi_kio"],
                "metered_guest_save_ms":ipc["guest_save_ms"],"asynchronous":ipc["asynchronous"],
                "time_under_1s":elapsed["wall_save_ms"]<1000,
                "at_most_64_round_trips":ipc["total_with_acknowledged_gifts"]<=64,
            }
    legacy=tmp/"host-6e.log"
    if legacy.exists():
        totals=[int(v) for v in re.findall(r"^test result: ok\. (\d+) passed; 0 failed;",legacy.read_text(),re.M)]
        require(len(totals)==8 and sum(totals)==58,"incomplete host regressions")
        result["hosts"]["legacy-6b1-6c-6d-6e"]=dict(passed_native_arm64=29,passed_rosetta_x86_64=29,suite_totals_in_log_order=totals)
    checker=tmp/"host-observer.log"
    if checker.exists():
        log=checker.read_text()
        tests=re.findall(r"^(test_\w+) \(.*\) \.\.\. ok$",log,re.M)
        require(len(tests)==6 and log.strip().endswith("OK"),"host lease observer tests")
        result["hosts"]["lease-observer"]=dict(tests=tests)
    return result,dict(native_or_framed_exclusive=metrics,durable_save_reference=benchmarks)

def write(tmp,output):
    report,metrics=collect(tmp)
    raw=json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2).encode()+b"\n"
    output.mkdir(parents=True,exist_ok=True)
    file=output/"observations.json.gz"
    file.write_bytes(gzip.compress(raw,compresslevel=9,mtime=0))
    require(gzip.decompress(file.read_bytes())==raw,"public archive mismatch")
    (output/"mesures.json").write_text(json.dumps(metrics,indent=2,sort_keys=True)+"\n")
    print(len(report["final"]),"final;",len(report["intermediate"]),"intermediate;",len(report["references"]),"reference suites")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("work",type=Path); p.add_argument("output",type=Path)
    a=p.parse_args()
    write(a.work,a.output)
