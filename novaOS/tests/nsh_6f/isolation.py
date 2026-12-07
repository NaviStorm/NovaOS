"""Independent decoding of the QEMU VirtIO-IOMMU trace, alongside the 6D SMMU observer."""
import re
from volume import require

def disk_domain(trace,d,retired):
    def events(name):
        return [r for r in trace.splitlines() if r.startswith(name+" ")]
    require(events("virtio_iommu_attach")==["virtio_iommu_attach domain=1 endpoint=48"],"requester/domain")
    maps=events("virtio_iommu_map")
    require(len(maps)==7,"unexpected data mappings")
    pages=[]
    expected=[]
    for i,(line,right) in enumerate(zip(maps,(1,1,3,1,2,2,1),strict=True)):
        rec=re.fullmatch(r"virtio_iommu_map domain=1 virt_start=(0x[0-9a-f]+) virt_end=(0x[0-9a-f]+) phys_start=(0x[0-9a-f]+) flags=([0-9]+)",line)
        require(rec is not None,"malformed map")
        low,high,pa,flags=(int(v,0) for v in rec.groups())
        require(low==0x08000000+i*4096 and high==low+4095 and flags==right and pa%4096==0 and
                d.system_ram[0]<=pa and pa+4096<=d.system_ram[1] and
                (pa+4096<=d.root or pa>=d.root+2*(1<<20)),"extent/direction/owner")
        pages.append(pa)
        expected.append(f"domain=1 virt_start={low:#x} virt_end={high:#x}")
    require(len(set(pages))==7 and not events("virtio_iommu_report_fault"),"alias or unknown DMA")
    removals=[l.removeprefix("virtio_iommu_unmap_done ") for l in events("virtio_iommu_unmap_done")]
    names=[line.split()[0] for line in trace.splitlines() if line.startswith("virtio_iommu_")]
    setup=["virtio_iommu_attach"]+["virtio_iommu_map"]*7
    teardown=["virtio_iommu_unmap","virtio_iommu_unmap_done"]*7+["virtio_iommu_detach"]
    require(names==setup+(teardown if retired else []),"unexpected order, reset or other domain event")
    if retired:
        require(removals==list(reversed(expected)) and
                events("virtio_iommu_detach")==["virtio_iommu_detach domain=1 endpoint=48"],"incomplete retirement")
    else:
        require(not removals and not events("virtio_iommu_detach"),"uncertain pages unexpectedly returned")
    return {"domain":1,"rid":48,"rights":[1,1,3,1,2,2,1],"mapped_pages":len(pages),
            "disjoint_from_keyboard":True,"completed_unmaps":len(removals),"detached":retired}
