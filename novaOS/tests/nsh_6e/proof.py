"""Collect synthetic results or independently check a published phase 6E evidence folder."""
import argparse
import collections
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys

LAB = Path(__file__).resolve().parents[1]/"input_6d"
sys.path.insert(0,str(LAB))
from iommu import require
# Load the historical checker by file path, avoiding a name collision with this script.
import importlib.util
ref = importlib.util.spec_from_file_location("keyboard6d_proof", LAB/"proof.py")
keyboard = importlib.util.module_from_spec(ref)
ref.loader.exec_module(keyboard)

BASE = "27e7d821e580714f7bd503ef215e880979664fe5"
ARCHES = ("x86_64","aarch64")
SPECIAL = ("revoke","disconnect","owner-lost","exit-code","history-quota")
ZERO = [0,0,0,0]
MEDIA = hashlib.sha256(bytes(1<<20)).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def store(path, obj):
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n")


def hashfile(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def quantiles(values):
    ordered=sorted(values)
    require(bool(ordered) and min(ordered)>0,"missing/zero latency")
    return {f"p{p}_us":ordered[(p*len(values)+99)//100-1] for p in (50,95,99)} | {
        "max_us":ordered[-1],"samples":len(values)}


def collect(folder, work):
    all_rows=[]
    legacy=[]
    keyboard_controls={}
    for arch in ARCHES:
        for layout in ("fr","us"):
            all_rows.append(read(work/f"functional-{arch}-{layout}.json"))
        for case in SPECIAL:
            all_rows.append(read(work/f"{case}-{arch}.json"))
        for boot in (1,2,3):
            for case in ("endurance","pixels"):
                all_rows.append(read(work/f"{case}-{arch}-{boot}.json")|{"boot":boot})
        shutil.copyfile(work/f"trace-{arch}.json.gz",folder/f"{arch}-dma.json.gz")
        keyboard_controls[arch]=read(work/f"reg-6d-{arch}.json")
        for row in keyboard_controls[arch]:
            row.pop("serial",None)
        legacy.extend(read(work/f"uart-{arch}.json"))
    witnesses=[read(work/f"witness-{arch}-{layout}.json") for arch in ARCHES for layout in ("fr","us")]
    result=dict(base=BASE,native=all_rows,witnesses=witnesses,fixtures=read(work/"fixtures.json"),
                operator=read(work/"operator.json"),uart=legacy,
                keyboard_controls=keyboard_controls,smp_storage=read(work/"regressions.json"))
    store(folder/"resultats.json",result)
    host=(work/"host.log").read_text()
    suites=re.findall(r"^test result: ok\. (\d+) passed; 0 failed",host,re.M)
    hist=(work/"historical.log").read_text()
    require(all(token in hist for token in ("15 scénarios", "28 démarrages vérifiés",
                "1 démarrages vérifiés", "Preuves clavier et mesures vérifiées.", "Ran 2 tests","OK")),"historical verifier")
    require("204 fonctions, 17 domaines, 48 sélecteurs, 9 paire(s)" in host and
            "Ran 9 tests" in host and "OK" in host,"catalogue/ABI")
    examples=("focus-open","focus-wait","terminal-decode","terminal-new","terminal-buffered","terminal-closed")
    built={}
    for target in ("x86_64-unknown-none","aarch64-unknown-none-softfloat"):
        built[target]={name:hashfile(work/f"{name}-{target}.rlib") for name in examples}
    store(folder/"hotes.json",dict(rust_test_counts=list(map(int,suites)),abi_checks=9,catalogue=204,
        public_selectors=48,domains=17,examples=built,historical_6c_boots=28,
        reread_storage_control_boots=1,historical_6b1_cases=15,historical_smp_regressions=6))
    store(folder/"mesures.json",verify(folder))


def verify(folder):
    data=read(folder/"resultats.json")
    host=read(folder/"hotes.json")
    require(data["base"]==BASE and host["rust_test_counts"]==[12,12,5,3,9,5,3,9] and
            host["public_selectors"]==48 and host["abi_checks"]==9,"base/host")
    require(len(data["native"])==26,"unexpected native runs")
    measures={}
    for arch in ARCHES:
        runs=[row for row in data["native"] if row["arch"]==arch]
        groups=collections.Counter(row["case"] for row in runs)
        require(groups==dict(functional=2,pixels=3,endurance=3,**{case:1 for case in SPECIAL}),"case count")
        require({r["layout"] for r in runs if r["case"]=="functional"}=={"fr","us"},"layouts")
        require({r["boot"] for r in runs if r["case"]=="pixels"}=={1,2,3} and
                {r["boot"] for r in runs if r["case"]=="endurance"}=={1,2,3},"boots")
        first=next(r for r in runs if r["case"]=="pixels" and r["boot"]==1)
        require(keyboard.replay_dma(folder/f"{arch}-dma.json.gz")==first["translations"],"independent DMA replay")
        timings={"serial":[],"pixels":[],"capture":[]}
        cpu=wall=0.
        startup=set()
        for r in runs:
            require(r["storage_before"]==r["storage_after"]==ZERO and r["storage_sha256"]==MEDIA,"storage")
            require(r["translations"]["confined"] and r["translations"]["requesters"]==1 and
                    r["actors"].endswith("Exit(0))"),"isolation")
            pages=re.fullmatch(r"INPUT6D pages driver=\((\d+), (\d+)\) session=\((\d+), (\d+)\) probe=\((\d+), (\d+)\)",r["pages"])
            require(pages is not None,"startup census")
            driver,stack,data_pages,main_stack,observer,obs_stack=map(int,pages.groups())
            startup.add((driver+stack,data_pages+main_stack,observer+obs_stack))
            require(data_pages+main_stack<=r["last_pages"]<=r["peak_pages"],"page accounting")
            case=r["case"]
            if case in ("disconnect","owner-lost"):
                require(r["quarantine"] and "retirement" not in r,"premature reuse")
            else:
                close=r["retirement"]
                require(close["drained"]-close["before"] in (0,1),"unaccounted reports at withdrawal")
                receipt=close["receipt"]
                if arch=="x86_64":
                    require(receipt["wait_matched"] and receipt["remaining_contexts"]==0 and receipt["head"]==receipt["tail"],"VT-d receipt")
                else:
                    require(receipt["sync_consumed"] and receipt["remaining_streams"]==0 and receipt["producer"]==receipt["consumer"],"SMMU receipt")
                if case in ("exit-code","functional"):
                    require(close["focus_exit_observed"],"exit-before-withdrawal witness")
            if case=="history-quota": require(r["history_entries"]==64,"history")
            if case=="exit-code": require("Exit(7)" in r["actors"],"nonzero shell exit lost")
            if case=="functional":
                require({"private multiline input","private option redacted","Ctrl+C running interpreter","ELF documentation",
                         "Ctrl+D on empty prompt","unknown=127","ambiguous double Tab across physical releases"}.issubset(r["checks"]),"missing functional observation")
            if case=="pixels":
                caret, candidates = 32, 2048  # Historical 16x16 captures.
                if "surface_size" in r:
                    from trame import raster
                    font = raster(*r["surface_size"])
                    caret, candidates = 2*font.dx, 8*font.dx*(font.dy-2)
                    require(r["glyph_sha256"]==hashlib.sha256(font.glyph("q")).hexdigest(),"glyph")
                require(len(r["pixel_samples_us"])==len(r["capture_samples_us"])==96 and
                        {f"{caret} caret pixels/move/erase",f"{candidates} independent pixels for both double-Tab candidates"}.issubset(r["checks"]),"pixel run")
                timings["pixels"].extend(r["pixel_samples_us"])
                timings["capture"].extend(r["capture_samples_us"])
            if case=="endurance":
                require(len(r["samples_us"])==256 and "256 completed echo commands" in r["checks"],"endurance")
                timings["serial"].extend(r["samples_us"])
                cpu+=r["cpu_s"]
                wall+=r["wall_s"]
        require(len(startup)==1 and 0<cpu and 0<wall,"memory/CPU census")
        driver,shell,probe=startup.pop()
        measures[arch]={k:quantiles(v) for k,v in timings.items()}|dict(
            boots_per_timing=3,commands=768,cpu_qemu_s=round(cpu,3),wall_s=round(wall,3),
            driver_pages=driver,shell_start_pages=shell,probe_pages=probe,
            shell_peak_pages=max(r["peak_pages"] for r in runs),page_bytes=4096)
        control={r["case"]:r for r in data["keyboard_controls"][arch]}
        require(len(control)==3 and control["novalogs"]["submissions"]==0 and control["novalogs"]["quarantined"]
                and control["isolation-lost"]["quarantined"],"keyboard negative controls")
        positive=control["nominal" if arch=="x86_64" else "fr"]
        require(positive["observer"]["confined"] and positive["endpoint"]==129 and positive["submissions"]>0,"6D positive control")
        require(all(r["internal_before"]==r["internal_after"] for r in control.values()),"6D storage")
        uart=[(r["sector"],r["suite"]) for r in data["uart"] if r["arch"]==arch and r["result"]=="pass"]
        require(sorted(uart)==sorted((s,n) for s in (512,4096) for n in ("terminal","shell","scripts")),"UART regressions")
        fixtures={r["case"]:r for r in data["fixtures"] if r["arch"]==arch}
        require(set(fixtures)=={"short-report","stale-generation","frame-timeout","detached"},"fixture matrix")
        for case,r in fixtures.items():
            require(r["foreign_denied"] and r["storage_before"]==r["storage_after"] and
                    ("Ok(())" if case=="detached" else "Err(") in r["verdict"],"fixture observations")
    require({r["arch"] for r in data["operator"] if r["eof"] and r["echo"]}==set(ARCHES),"foreground terminal")
    artifacts=read(folder/"artefacts.json")
    witnesses=data["witnesses"]
    require({(r["arch"],r["layout"]) for r in witnesses}=={(a,l) for a in ARCHES for l in ("fr","us")} and len(witnesses)==4,"missing media witness")
    for r in witnesses:
        arch,layout=r["arch"],r["layout"]
        name=f"pio/input-usb-nsh-{layout}.fat" if arch=="x86_64" else f"aarch64-input-usb-nsh-{layout}.iso"
        target="x86_64-unknown-none" if arch=="x86_64" else "aarch64-unknown-none-softfloat"
        require(artifacts[name]["sha256"]==r["media_sha256"] and artifacts[f"actors/{arch}/nsh.elf"]["sha256"]==r["shell_sha256"]
                and artifacts[f"cargo/{target}/release/novaos"]["sha256"]==r["kernel_sha256"],"exercised image identity")
        require(r["shell_pid"]!=r["document_pid"] and r["child_ports"]==6 and r["storage_before"]==r["storage_after"]==ZERO,"document execution")
    require({(r["arch"],r["host_exit"]) for r in data["operator"] if r["echo"]}=={(a,s) for a in ARCHES for s in (0,7)} and len(data["operator"])==4,"host exit status")
    smp=data["smp_storage"]
    require([r["profile"] for r in smp]==["6b1","6c"] and all(r["cpus"]==4 and len(r["smp"])==4 and
            r["terminal"]=="R00" and r["internal_before"]==r["internal_after"] for r in smp) and
            smp[1]["novalogs_refusal"]==["SansBail"],"SMP / storage without grant")
    return measures


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path)
    p.add_argument("--collect",type=Path)
    args=p.parse_args()
    if args.collect:
        args.folder.mkdir(exist_ok=True,parents=True)
        collect(args.folder,args.collect)
    require(verify(args.folder)==read(args.folder/"mesures.json"),"metrics do not match individual runs")
    print("6E OK : 30 sessions USB automatiques, quatre sessions opérateur, huit fixtures et douze suites UART.")
