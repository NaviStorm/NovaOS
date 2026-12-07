"""Offline cross-check of tables, QEMU traces, NovaFS contents and lease receipts."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import re
import zipfile

from evidence import BASE, CELLS, REFUSALS
from oracle import checked_queue, inspect_trace, require

HID_RIGHTS=(1,1,1,2,3,1,1,1,2,2)
DISK_RIGHTS=(1,1,3,1,2,2,1)

def check_snapshot(s):
    root=s["root"]
    tables=[{int(k):v for k,v in p.items()} for p in s["nonzero_qwords"]]
    require(len(tables)==13 and all(0<=i<512 and 0<v<1<<64 for p in tables for i,v in p.items()), "bank bounds")
    e=[{} for _ in tables]
    def addr(i):return root+4096*i
    h,d=s["hid_rid"],s["disk_rid"]
    require(0<=h<256 and d==48 and h!=d,"duplicate or foreign RID")
    e[0]={0:addr(1)|1}
    for n in (2,3,4):e[n]={0:addr(n+1)|3}
    if s["hid_present"]:
        e[1].update({2*h:addr(2)|1,2*h+1:0x602})
        e[5]={i:addr(16+i)|rights for i,rights in enumerate(HID_RIGHTS,1)}
        require({i//4096:pa|r for i,pa,r in s["hid_pages"].values()}==e[5],"keyboard pages")
    leaves=s["disk_pages"]
    require(len(set(leaves))==len(leaves) and all((1<<20)<=p<256<<20 and p%4096==0 for p in leaves),
            "storage frame ownership")
    if s["disk_present"]:
        require(s["disk_rights"]==list(DISK_RIGHTS) and len(leaves)==7,"storage geometry")
        e[1].update({2*d:addr(9)|1,2*d+1:0x102})
        for page,shift in ((9,39),(10,30),(11,21)):e[page]={0x8000000>>shift&511:addr(page+1)|3}
        e[12]={i:p|DISK_RIGHTS[i] for i,p in enumerate(leaves)}
    else:require(not leaves and not s["disk_rights"],"unexpected disk frames")
    for handle,rid,vector,live in ((4,d,0x51,s["disk_irq"]),(5,h,0x54,s["hid_irq"])):
        if live:e[8].update({2*handle:vector<<16|1,2*handle+1:1<<18|rid})
    require(s["registers"]=={"0x20":root,"0x80":s["head"],"0x88":s["tail"],"0x90":addr(6),
                             "0xb8":addr(8)|0x803,"0x1c":0xc7000000,"0x34":0},"unit registers")
    words=[tables[6].get(i,0) for i in range(512)]
    require(checked_queue(words,s["head"],s["tail"],s["wait"],addr(7),h,d)==s["batches"],"QI contents")
    e[6]=tables[6]
    if s["wait"]:e[7]={0:s["wait"]}
    require(tables==e,"unexpected table entry, mapping, rights or IRTE")
    for role,irq,handle in (("hid",s["hid_irq"],5),("disk",s["disk_irq"],4)):
        if "sources" not in s:continue
        p=s["sources"][role]
        require(p["rid"]==(h if role=="hid" else d) and not any(p["pending"]),"IRQ attribution/pending")
        if irq:
            require(p["command"]&0x406==0x406 and p["msix_control"]&0xc000==0x8000 and
                    p["table0"]==[0xfee00010|handle<<5,0,0,0],"live MSI-X source")
        else:
            require(p["command"]&4==0 and p["msix_control"]&0xc000!=0x8000 and p["table0"][3]&1,
                    "retired source still active")


def verify(archive_path):
    with zipfile.ZipFile(archive_path) as archive:
        require(archive.testzip() is None,"archive CRC")
        def load(name):return json.loads(archive.read(name+".json"))
        m=load("manifest")
        require(m["base"]==BASE and len(archive.namelist())==len(m["files"])+1 and
                set(archive.namelist())==set(m["files"])|{"manifest.json"},"manifest coverage")
        for k,sha in m["files"].items():
            require(Path(k).name==k and hashlib.sha256(archive.read(k)).hexdigest()==sha,"member integrity")
        kernels=m["kernels"]
        epochs=set()
        totals={"boots":0,"interrupts":0,"waits":0,"translations":0}
        for label,sector in CELLS:
            case=label.removeprefix("irq-")
            rows=load(f"q35-{label}-{sector}")
            results=[r for r in rows if "end" in r]
            require(len(results)==(2 if case=="nominal" else 1),"number of boots")
            for boot,r in enumerate(results):
                ident=r["identity"]
                require(r["kernel"]==kernels["x86_64"] and r["sector"]==ident["sector"]==sector and
                        ident["single_attachment"] and ident["separate_internal"] and ident["other_novalogs_5n"],
                        "candidate or medium")
                require(r["epoch_sha256"] not in epochs and bool(boot)==r["reboot"],"boot epoch")
                epochs.add(r["epoch_sha256"])
                require(r["reset"]==r["after"]==r["witnesses"] and all(v==[0]*4 for v in r["after"].values())
                        and len(r["reset"])==3 and r["witness_hashes"]==r["after_hashes"],"protected media")
                pre,both,end=r["pre"],r["mounted"],r["end"]
                independent=r["independent"]
                for s in (pre,both,end,*([independent["peer"]] if independent else [])):check_snapshot(s)
                require(pre["hid_present"] and not pre["disk_present"] and both["hid_irq"] and both["disk_irq"]
                        and not any(end[k] for k in ("disk_irq","hid_irq","hid_present","disk_present")),"lifecycle")
                require(r["receipt"]["hardware_halt"] and r["receipt"]["consumed"] and r["final_lapic"]=={"IRR":[],"ISR":[]},"unpurged endpoints")
                compressed=archive.read(r["trace_file"])
                require(hashlib.sha256(compressed).hexdigest()==r["trace_sha256"],"wrong trace")
                trace=gzip.decompress(compressed)
                peer_line=r["hardware"]["peer_line"]
                offset=None if peer_line is None else sum(map(len,trace.splitlines(keepends=True)[:peer_line]))
                retired=both["hid_rid"] if case=="hid-first" else (both["disk_rid"] if case=="disk-first" else None)
                result,_=inspect_trace(trace,both,end,retired,offset)
                require(json.loads(json.dumps(result))==r["hardware"],"offline IRQ or DMA mismatch")
                for role,handle in (("disk",4),("HID",5)):
                    observed,=re.findall(r"NOVA6F1 "+role+r" retired irq=(\d+) wait=",r["serial"])
                    require(int(observed)==result["interrupts"][handle],"LAPIC consumer/QEMU interrupt total")
                totals["boots"]+=1;totals["interrupts"]+=sum(result["interrupts"].values())
                totals["waits"]+=len(result["waits"])
                totals["translations"]+=sum(sum(v.values()) for v in result["translations"].values())
                if label.startswith("irq-"):
                    irq=r["receipt"]["in_service"] if case=="hid-first" else independent["in_service"]
                    handler,vector=("shared_hid_entry",0x54) if case=="hid-first" else ("disk_entry",0x51)
                    require(irq["handler"]==handler and irq["vector"]==vector and vector in irq["lapic"]["ISR"] and
                            int(irq["pc"],16)>0xffffffff80000000,"withdrawal at actual IRQ handler")
                if retired is not None:
                    p=independent["peer"]
                    require(p["root"]==both["root"]==end["root"] and independent["lapic"]=={"IRR":[],"ISR":[]},
                            "peer or local APIC changed")
                if case=="disk-first":
                    require(p["hid_present"] and not p["disk_present"] and p["hid_irq"] and not p["disk_irq"]
                            and independent["before"]==independent["after"] and independent["denied_status"]==11
                            and independent["hid_after"]>independent["hid_before"] and "SURVIVANT" in r["serial"]
                            and r["terminal"]=="INPUT6D terminal Err(5)","storage cutoff or keyboard continuity")
                else:
                    require(r["terminal"]=="INPUT6D terminal Ok(())","shell terminal")
                    if case=="hid-first":
                        require(not p["hid_present"] and not p["hid_irq"] and p["disk_irq"] and p["disk_pages"]==both["disk_pages"]
                                and all(independent["after"][i]>independent["before"][i] for i in range(3)),
                                "fresh storage read/write/FLUSH")
            if case!="disk-first":
                offline=rows[-1]["offline"]
                require(all(v["verified"] and len(v["anchors"])==2 and v["fs"]==offline[0]["fs"] and
                            v["lv"]==offline[0]["lv"] for v in offline),"P9 identity/anchors")
                if case=="nominal":
                    require(offline[0]["generation"]<offline[1]["generation"]<=offline[2]["generation"] and
                            offline[1]["content_sha256"]==offline[2]["content_sha256"] and
                            set(offline[1]["content_sha256"])=={"/binaire","/texte","/trace"},"persistence")
                else:
                    files=offline[-1]["content_sha256"]
                    require(files["/after"]==files["/f4194304"],"incomplete copy")
        for case in REFUSALS:
            r=load("refusal-"+case)
            require(r["kernel"]==kernels["x86_64"] and r["hid_state"]==7 and
                    r["reset"]==r["protected_after"] and all(v==[0]*4 for v in r["reset"].values()),"negative confinement")
            s=r["retained"];check_snapshot(s)
            if case=="masked-hid":
                check_snapshot(r["mounted"])
                require(r["disk_state"]==7 and s["disk_pages"]==r["mounted"]["disk_pages"] and
                        r["data_after"]==r["disk_boundary"] and "quarantaine cadres=7" in r["serial"],"lost route")
            elif case=="missing-halt":
                require(r["disk_state"]==8 and s["hid_present"] and s["hid_irq"] and not s["disk_present"],"missing halt")
            else:
                require(r["data_after"]==r["data_before"] and not s["disk_present"] and "nsh> " not in r["serial"],"untrusted offer")
        refs=load("regressions")
        for arch,sha in kernels.items():
            require(refs[f"reg-6e-{arch}"]["kernel_sha256"]==sha and all(r["quarantined"] for r in refs[f"hid-refusal-{arch}"]["checks"]),"6D/6E")
            for sector in (512,4096):
                r=refs[f"native-{arch}-nominal-{sector}"]
                require(r["kernel_sha256"]==sha,"6F kernel")
                if arch=="aarch64":
                    require(all(b["storage_domain"]["completed_unmaps"]==7 and b["keyboard_observer"]["confined"] and
                                b["internal_before"]==b["internal_after"] and b["other_before"]==b["other_after"] for b in r["boots"])
                            and r["offline"][1]["content_sha256"]==r["offline"][2]["content_sha256"],"ArmVirt")
                else:require(r["refused"] and r["data_before"]==r["data_after"] and "admission refusee Route" in r["serial"],"legacy gate")
        require(refs["console"]["host_exit"]==0 and refs["console"]["kernel_sha256"]==kernels["x86_64"],"operator")
        require([r["profile"] for r in refs["previous"]]==["6b1","6c"] and
                all(r["terminal"]=="R00" and r["internal_before"]==r["internal_after"] for r in refs["previous"]) and
                refs["previous"][1]["novalogs_refusal"]==["SansBail"],"6B.1/6C")
        require(all(r["kernel_sha256"]==kernels["x86_64"] and r["other_before"]==r["other_after"] and
                    r["offline"]["verified"] for r in refs["framed"]),"Q35 disk-only")
        require(all(r["min_disk_free_bytes"]>=30<<30 and not r["errors"] and not r["official_timing"]
                    for r in load("resources").values()),"resource guard")
        return totals

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("archive",type=Path)
    print(json.dumps(verify(p.parse_args().archive),sort_keys=True))
