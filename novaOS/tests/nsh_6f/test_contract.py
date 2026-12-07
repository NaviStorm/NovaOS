"""Host-only tests of the independent lease/evidence checkers. All inputs are synthetic."""
import os
from pathlib import Path
from types import SimpleNamespace
import struct
from unittest.mock import patch
import tempfile
import unittest
from isolation import disk_domain
from volume import Grant, Volume

def model():
    bank=SimpleNamespace(system_ram=(0x40000000,0x50000000),root=0x48000000)
    sequence=["virtio_iommu_attach domain=1 endpoint=48"]
    intervals=[]
    for i,rights in enumerate((1,1,3,1,2,2,1)):
        low=0x08000000+4096*i
        interval=f"domain=1 virt_start={low:#x} virt_end={low+4095:#x}"
        sequence.append(f"virtio_iommu_map {interval} phys_start={0x40000000+4096*i:#x} flags={rights}")
        intervals.append(interval)
    for extent in reversed(intervals):
        sequence.extend(("virtio_iommu_unmap "+extent,"virtio_iommu_unmap_done "+extent))
    sequence.append("virtio_iommu_detach domain=1 endpoint=48")
    return bank,sequence

class Evidence(unittest.TestCase):
    def test_retire_and_pin(self):
        bank,seq=model()
        self.assertEqual(disk_domain("\n".join(seq),bank,True)["completed_unmaps"],7)
        self.assertFalse(disk_domain("\n".join(seq[:8]),bank,False)["detached"])

    def test_direction_alias_and_missing_completion(self):
        bank,seq=model()
        cases=[(1,"flags=1","flags=3"),(2,"phys_start=0x40001000","phys_start=0x40000000"),
               (1,"phys_start=0x40000000","phys_start=0x48000000"),
               (0,"endpoint=48","endpoint=72"),(-2,"unmap_done","unmap")]
        for index,old,new in cases:
            with self.subTest(old=old,new=new):
                broken=seq.copy();broken[index]=broken[index].replace(old,new)
                with self.assertRaises(ValueError):disk_domain("\n".join(broken),bank,True)

    def test_reordered_or_reset(self):
        bank,seq=model()
        for broken in ([seq[-1],*seq[:-1]],seq+["virtio_iommu_system_reset extra"]):
            with self.assertRaises(ValueError):disk_domain("\n".join(broken),bank,True)

    def test_q35_disk_tables_and_irq(self):
        import q35_domain as vtd
        root=0x200000
        pages={root+i*4096:[0]*512 for i in range(7)}
        address=lambda i:root+i*4096
        pages[root][0]=address(1)|1
        pages[address(1)][96:98]=[address(2)|1,0x102]
        for level,shift in enumerate((39,30,21),start=2):
            pages[address(level)][(vtd.IOVA>>shift)&511]=address(level+1)|3
        for i,right in enumerate(vtd.RIGHTS):
            pages[address(5)][i]=(0x800000+i*4096)|right
        pages[address(6)][8:10]=[(0x51<<16)|1,(1<<18)|48]
        unit=dict(ver=0x10,gsts=vtd.RUN,rtaddr=root,cap=1<<10|47<<16)
        bus=SimpleNamespace(read=lambda addr,n:struct.pack("<512Q",*pages[addr]),
                            u64=lambda reg:address(6)|0x803)
        q=SimpleNamespace(call=lambda op:None)
        with patch.object(vtd,"state",return_value={"unites":{"0xfed90000":unit}}):
            active=vtd.snapshot(q,bus)
            for page,idx in ((1,100),(5,0),(6,8),(6,9)):
                slot=pages[address(page)]
                old=slot[idx]
                slot[idx]=old^2
                with self.subTest(page=page,idx=idx),self.assertRaises(ValueError):vtd.snapshot(q,bus)
                slot[idx]=old
            pages[address(1)][96]=0
            pages[address(6)][8]=0
            self.assertEqual(vtd.snapshot(q,bus,active)["domains"],{})

    def test_open_file_and_unique_link(self):
        with tempfile.TemporaryDirectory() as directory:
            volume=Volume.__new__(Volume)
            volume.path=Path(directory)/"volume"
            volume.path.write_bytes(bytes(4096))
            volume.sector=512;volume.size=4096
            volume.fd=os.open(volume.path,os.O_RDONLY|os.O_NOFOLLOW)
            try:
                volume.identity()
                alias=Path(directory)/"alias"
                os.link(volume.path,alias)
                with self.assertRaises(ValueError):volume.identity()
                alias.unlink()
                volume.path.rename(alias)
                volume.path.write_bytes(bytes(4096))
                with self.assertRaises(ValueError):volume.identity()
            finally:volume.close()

    def test_offer_state_published_last(self):
        disk=SimpleNamespace(serial="abcdefghij0123456789",size=1<<20,sector=512)
        def record(case):
            words={}
            grant=Grant.__new__(Grant)
            grant.pa=4096;grant.epoch=(51,82)
            grant.d=SimpleNamespace(qword=lambda addr,value:words.__setitem__((addr-4096)//8,value))
            grant.submit(disk,case)
            self.assertEqual(list(words),[*range(3,12),0])
            self.assertEqual(words[0],2)
            return words
        good=record("nominal")
        for case,field in (("old-epoch",3),("novalogs",5),("foreign-rid",6),("geometry",7),("foreign-serial",9)):
            altered=record(case)
            self.assertEqual([k for k in good if good[k]!=altered[k]],[field])

if __name__=="__main__":
    unittest.main()
