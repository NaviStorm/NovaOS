# SPDX-License-Identifier: MIT
"""Crash the user file service after a completed barrier, then start a separate VM."""
import argparse
import gzip
import hashlib
import json
import os
import re
import struct
import sys
import subprocess
import tempfile
from pathlib import Path
from types import SimpleNamespace

TESTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TESTS / "nsh_6f"))
from volume import NOVA, Volume, digest, require, session_cli
from coexist import qualification_for


def death_observer(stage, relay):
    code = (90 if relay else 80) + stage
    marker = (f"T4 BLOCK RELAY EXIT F{stage}" if relay else f"T4 FILE SERVICE EXIT after F{stage}").encode()

    def observe(q, domain, console, work, box, grant, volume, witnesses, before, offset):
        console.until(marker)
        console.until(f"sortie={code}".encode(), console.log.index(marker))
        if relay:
            console.until(b"T4 ledger commit_error=", console.log.index(marker), timeout=45)
            console.until(b"\n",console.log.index(b"T4 ledger commit_error="))
        q.call("stop")
        serial = bytes(console.log)
        match = re.search(rb"DEBUG pid=(\d+) " + marker, serial)
        require(match is not None, "file service identity from kernel debug provenance")
        exit_record = rb"PROC pid=" + match[1] + rb" niveau=\S+ pc=0x[0-9a-f]+ sortie=" + str(code).encode()
        require(re.search(exit_record, serial[match.end():]), "kernel did not record that actor exiting")
        require(b"T3 PUBLICATION before=" not in serial, "unexpected confirmation")
        if relay:
            gate=serial.index(f"T4 backend gate F{stage}".encode())
            submit=serial.index(b"T4 dispatch FLUSH",gate)
            require(gate<submit<match.start() and serial.count(b"T3 F1 confirmed")==stage-1,
                    "relay died outside the selected publication barrier")
            status=re.search(rb"T4 ledger commit_error=(\d+) query_error=0 state=(\d+)",serial[match.end():])
            require(status and int(status[2])==(8 if stage==1 else 10) and
                    (int(status[1]) in (21,26) if stage==1 else int(status[1])==22),
                    f"unexpected surviving file service ledger: {serial[-850:]!r}")
        after = {key: q.disk(key) for key in witnesses}
        require(witnesses == after and all(v == [0]*4 for v in after.values()), "protected disk I/O")
        hashes = {"internal": digest(work / "internal.raw"), "other": digest(volume.other)}
        require(hashes["other"] == volume.other_hash and
                hashes["internal"] == hashlib.sha256(bytes((work / "internal.raw").stat().st_size)).hexdigest(),
                "protected disk contents")
        if "other6d" in after:
            hashes["usb"] = digest(work / "other.raw")
            require(hashes["usb"] == hashlib.sha256(bytes((work / "other.raw").stat().st_size)).hexdigest(),
                    "other USB contents")
        data = q.disk("data6f")
        require(data[1] > before[1] and data[2] >= before[2] + stage, "missing backend writes or FLUSH")
        with (work / "trace").open("rb") as trace:
            trace.seek(offset)
            events = [s.decode().strip() for s in trace
                      if s.startswith((b"virtio_iommu_", b"smmuv3_cmdq_opcode", b"vtd_inv_desc_"))]
        if (work/"pio.fat").exists():
            dma=domain.snapshot(True,True,True,True) if grant.word(0)==3 else {"mailbox":grant.word(0)}
            medium=work/"pio.fat"
        else:
            from isolation import disk_domain
            dma=disk_domain("\n".join(events),domain,grant.word(0)==8)
            medium=volume.media
        return dict(serial=serial.decode(errors="replace"), service_pid=int(match[1]), exit=code,
                    boot_media_sha256=digest(medium), dma=dma,
                    witnesses_before=witnesses, witnesses_after=after, witness_hashes=hashes,
                    data_before=before, data_at_exit=data, storage_mailbox=grant.word(0),
                    keyboard_mailbox=box.get(0), iommu_events=events,
                    epoch_sha256=hashlib.sha256(struct.pack("<2Q", *box.epoch)).hexdigest())
    return observe


