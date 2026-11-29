"""Collect the final synthetic fixtures using an explicit allowlist; no operator transcript."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

BASE="34c0e63661c83bbdb5be5d5acb13910f095b7dc0"
TARGETS={"x86_64":"x86_64-unknown-none","aarch64":"aarch64-unknown-none-softfloat"}
CASES=("nominal","disk-first","hid-first")
CELLS=[(c,s) for c in CASES for s in (512,4096)]+[("irq-hid-first",4096),("irq-disk-first",4096)]
REFUSALS=("old-epoch","foreign-rid","foreign-serial","novalogs","wrong-profile","hid-novalogs","masked-hid","missing-halt")
PUBLIC="qualification-6f1.zip"

def sha(path):
    with path.open("rb") as stream:return hashlib.file_digest(stream,"sha256").hexdigest()

def build(work,destination):
    members={}
    def add_json(name,data):
        members[name]=(json.dumps(data,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n").encode()
    def load(name):
        return json.loads((work/(name+".json")).read_text())
    kernels={k:sha(work/"cargo"/t/"release/novaos") for k,t in TARGETS.items()}
    for label,sector in CELLS:
        name=f"q35-{label}-{sector}"
        rows=load(name)
        for row in rows:
            if "trace_file" in row:
                trace=row["trace_file"]
                expected=f"trace-{label}-{sector}-{int(row['reboot'])}.txt.gz"
                if trace!=expected or row["kernel"]!=kernels["x86_64"] or row["trace_sha256"]!=sha(work/trace):
                    raise ValueError("candidate/trace identity")
                members[trace]=(work/trace).read_bytes()
        add_json(name+".json",rows)
    for case in REFUSALS:
        name="refusal-"+case
        row=load(name)
        if row["kernel"]!=kernels["x86_64"]:raise ValueError("refusal on another build")
        add_json(name+".json",row)
    refs={}
    for arch,sha256 in kernels.items():
        for sector in (512,4096):
            name=f"native-{arch}-nominal-{sector}"
            r=load(name)
            if r["kernel_sha256"]!=sha256:raise ValueError("6F reference kernel")
            if arch=="x86_64":
                refs[name]={k:r[k] for k in ("kernel_sha256","refused","storage_state","data_before","data_after","serial")}
            else:
                keys=("internal_before","internal_after","other_before","other_after","storage_domain","keyboard_observer","boot_media_sha256")
                refs[name]=dict(kernel_sha256=sha256,boots=[{k:b[k] for k in keys} for b in (r,r["reboot"])],
                                offline=r["offline_verify"])
        for name in ("reg-6e-"+arch,"hid-refusal-"+arch):
            r=load(name)
            if r["kernel_sha256"]!=sha256:raise ValueError("6D/6E identity")
            refs[name]=r
        keys=("case","observer","submissions","retrait","quarantined","internal_before","internal_after")
        refs["hid-"+arch]=[{k:r[k] for k in keys if k in r} for r in load("reg-6d-"+arch)]
    refs["previous"]=load("regressions")
    refs["console"]=load("console-x86_64")
    framed=load("framed-x86_64-separate-novalogs-4096")
    refs["framed"]=[{k:r[k] for k in ("kernel_sha256","vtd_active","vtd_retired","other_before","other_after","offline")} for r in framed]
    hostlogs=("host-prior.log","host-6f.log","host-oracle.log","host-6f-archive.log","host-examples.log","historical.log")
    refs["host"]={name:[s for s in (work/name).read_text().splitlines() if s in ("OK",) or
                         s.startswith(("test result:","Ran ","206 fonctions","50 functional","48 ")) or
                         s.endswith((" OK"," démarrages vérifiés","release kernels OK"))] for name in hostlogs}
    add_json("regressions.json",refs)
    last={}
    for s in (work/"coexistence.jsonl").read_text().splitlines():
        m=json.loads(s)
        if m["case"].startswith("6F1/"):last[m["case"]]=m
    allowed={f"6F1/{c}/{s}" for c,s in CELLS}|{"6F1/refusal/"+c for c in REFUSALS}|{"6F1/console/4096"}
    if not allowed<=last.keys():raise ValueError("missing resource observation")
    resources={k:last[k] for k in sorted(allowed)}
    add_json("resources.json",resources)
    add_json("manifest.json",dict(base=BASE,kernels=kernels,
             emulator_sha256="085ed32ca433172258c779258f435cb44388e5e6f64d9d8fd816c1fd4f27791e",
             ovmf_code="1f767a982e7af4702235e957763ab052f29ae0bdf9f84ee08f03379ef82a70b7",
             ovmf_vars="8c09b326b45951f539619b4d0f33e5e8fdbafa1cca9b173468f9df7e4a7725e0",
             files={k:hashlib.sha256(v).hexdigest() for k,v in members.items()}))
    destination.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(destination/PUBLIC,"w") as archive:
        for name,data in sorted(members.items()):
            info=zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0))
            info.compress_type=zipfile.ZIP_STORED if name.endswith(".gz") else zipfile.ZIP_DEFLATED
            archive.writestr(info,data)
    print(PUBLIC,sha(destination/PUBLIC))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("work",type=Path);p.add_argument("destination",type=Path)
    a=p.parse_args();build(a.work,a.destination)
