"""Recheck the published 6F evidence without QEMU or access to any disk image."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path

def expect(value,reason):
    if not value:
        raise ValueError(reason)


def verify(folder):
    with gzip.open(folder/"observations.json.gz","rt") as f:
        observation=json.load(f)
    final=observation["final"]
    refs=observation["references"]
    artifacts=json.loads((folder/"artefacts.json").read_text())
    metrics=json.loads((folder/"mesures.json").read_text())
    for arch,sha in observation["kernels"].items():
        expect(artifacts["artifacts"][f"kernels/{arch}/candidate.elf"]["sha256"]==sha,"candidate hash")
        expect(refs["reg-6e-"+arch]["kernel_sha256"]==sha,"6E kernel identity")
        manuals=final[f"framed-{arch}-manuals-4096"]["commands"]
        for name in ("pwd","cd","ls","cat","head","tail","touch","mkdir","cp","mv","rm","rmdir","df","nsh","wc"):
            for cmd in ("man "+name,name+" --version",name+" --help"):
                expect(sum(c["command"]==cmd for c in manuals)==2,"French/English manual controls")
        for sector in (512,4096):
            hid=final[f"native-{arch}-nominal-{sector}"]
            serial=final[f"framed-{arch}-{sector}"]
            expect(len(serial)==2,"missing cold reboot")
            hid_media=(f"images/{arch}-input-usb-nsh-6f-us.iso" if arch=="aarch64" else
                       "images/q35-input-usb-nsh-6f-us.fat")
            expect(hid["boot_media_sha256"]==artifacts["artifacts"][hid_media]["sha256"],"native boot medium")
            expect(all(r["boot_media_sha256"]==artifacts["artifacts"][f"images/{arch}-input-hid-nsh-6f-us.iso"]["sha256"]
                       for r in serial),"UART boot medium")
            for row in serial:
                expect(row["kernel_sha256"]==sha and row["internal_before"]==row["internal_after"]
                       and row["other_before"]==row["other_after"],"serial confinement")
                expect(row["offline"]["verified"] and row["offline"]["content_sha256"],"P9 independent reader")
                if arch=="x86_64":
                    expect(row["vtd_active"]["vector"]==0x51 and row["vtd_active"]["domains"]["48"]["did"]==1
                           and not row["vtd_retired"]["domains"] and not row["vtd_retired"]["route_present"],
                           "Q35 disk-only tables")
            expect(hid["kernel_sha256"]==sha and hid["internal_before"]==hid["internal_after"]
                   and hid["other_before"]==hid["other_after"],"native confinement")
            if arch=="x86_64":
                expect(hid["refused"] and hid["data_before"]==hid["data_after"] and hid["storage_state"]==7
                       and "admission refusee Route" in hid["serial"],"Q35 native refusal")
            else:
                for row in (hid,hid["reboot"]):
                    disk=row["storage_domain"]
                    expect(row["keyboard_observer"]["confined"] and disk["rid"]==48 and disk["detached"]
                           and disk["completed_unmaps"]==7 and disk["rights"]==[1,1,3,1,2,2,1],
                           "ArmVirt independent retirement")
                a,b,c=hid["offline_verify"]
                expect(a["generation"]<b["generation"]<=c["generation"] and
                       b["content_sha256"]==c["content_sha256"],"durability")
            faults=refs[f"p9-faults-{arch}-{sector}"]
            expect([(r["point"],r["statut_application"],r["destination"]) for r in faults]==
                   [("ecriture",26,"ancien"),("f1",26,"ancien"),("f2",22,"nouveau"),("succes",0,"nouveau")],
                   "transaction oracle")
        for code in ("old-epoch","foreign-rid","foreign-serial","novalogs"):
            refusal=final[f"native-{arch}-{code}-4096"]
            expect(refusal["refused"] and refusal["storage_state"]==7 and refusal["data_before"]==refusal["data_after"],
                   "native scope refusal")
        for code in ("geometry","foreign-rid","foreign-serial"):
            refusal=final[f"framed-{arch}-{code}-4096"]
            expect(refusal["storage_state"]==7 and refusal["canaries_unchanged"],"UART scope refusal")
        expect(all(r["quarantined"] for r in refs["hid-refusal-"+arch]["checks"]),"6D regression")
        role=metrics["durable_save_reference"][arch]
        expect(role["bytes"]==4194304 and role["time_under_1s"]==(role["save_wall_ms"]<1000) and
               role["at_most_64_round_trips"]==(role["with_acknowledged_gifts"]<=64),"performance thresholds")
        expect(refs["p9-contention-"+arch]["vcpus"]==2 and
               refs["block-retirement-"+arch]["kernel_sha256"]==sha,"P9/DMA controls")
    for row in observation.get("resource_observations", []):
        expect(not row["official_timing"] and not row["errors"] and row["min_disk_free_bytes"]>=30*(1<<30),
               "invalid coexistence observations")
    slots=observation["exclusive_observations"]
    expect(sorted(r["case"] for r in slots)==["large","large","stat-latency","stat-latency"] and
           all(r["official_timing"] and r["peak"]["external_vms"]==0 and r["samples"]>0 and
               not r["errors"] and r["min_disk_free_bytes"]>=30*(1<<30) for r in slots),
           "exclusive benchmark slots")
    for pref in ("native-aarch64","framed-x86_64"):
        latency=metrics["native_or_framed_exclusive"][pref+"-stat-latency-4096"]["df_ms"]
        expect(latency["n"]==64 and 0<latency["p50"]<=latency["p95"]<=latency["max"],"df sample")
        io=metrics["native_or_framed_exclusive"][pref+"-large-4096"]["large_io"]
        expect(len(io)==2 and all(op["bytes"]==4194304 and op["elapsed_ms"]>0 for op in io),"4 MiB commands")
        row=final[pref+"-separate-novalogs-4096"]
        row=row[0] if isinstance(row,list) else row
        expect(row["geometry"]["other_novalogs_5n"] and row["other_before"]==row["other_after"],"NOVALOGS witness")
    cut=final["native-aarch64-power-cut-4096"]
    expect(cut["cut_after"][1]>=cut["cut_before"][1]+16 and
           cut["offline_verify"][1]["confirmed_absent"]==cut["offline_verify"][2]["confirmed_absent"]==["/copy"] and
           cut["offline_verify"][1]["content_sha256"]==cut["offline_verify"][2]["content_sha256"],"cut during write")
    expect(final["native-aarch64-isolation-lost-4096"]["storage_domain"]["completed_unmaps"]==0 and
           final["native-aarch64-withdraw-4096"]["storage_state"]==8,"withdrawal or quarantine")
    expect(refs["console-aarch64"]["host_exit"]==0 and refs["console-aarch64"]["kernel_sha256"]==observation["kernels"]["aarch64"],"operator console")
    if (folder/"SHA256SUMS").exists():
        for line in (folder/"SHA256SUMS").read_text().splitlines():
            sha,name=line.split("  ",1)
            expect(Path(name).name==name and hashlib.sha256((folder/name).read_bytes()).hexdigest()==sha,
                   "public checksum")
    print(len(final),"functional cells,",len(refs),"reference suites and witnesses,",len(observation["kernels"]),"release kernels OK")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path)
    verify(p.parse_args().folder)
