"""Denied grants and conservative quarantine in the real Q35 two-domain profile."""
import argparse
import json
import os
import re
import tempfile
from pathlib import Path

from run import (Controller, Grant, Handoff, NOVA, SharedDomain, TAG, Volume, digest,
                 machine, qualification_for, require, session_cli)

CASES=("old-epoch","foreign-rid","foreign-serial","novalogs","wrong-profile",
       "hid-novalogs","masked-hid","missing-halt")

def run(a, vol):
    a.data_volume=vol
    with machine(a,"input-usb-nsh-6f1-us") as (q,d,c,wd):
        box=Handoff(q,d,a.elf)
        identity=vol.verify_backend(q,wd)
        counters={k:q.disk(k) for k in ("internal6d","other6f","other6d")}
        witness_files={"internal":wd/"internal.raw","second":vol.other,"usb":wd/"other.raw"}
        initial={k:digest(v) for k,v in witness_files.items()}
        base=q.disk("data6f")
        q.call("device_add",driver="usb-kbd",id="keyboard",bus="input6d.0",port="1")
        q.call("cont")
        hc=Controller(d)
        q.call("stop")
        box.grant(hc,"novalogs" if a.case=="hid-novalogs" else "nominal")
        box.set(37,0 if a.case=="wrong-profile" else TAG)
        q.call("cont")
        g=None
        evidence={}
        if a.case not in ("wrong-profile","hid-novalogs"):
            c.until(b"NOVA6F demande volume",timeout=15)
            q.call("stop")
            g=Grant(q,d,a.elf,box.epoch)
            g.submit(vol,a.case)
            q.call("cont")
        if a.case in ("masked-hid","missing-halt"):
            c.until(b"nsh> ",timeout=30)
            q.call("stop")
            mounted=d.snapshot(True,True,True,True)
            evidence["mounted"]=mounted
            evidence["disk_boundary"]=q.disk("data6f")
            if a.case=="masked-hid":
                # Tighten the existing source mask. Never grant or forge an IRQ.
                require(d.u32(d.bar+0x300c)==0,"initial MSI-X source")
                d.dword(d.bar+0x300c,1)
                q.call("cont")
            else:
                box.set(0,4)
                q.call("cont")
                q.key("shift",True);q.key("shift",False)
                box.await_state(5)
                # Withhold the controller-halt notice. No device or QI ACK is fabricated.
        c.until(b"INPUT6D terminal Err(",timeout=45)
        c.until(b"\n",c.log.index(b"INPUT6D terminal Err("))
        q.call("stop")
        require(box.get(0)==7,"unproved HID release")
        if a.case=="masked-hid":
            require(g.word(0)==7 and q.disk("data6f")==evidence["disk_boundary"],"common uncertainty escaped")
            retained=d.snapshot(True,True,True,True)
            require(retained["disk_pages"]==mounted["disk_pages"] and retained["wait"]==mounted["wait"] and
                    re.search(rb"NOVA6F quarantaine cadres=[1-9]\d*",c.log),"pinned DMA frames")
        elif a.case=="missing-halt":
            # The healthy disk can release independently. The keyboard stays pinned.
            require(g.word(0)==8 and b"retrait=Ok(())" in c.log,"independent disk retirement")
            retained=d.snapshot(True,False,True,False)
        else:
            require(b"nsh> " not in c.log and q.disk("data6f")==base,"data I/O before authorization")
            require(g is None or g.word(0)==7,"untrusted storage grant")
            retained=d.snapshot(True,False,g is not None,False)
        after={k:q.disk(k) for k in counters}
        require(all(v==[0,0,0,0] for v in after.values()) and after==counters=={k:d.reset_io[k] for k in counters} and
                {k:digest(v) for k,v in witness_files.items()}==initial,"protected medium changed")
        return dict(case=a.case,identity=identity,kernel=digest(a.elf),boot_media=digest(wd/"pio.fat"),
                    hid_state=box.get(0),disk_state=g.word(0) if g else None,protected_sha256=initial,
                    reset={k:d.reset_io[k] for k in counters},protected_after=after,retained=retained,
                    data_before=base,data_after=q.disk("data6f"),serial=c.log.decode(errors="strict"),**evidence)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("case",choices=CASES)
    a=p.parse_args();a.arch="x86_64";a.domain_type=SharedDomain
    a.tmp=Path(os.environ["NOVAOS_TMPDIR"]).resolve(strict=True)
    trees=NOVA.parents[1]
    require(a.tmp.parent==trees/"tmp","private scratch")
    a.base=trees/"diagnostic-uefi-phase5j/novaOS/build"
    a.elf=a.tmp/"cargo/x86_64-unknown-none/release/novaos"
    session_cli.HOST=a.tmp/"outils-hotes/aarch64-apple-darwin/release/novafs"
    with qualification_for(trees,"nominal",functional_label="6F1/refusal/"+a.case),tempfile.TemporaryDirectory(dir=a.tmp) as td:
        vol=Volume(Path(td),4096,novalogs_witness=True)
        try:
            vol.freeze_boot(a.elf)
            a.elf=vol.kernel
            row=run(a,vol)
        finally:vol.close()
    out=a.tmp/f"refusal-{a.case}.json"
    out.write_text(json.dumps(row,indent=2)+"\n")
    print(out.name,"OK")

if __name__=="__main__":main()
