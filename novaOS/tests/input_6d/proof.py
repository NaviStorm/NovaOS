"""Collect or verify public, synthetic phase 6D evidence. Python standard library."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile
from types import SimpleNamespace
from observer import validate
from iommu import require

def valid_cell(record):
    if "font" not in record:
        return record["verified_pixels"] == 256  # Historical 16x16 captures.
    from trame import raster
    font = raster(record["width"], record["height"])
    expected = font.glyph(record["glyph"])
    return (record["font"] == "Spleen" and record["verified_pixels"] == len(expected)//3
            and record["cell_sha256"] == hashlib.sha256(expected).hexdigest())


BASE="e1b799332863f0d058bebcebbe6aa5203e82b86d"
FILES=("native","arm-smmu","guests","smp","controllers","regressions","wrap",
       "interactive","window-test","series")
DENIED={"epoch","endpoint","mapping","novalogs","foreign-interface"}
TRACE_NAMES=("x86_64-dma.json.gz","aarch64-dma.json.gz")


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def save(path,obj):
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n")


def percentile(values,p):
    return sorted(values)[(len(values)*p+99)//100-1]


def replay_dma(path):
    data=json.loads(gzip.decompress(path.read_bytes()))
    arm=data["architecture"]=="aarch64"
    if arm:
        fmt="smmuv3_translate_success keyboard sid=0x{} iova=0x{} translated=0x{} perm=0x{} stage={}"
    else:
        fmt="vtd_dmar_translate dev {}:{}.{} iova 0x{} -> gpa 0x{} mask 0x{}"
    log="\n".join(fmt.format(*fields) for fields in data["translations"])
    return validate(log,SimpleNamespace(rid=data["rid"],pages=data["pages"]),arm)


def metrics(data):
    series=data["series"]
    require(len(series)==6,"three boots on each ISA")
    output={}
    for arch in ("aarch64","x86_64"):
        boots=[r for r in series if r["architecture"]==arch]
        require(sorted(r["boot"] for r in boots)==[1,2,3],"boot identity")
        values=[]
        cpu=wall=0.0
        for r in boots:
            samples=r["latency_us"]
            require(len(samples)==384 and r["submissions"] in (769,770) and
                    min(samples)>0 and r["observer"]["confined"] and
                    0<=r["completed_at_drain"]-r["completed_at_withdraw"]<=1,"incomplete series")
            values.extend(samples)
            cpu+=r["measurement"]["cpu_s"]
            wall+=r["measurement"]["wall_s"]
        output[arch]={"boots":len(boots),"samples":len(values),"p50_us":percentile(values,50),
            "p99_us":percentile(values,99),"max_us":max(values),"emulator_cpu_s":round(cpu,4),
            "measurement_wall_s":round(wall,5),"emulator_cpu_s_per_press":round(cpu/len(values),7)}
    return output


def verify(data, folder):
    require(data["base"]==BASE and data["environment"]["selectors"]==48,"base/ABI")
    for name in ("native","arm-smmu"):
        rows={r["case"]:r for r in data[name]}
        require(len(rows)==len(data[name])==14,"hardware scenario matrix")
        for case in DENIED:
            require(rows[case]["submissions"]==0 and rows[case]["quarantined"],"invalid grant accepted")
        for case in ("stalled","reconnect","isolation-lost","wrong-wait"):
            require(rows[case]["quarantined"],"uncertain resources reused")
        for name2 in (("nominal","us") if name=="native" else ("fr","us")):
            r=rows[name2]
            require(r["observer"]["confined"] and r["retrait"].get("wait_matched",r["retrait"].get("sync_consumed")),"retirement")
        if name=="native":
            require(rows["ambiguous"]["other"]==[0]*4 and rows["ambiguous"]["submissions"]==0,"foreign medium")
        else:
            require(rows["inherited"]["blocked_firmware_dma"]>0 and rows["inherited"]["lease"] is False,"firmware counterexample")
    for name in ("native","arm-smmu","guests","smp","regressions","wrap","window-test","interactive","series"):
        for r in data[name]:
            require(len(r["internal_before"])==4 and r["internal_before"]==r["internal_after"],"storage delta")
    require(data["wrap"][0]["submissions"]>=521,"ring wraps")
    require(data["interactive"][0]["transitions"]==10 and valid_cell(data["window-test"][0]["pixels"]),"interactive witnesses")
    video=data["native_video"][0]["pixels"]
    require(video["limine_surface"] and valid_cell(video),"Q35 native framebuffer")
    require(len(data["guests"])==14 and len(data["smp"])==4,"guest matrix")
    for r in data["guests"]+data["smp"]:
        if not r["scenario"].startswith(("malformed","stale")):
            require(valid_cell(r["pixels"]),"visual proof")
        require(r["iso_sha256"] in data["artifacts"]["media"].values(),"unidentified guest image")
    require(len(data["controllers"])==2 and all(len(r["refus"])==7 and all(r["refus"].values()) for r in data["controllers"]),"controller refusals")
    require([r["terminal"] for r in data["regressions"]]==["R00","R00"] and data["regressions"][1]["novalogs_refusal"]==["SansBail"],"regression")
    require(data["control6c"]["writes"]==4 and data["control6c"]["flushes"]==4 and
            all(not any(x.values()) for x in data["control6c"]["internal"].values()),"positive storage control")
    for name in TRACE_NAMES:
        replay=replay_dma(folder/name)
        r=next(row for row in data["series"] if row["boot"]==1 and name.startswith(row["architecture"]))
        require(all(r["observer"].get(k)==v for k,v in replay.items()),"independent translation replay")
    return metrics(data)


def artifacts(root):
    temp=root/"cargo"
    files={}
    media={}
    for arch,target in (("x86_64","x86_64-unknown-none"),("aarch64","aarch64-unknown-none-softfloat")):
        release=temp/target/"release"
        elf=release/"novaos"
        image=elf.read_bytes()
        files[arch]={"kernel":{"file_bytes":len(image),"sha256":sha(elf)}}
        for actor in ("driver","session"):
            embedded={p.read_bytes() for p in release.glob("build/*/out/input-"+actor+".bin")}
            candidates=[e for e in embedded if e in image]
            require(len(candidates)==1,"embedded user ELF")
            blob=candidates[0]
            off=struct.unpack_from("<Q",blob,32)[0]
            size,count=struct.unpack_from("<HH",blob,54)
            segments=[struct.unpack_from("<IIQQQQQQ",blob,off+i*size) for i in range(count)]
            files[arch][actor]={"file_bytes":len(blob),"load_mem_bytes":sum(x[6] for x in segments if x[0]==1),
                                "sha256":hashlib.sha256(blob).hexdigest()}
        for iso in sorted(root.glob(arch+"-input-*.iso")):
            with tempfile.TemporaryDirectory(dir=root) as dest:
                extracted=Path(dest)/"kernel"
                subprocess.run(["xorriso","-osirrox","on","-indev",iso,"-extract","/boot/novaos.elf",extracted],
                               check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                require(sha(extracted)==sha(elf),"ISO/ELF mismatch")
            media[iso.name]=sha(iso)
    return {"elf":files,"media":media}


def collect(root,folder):
    folder.mkdir(exist_ok=True,parents=True)
    data={n:json.loads((root/(n+".json")).read_text()) for n in FILES}
    data["base"]=BASE
    host=(root/"delivery-host.log").read_text()
    pattern=r"down_up=(\d+) p50=(\d+) p99=(\d+) keyboard_bytes=(\d+) composer_bytes=(\d+) set2_bytes=(\d+)"
    host_runs=[list(map(int,m)) for m in re.findall(pattern,host)]
    require(len(host_runs)==2 and host.count("12 passed; 0 failed")==2 and "48 sélecteurs" in host and "Ran 9 tests" in host,"host results")
    data["host"]={arch:dict(zip(("samples","p50_ns","p99_ns","keyboard_bytes","composer_bytes","set2_bytes"),m))
                  for arch,m in zip(("arm64-native","x86_64-rosetta"),host_runs)}
    match=re.search(r"(\d+) fonctions, (\d+) domaines, (\d+) sélecteurs, (\d+) paire",host)
    require(match is not None,"catalogue evidence")
    rows,domains,selectors,cards=map(int,match.groups())
    data["environment"]={"qemu":subprocess.check_output(["qemu-system-aarch64","--version"],text=True).splitlines()[0],
        "rustc":subprocess.check_output(["rustup","run","stable","rustc","-V"],text=True).strip(),
        "selectors":selectors,"catalogue_rows":rows,"catalogue_domains":domains,"paired_cards":cards}
    data["artifacts"]=artifacts(root)
    control=json.loads((root/"continuite-novalogs/cellules/cpu-1/preuve.json").read_text())
    data["control6c"]={"image":control["image"],"writes":control["ecritures_natives"],
        "flushes":control["journal_natif"]["synchronisations"],"usb_bytes_written":control["compteurs_fin"]["usb5n"]["wr_bytes"],
        "internal":{k:control["compteurs_fin"][k] for k in ("sata6c","interne")},"canaries":control["canaris_intacts"]}
    for name in (*TRACE_NAMES,"temoin-novalogs.zip"):
        shutil.copyfile(root/name,folder/name)
    if (root/"native-video.json").is_file():
        data["native_video"]=json.loads((root/"native-video.json").read_text())
    result=verify(data,folder)
    save(folder/"resultats.json",data)
    save(folder/"mesures.json",result)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("evidence",type=Path)
    p.add_argument("--collect",type=Path)
    a=p.parse_args()
    if a.collect:
        collect(a.collect,a.evidence)
    else:
        data=json.loads((a.evidence/"resultats.json").read_text())
        require(verify(data,a.evidence)==json.loads((a.evidence/"mesures.json").read_text()),"measurements differ")
    print("Preuves clavier et mesures vérifiées.")
