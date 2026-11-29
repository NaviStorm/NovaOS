"""QEMU-owned, private, newly formatted P9 file; never accepts a user-supplied disk path."""
import hashlib
import os
from pathlib import Path
import re
import secrets
import stat
import subprocess
import sys

NOVA = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(NOVA/"scripts"), str(NOVA/"tests/nsh_6e"), str(NOVA/"tests/input_6d")]
from iommu import require
from sonde import devices
import session_cli

def digest(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()

def fill_payload():
    return hashlib.shake_256(b"NovaOS 6F ENOSPC").digest(65536)

class Volume:
    def __init__(self, private, sector, large=False, fill=False, novalogs_witness=False, *, extra_files=()):
        require(sector in (512,4096), "logical sector size")
        self.path = private/"unique-p9.raw"
        self.other_slot=11
        self.other = private/"autre-support.raw"
        self.novalogs_witness = novalogs_witness
        if novalogs_witness:
            from importlib.util import module_from_spec, spec_from_file_location
            spec = spec_from_file_location("nova6f_witness_5n", NOVA/"boot/diagnostic-5n/support.py")
            support = module_from_spec(spec)
            spec.loader.exec_module(support)
            support.build(self.other)
            with self.other.open("rb") as raw:
                require(len(support.verify(raw)) == support.SLOTS, "NOVALOGS reservations")
        else:
            with self.other.open("xb") as stream:
                stream.write(bytes(range(256))*4096)
        self.other_hash = digest(self.other)
        self.sector = sector
        self.serial = "6f"+secrets.token_hex(9)
        if large:
            sys.path.insert(0,str(NOVA/"tests"))
            import vi_volumes
            vi_volumes.HOST=session_cli.HOST
            vi_volumes.SIZES=(4<<20,)
            self.path,_=vi_volumes.prepare(private,sector,extra_files=extra_files)
        else:
            files=[("/accent","café\n".encode()),("/examen.nsh",b"echo script-6f\n"),("/marque",b"persistant\n")]
            if fill:
                files.append(("/charge",fill_payload()))
            session_cli.fixture_p9(self.path, sector, extra_files=[*files,*extra_files])
        self.fd = os.open(self.path, os.O_RDONLY|os.O_NOFOLLOW)
        try:
            self.size = os.fstat(self.fd).st_size
            self.identity()
        except BaseException:
            os.close(self.fd)
            raise
    def freeze_boot(self,kernel,iso=None):
        import shutil
        self.kernel=self.path.parent/"test-kernel.elf"
        shutil.copyfile(kernel,self.kernel)
        self.media=None
        if iso is not None:
            self.media=self.path.parent/"test-media.iso"
            shutil.copyfile(iso,self.media)
            extracted=self.path.parent/"kernel-from-iso.elf"
            subprocess.run(["xorriso","-osirrox","on","-indev",self.media,"-extract","/boot/novaos.elf",extracted],
                           check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
            require(digest(self.kernel)==digest(extracted),"boot ISO and selected kernel differ")
            extracted.unlink()

    def inspect(self,expected=None,absent=()):
        self.identity()
        blocks=str(self.size//4096)
        def reader(action,*args):
            with self.path.open("rb") as source:
                return subprocess.check_output([session_cli.HOST,action,blocks,str(self.sector),*args],stdin=source)
        report=reader("inspect")
        fs,lv=re.search(rb"FS=([0-9a-f]{32}) LV=([0-9a-f]{32})",report).groups()
        verification=reader("verify",fs,lv).decode().strip()
        slots=re.findall(r"slot=(\d+) génération=(\d+)".encode(),report)
        require(len(slots)==2,"both P9 anchors")
        slot,generation=max(slots,key=lambda v:int(v[1]))
        for name,data in (expected or {}).items():
            require(reader("salvage",fs,lv,slot,name)==data,"independent content "+name)
        for name in absent:
            with self.path.open("rb") as source:
                result=subprocess.run([session_cli.HOST,"salvage",blocks,str(self.sector),fs,lv,slot,name],
                                      stdin=source,capture_output=True)
            require(result.returncode==1 and not result.stdout and result.stderr.splitlines()[-1:]==[b"NovaFS : NotFound"],
                    "independent absence check "+name)
        return {"confirmed_absent":list(absent),"fs":fs.decode(),"lv":lv.decode(),"generation":int(generation),"verified":True,
                "anchors":{s.decode():int(g) for s,g in slots},"image_sha256":digest(self.path),
                "content_sha256":{name:hashlib.sha256(data).hexdigest() for name,data in (expected or {}).items()},
                "verification":verification}
    def close(self):
        os.close(self.fd)
    def identity(self):
        held = os.fstat(self.fd)
        actual = self.path.lstat()
        require(stat.S_ISREG(actual.st_mode) and actual.st_nlink==1 and
                os.path.samestat(actual,held) and actual.st_size==self.size and
                self.size>0 and self.size%self.sector==0,"exclusive regular volume")
    def drive(self):
        self.identity()
        require(all(c not in str(self.path) for c in ",:\n"),"unsafe path")
        return ["-drive",f"if=none,id=data6f,file={self.path},format=raw,cache=writeback,rerror=report,werror=report",
                "-drive",f"if=none,id=other6f,file={self.other},format=raw",
                "-device",f"virtio-blk-pci,bus=pcie.0,addr={self.other_slot:x},id=otherunit6f,drive=other6f,iommu_platform=on,ats=off,disable-legacy=on"]
    def disk(self,arm):
        return (f"virtio-blk-pci,bus=pcie.0,addr=6,id=disk6f,drive=data6f,serial={self.serial},"
                f"disable-legacy=on,iommu_platform=on,ats=off,num-queues=1,vectors={0 if arm else 2},"
                f"logical_block_size={self.sector},physical_block_size={self.sector}")
    def arm_args(self):
        opts=["-machine","msi=off","-device",
              "virtio-iommu-pci,id=dataunit,bus=pcie.0,addr=5,granule=4k,aw-bits=48,boot-bypass=off",
              *self.drive(),"-device",self.disk(True)]
        for trace in ("virtio_iommu_attach","virtio_iommu_detach","virtio_iommu_map","virtio_iommu_unmap",
                      "virtio_iommu_unmap_done","virtio_iommu_report_fault","virtio_iommu_system_reset",
                      "virtio_iommu_device_reset_exit","virtio_blk_handle_write","virtio_blk_handle_read"):
            opts.extend(["-trace",trace])
        return opts
    def backing_path(self, wd, row):
        return (wd / row["inserted"]["file"]).resolve()
    def verify_backend(self,q,wd):
        self.identity()
        nodes=list(devices(q.call("query-pci")))
        disk,=[p for p in nodes if p["qdev_id"]=="disk6f"]
        require((disk["bus"],disk["slot"],disk["function"])==(0,6,0),"storage requester")
        records=q.call("query-block")
        def backing(row):
            return self.backing_path(wd, row)
        data,=[b for b in records if b.get("device")=="data6f"]
        require(data["inserted"]["drv"]=="raw" and not data["inserted"]["ro"] and
                data["inserted"]["image"]["virtual-size"]==self.size and
                "disk6f" in data.get("qdev","").split("/") and backing(data)==self.path and
                sum(os.path.samefile(backing(row),self.path) for row in records
                    if "inserted" in row and backing(row).is_file())==1,"backend and unique QEMU attachment")
        internal,=[b for b in records if b.get("device")=="internal6d"]
        require(backing(internal)==(wd/"internal.raw").resolve() and
                not os.path.samefile(self.path,backing(internal)),"protected volume must be distinct")
        extra,=[b for b in records if b.get("device")=="other6f"]
        require(backing(extra)==self.other and all(not os.path.samefile(self.other,path)
                for path in (self.path,backing(internal))),"independent second witness")
        return {"rid":48,"other_rid":self.other_slot*8,"sectors":self.size//self.sector,"sector":self.sector,
                "separate_internal":True,"single_attachment":True,"other_novalogs_5n":self.novalogs_witness}

class Grant:
    def __init__(self,q,d,elf,epoch=None):
        lines=subprocess.check_output(["llvm-nm","--defined-only","-S",elf],text=True).splitlines()
        symbol,=[s.split() for s in lines if s.endswith(" NOVA6F_VOLUME")]
        require(int(symbol[1],16)==4096,"dedicated page")
        txt=q.call("human-monitor-command",**{"command-line":"gva2gpa 0x"+symbol[0]}).strip()
        require(re.fullmatch(r"(?:gpa: )?0x[0-9a-fA-F]+",txt) is not None,"mailbox VA")
        self.pa=int(txt.split()[-1],16)
        lo,hi=d.system_ram
        require(self.pa%4096==0 and lo<=self.pa and self.pa+4096<=hi and
                (not hasattr(d,"root") or self.pa+4096<=d.root or self.pa>=d.root+(2<<20)),"private mailbox")
        self.d=d
        self.epoch=(self.word(1),self.word(2))
        require(self.word(0)==1 and any(self.epoch) and
                (epoch is None or tuple(epoch)==self.epoch),"fresh independent storage request")
    def word(self,i):
        return self.d.u64(self.pa+8*i)
    def submit(self,vol,case):
        serial=vol.serial.encode()
        words=[*self.epoch,int.from_bytes(b"N6FDATA1","little"),48,vol.size//vol.sector,vol.sector]
        words.extend(int.from_bytes(serial[i:i+8],"little") for i in (0,8,16))
        if case=="foreign-rid": words[3]=72
        elif case=="old-epoch": words[0]^=1
        elif case=="geometry": words[4]+=1
        elif case=="foreign-serial": words[6]^=1
        elif case=="novalogs": words[2]=int.from_bytes(b"NovaOS/Q","little")
        for i,value in enumerate(words,3):self.d.qword(self.pa+8*i,value)
        self.d.qword(self.pa,2)