def offline_reader(volume, pinned):
    sys.path.insert(0,str(NOVA.parent/"novaFS/lab/transactions_t4"))
    from recover import examine
    report=examine(session_cli.HOST,volume.path,volume.sector,pinned["fs"],pinned["lv"])
    require(report["volume"]=="VerifiedPair","offline recovery check")
    report["peerpub_by_slot"]={}
    for slot in (0,1):
        with volume.path.open("rb") as f:
            value=subprocess.check_output([session_cli.HOST,"salvage",str(volume.size//4096),
                str(volume.sector),pinned["fs"],pinned["lv"],str(slot),"/peerpub"],stdin=f)
        report["peerpub_by_slot"][str(slot)]=value.decode("ascii")
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("arch", choices=("aarch64", "x86_64"))
    p.add_argument("sector", type=int, choices=(512, 4096))
    p.add_argument("barrier", type=int, choices=(1, 2))
    p.add_argument("--relay", action="store_true", help="kill the block relay after lower FLUSH completion")
    args = p.parse_args()
    tmp = Path(os.environ["NOVAOS_TMPDIR"]).resolve(strict=True)
    trees = NOVA.parents[1]
    require(tmp.parent == trees / "tmp", "campaign scratch")
    prefix = "t4-relay" if args.relay else "t4"
    name = f"{prefix}-f{args.barrier}-{args.arch}-{args.sector}"
    a = SimpleNamespace(tmp=tmp, arch=args.arch, sector=args.sector, case="t4-recovery",
                        label=name, in_service=False, record_storage_apertures=True,
                        recovery_text="initial" if args.barrier == 1 else "afterF1",
                        base=trees / "diagnostic-uefi-phase5j/novaOS/build")
    arm = args.arch == "aarch64"
    if arm:
        from native import trial as boot
    else:
        sys.path.insert(0, str(TESTS / "nsh_6f1"))
        from run import boot, SharedDomain
        a.domain_type = SharedDomain
    session_cli.HOST = tmp / "outils-hotes/aarch64-apple-darwin/release/novafs"
    expected = {"/peerpub": a.recovery_text.encode()}
    with qualification_for(trees, "nominal", functional_label=name), tempfile.TemporaryDirectory(dir=tmp) as private:
        vol = Volume(Path(private), args.sector, novalogs_witness=not arm, extra_files=[("/peerpub", b"initial")])
        try:
            def freeze(feature):
                frozen = tmp / "frozen" / feature / args.arch
                vol.freeze_boot(frozen / "novaos.elf", frozen / "boot.iso" if arm else None)
                a.elf = vol.kernel
                require(digest(a.elf) == digest(frozen / "novaos.elf"), "kernel copy")
                return digest(a.elf)
            initial = vol.inspect({"/peerpub": b"initial"})
            feature = "relay" if args.relay else "exit"
            fault = freeze(f"novafs-t4-{feature}-f{args.barrier}")
            crash = boot(a, vol, False, after_admission=death_observer(args.barrier,args.relay))
            after = vol.inspect(expected)
            after["diagnostics"] = offline_reader(vol,initial)
            slot = max(after["anchors"], key=after["anchors"].get)
            for index, file_contents in after["diagnostics"]["peerpub_by_slot"].items():
                require(file_contents == (a.recovery_text if index==slot else "initial"), "previous-generation contents")
            captured = tmp / (name + ".img.gz")
            captured.write_bytes(gzip.compress(vol.path.read_bytes(), mtime=0))
            require(hashlib.sha256(gzip.decompress(captured.read_bytes())).hexdigest() == after["image_sha256"],
                    "frozen crash image")
            recovery = freeze("novafs-transactions-t3")
            reboot = boot(a, vol, True)
            final = vol.inspect(expected)
            require(initial["fs"] == after["fs"] == final["fs"] and
                    initial["lv"] == after["lv"] == final["lv"] and
                    initial["generation"] <= after["generation"] <= final["generation"], "lineage")
            require(crash["epoch_sha256"]!=reboot["epoch_sha256"],"new VM reused a boot epoch")
            require("T3 PUBLICATION" not in reboot["serial"], "uninstrumented recovery guest")
            result = dict(arch=a.arch, sector=a.sector, stage=args.barrier, crash_kernel=fault,
                          recovery_kernel=recovery, initial=initial, stopped_service=crash,
                          offline=after, fresh_vm=reboot, final=final)
            (tmp / (name + ".json")).write_text(json.dumps(result, indent=2) + "\n")
            print(name, "OK", flush=True)
        finally:
            vol.close()


if __name__ == "__main__":
    main()
