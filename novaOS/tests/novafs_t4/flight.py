# SPDX-License-Identifier: MIT
"""Withdraw the existing 6F lease with a real FLUSH suspended inside QEMU."""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import select
import struct
import sys
import tempfile
import time
from types import SimpleNamespace

from reboot import TESTS
from volume import NOVA, Volume, require, digest, session_cli
from coexist import qualification_for


class FaultVolume(Volume):
    def drive(self):
        args = super().drive()
        old = f"file={self.path},format=raw"
        require(args[1].count(old) == 1, "expected one authorized P9 backend")
        args[1] = args[1].replace(old, f"file=blkdebug::{self.path},format=raw")
        return args

    def backing_path(self, wd, row):
        name = row["inserted"]["file"]
        if name.startswith("blkdebug:"):
            require(name == "blkdebug::" + str(self.path) and row.get("device") == "data6f",
                    "unexpected fault filter or medium")
            return self.path
        if name.startswith("json:"):
            graph=json.loads(name[5:])
            # Read-only firmware pflash may also be reported as a structured graph.
            # Accept only regular file leaves, with no alternate child or backing.
            def leaf(node):
                if not isinstance(node, dict):
                    raise ValueError("unexpected backend description")
                if node.get("driver")=="file" and set(node) <= {"driver","filename"}:
                    return (wd/node["filename"]).resolve()
                if node.get("driver") in ("raw","blkdebug") and set(node) <= {"driver","file","image"}:
                    children=[v for k,v in node.items() if k in ("file","image")]
                    require(len(children)==1, "ambiguous block filter")
                    return leaf(children[0])
                if node.get("driver")=="qcow2" and set(node)=={"driver","file","backing"}:
                    backing=leaf(node["backing"])
                    require(backing.is_file() and not os.path.samefile(backing,self.path),
                            "unexpected alias in firmware backing file")
                    return leaf(node["file"])
                raise ValueError(f"unknown block graph: {graph}")
            return leaf(graph)
        return super().backing_path(wd, row)


def backend(q, cmd):
    # qemu-io emits two asynchronous notices on the same stdio stream as QMP.
    # Match the JSON response by ID. Reject unrelated text and monitor errors.
    ident = "T4 " + cmd
    req = {"execute":"human-monitor-command", "id":ident,
           "arguments":{"command-line":f'qemu-io data6f "{cmd}"'}}
    q.proc.stdin.write(json.dumps(req).encode()+b"\n")
    q.proc.stdin.flush()
    notices = []
    end = time.monotonic()+8
    while time.monotonic()<end:
        if not select.select([q.proc.stdout],[],[],max(0,end-time.monotonic()))[0]:
            break
        line=q.proc.stdout.readline()
        require(line,"backend QMP EOF")
        start=line.find(b"{")
        message=(line if start<0 else line[:start]).strip().removeprefix(b"blkdebug: ")
        if message:
            require(message in (b"Suspended request 't4'",b"Resuming request 't4'"),
                    f"unexpected backend notice: {message!r}")
            notices.append(message.decode())
        if start>=0:
            reply=json.loads(line[start:])
            if "event" in reply:
                continue
            require(reply.get("id")==ident and reply.get("return","error").strip()=="",
                    f"backend {cmd}: {reply}")
            return notices
    raise TimeoutError(ident)


def ring(domain, pages):
    def idx(page):
        return int.from_bytes(domain.read(page + 2, 2), "little")
    available, used = idx(pages[1]), idx(pages[2])
    first, status = struct.iter_unpack("<QIHH", domain.read(pages[0], 32))
    return dict(available=available, used=used, opcode=domain.u32(pages[3]),
                status=domain.read(pages[5], 1)[0], head=list(first), tail=list(status))


def observe_fault(stage, loss, arch):
    def observe(q,d,c,wd,box,g,vol,witnesses,before,offset):
        gate = f"T4 backend gate F{stage}".encode()
        c.until(gate)
        # STOP can force a host-side flush, causing the next guest FLUSH to skip
        # the file backend and the breakpoint to catch the following generation.
        if arch == "x86_64":
            mounted = d.snapshot(True,True,True,True)
            pages = mounted["disk_pages"]
        else:
            from isolation import disk_domain
            with (wd/"trace").open("rb") as f:
                f.seek(offset)
                trace = f.read().decode()
            mounted = disk_domain(trace,d,False)
            pages = [int(m[1],16) for m in re.finditer(r"^virtio_iommu_map domain=1 .* phys_start=(0x[0-9a-f]+) flags=",trace,re.M)]
        require(len(pages)==len(set(pages))==7, "DMA pages")
        initial_ring = ring(d,pages)
        require(initial_ring["available"]==initial_ring["used"], "gate reached with outstanding I/O")
        baseline = q.disk("data6f")
        notices=backend(q,"break flush_to_disk t4")
        c.until(b"T4 dispatch FLUSH", c.log.index(gate))
        deadline = time.monotonic()+5
        while time.monotonic() < deadline:
            state = ring(d,pages)
            if ((state["available"] - state["used"]) & 65535) == 1 and state["opcode"] == 4:
                break
        else:
            raise RuntimeError("no independently observed pending FLUSH")
        notices.extend(backend(q,"wait_break t4"))
        # STOP can drain block backends. Observe the held ring through qtest while the VM runs.
        pending = ring(d,pages)
        require(((pending["available"]-pending["used"]) & 65535)==1 and
                pending["opcode"]==4 and pending["status"]==255 and
                pending["head"]==[0x08003000,16,1,1] and pending["tail"]==[0x08005000,1,2,0],
                f"invalid outstanding FLUSH: {pending}")
        during=q.disk("data6f")
        # query-blockstats may account a request above the suspended backend.
        # Device completion is established by the used ring and status byte.
        require(during[:2]==baseline[:2] and during[2] in (baseline[2],baseline[2]+1)
                and pending["available"] == (initial_ring["available"]+1)%65536,
                f"wrong FLUSH caught: {baseline}, {during}, {initial_ring}, {pending}")
        g.d.qword(g.pa,7 if loss else 4)
        require(g.word(0)==(7 if loss else 4), "revocation publication")
        # Return from wait_break proves entry to the actual backend. Resume exactly
        # this operation after atomically publishing the withdrawal request.
        notices.extend(backend(q,"resume t4"))
        c.until(b"NOVA6F fin acteurs=",timeout=55)
        start=c.log.index(b"NOVA6F fin acteurs=")
        c.until(b"\n",start)
        q.call("stop")
        serial=bytes(c.log)
        storage=g.word(0)
        require(storage in (7,8), "no terminal lease outcome")
        if loss:require(storage==7 and b"Err(Quarantine)" in serial[start:], "unsafe release after lost ownership")
        after={name:q.disk(name) for name in witnesses}
        require(after==witnesses and all(v==[0]*4 for v in after.values()), "protected media operations")
        require(digest(vol.other)==vol.other_hash and
                digest(wd/"internal.raw")==hashlib.sha256(bytes((wd/"internal.raw").stat().st_size)).hexdigest(),
                "protected contents")
        with (wd/"trace").open("rb") as f:
            f.seek(offset)
            trace=f.read().decode()
        if arch=="aarch64":
            from isolation import disk_domain
            final=disk_domain(trace,d,storage==8)
        elif storage==8:
            final=d.snapshot(True,False,True,False)
        else:
            # Keep direct observations. Some fault paths may mask the IRQ without detaching the RID.
            final=dict(leaf_words=[d.u64(d.root+12*4096+8*i) for i in range(7)],
                       retained_pages=pages, storage_status=storage)
            require(all((v & ~4095)==p for v,p in zip(final["leaf_words"],pages)), "quarantined mapping changed")
        require(notices==["Suspended request 't4'","Resuming request 't4'"], "backend evidence")
        return dict(boot_media_sha256=digest(vol.media if arch=="aarch64" else wd/"pio.fat"),
                    notices=notices,barrier=stage,loss=loss,ring_at_gate=initial_ring,ring=pending,baseline=baseline,backend_at_wait=during,
                    data_after=q.disk("data6f"),storage=storage,mounted=mounted,final=final,
                    protected_before=witnesses,protected_after=after,serial=serial.decode(errors="replace"))
    return observe


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("arch",choices=("aarch64","x86_64"))
    p.add_argument("sector",type=int,choices=(512,4096))
    p.add_argument("stage",type=int,choices=(1,2))
    p.add_argument("cause",choices=("withdraw","loss"))
    args=p.parse_args()
    tmp=Path(os.environ["NOVAOS_TMPDIR"]).resolve(strict=True)
    trees=NOVA.parents[1]
    require(tmp.parent==trees/"tmp","private workspace")
    label=f"t4-flight-{args.arch}-{args.sector}-f{args.stage}-{args.cause}"
    a=SimpleNamespace(arch=args.arch,tmp=tmp,case="nominal",in_service=False,label=label,
                      base=trees/"diagnostic-uefi-phase5j/novaOS/build")
    arm=args.arch=="aarch64"
    if arm:
        from native import trial as boot
    else:
        sys.path.insert(0,str(TESTS/"nsh_6f1"))
        from run import boot,SharedDomain
        a.domain_type=SharedDomain
    session_cli.HOST=tmp/"outils-hotes/aarch64-apple-darwin/release/novafs"
    with qualification_for(trees,"nominal",functional_label=label),tempfile.TemporaryDirectory(dir=tmp) as scratch:
        v=FaultVolume(Path(scratch),args.sector,novalogs_witness=not arm,extra_files=[("/peerpub",b"initial")])
        try:
            initial=v.inspect({"/peerpub":b"initial"})
            frozen=tmp/"frozen/novafs-t4-flight"/args.arch
            v.freeze_boot(frozen/"novaos.elf",frozen/"boot.iso" if arm else None)
            a.elf=v.kernel
            row=boot(a,v,False,after_admission=observe_fault(args.stage,args.cause=="loss",args.arch))
            (tmp/(label+"-observed.json")).write_text(json.dumps(row,indent=2)+"\n")
            expected=b"initial" if args.stage==1 else b"afterF1"
            final=v.inspect({"/peerpub":expected})
            row.update(arch=args.arch,sector=args.sector,initial=initial,offline=final,kernel=digest(a.elf))
            (tmp/(label+".img.gz")).write_bytes(gzip.compress(v.path.read_bytes(),mtime=0))
            (tmp/(label+".json")).write_text(json.dumps(row,indent=2)+"\n")
            print(label,"OK",flush=True)
        finally:
            v.close()


if __name__=="__main__":
    main()
