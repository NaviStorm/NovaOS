"""Validate translation traces emitted by the emulated IOMMU, apart from the guest."""
import re
from collections import Counter
from iommu import PAGE, require

ARM = re.compile(r"smmuv3_translate_success \S+ sid=0x([\da-f]+) iova=0x([\da-f]+) translated=0x([\da-f]+) perm=0x([\da-f]+) stage=(\d+)")
VTD = re.compile(r"vtd_dmar_translate dev ([\da-f]+):([\da-f]+)\.([\da-f]+) iova 0x([\da-f]+) -> gpa 0x([\da-f]+) mask 0x([\da-f]+)")


def validate(trace, domain, arm):
    pages = {iova: (name, phys, rights) for name, (iova, phys, rights) in domain.pages.items()}
    hits = Counter()
    pattern = ARM if arm else VTD
    prefix = "smmuv3_translate_success" if arm else "vtd_dmar_translate"
    for line in trace.splitlines():
        if prefix not in line:
            continue
        match = pattern.search(line)
        require(match is not None, "unrecognised translation trace")
        values = [int(x, 16) for x in match.groups()]
        if arm:
            rid, address, phys, perm, stage = values
            require(stage == 2, "unexpected SMMU translation stage")
        else:
            bus, slot, function, address, phys, mask = values
            rid = bus << 8 | slot << 3 | function
            require(mask == PAGE-1, "unexpected VT-d page size")
        require(rid == domain.rid, "translation for foreign requester")
        page = address & -PAGE
        require(page in pages, "I/O address outside keyboard grant")
        name, expected, rights = pages[page]
        require((phys & -PAGE) == expected, "translation to foreign frame")
        if arm:
            require(perm and perm & ~rights == 0, "excess SMMU permissions")
        hits[name] += 1
    require(hits["report"] and hits["interrupt"] and hits["event"], "incomplete keyboard DMA observation")
    return {"translations":sum(hits.values()), "per_page":dict(sorted(hits.items())),
            "requesters":1, "confined":True}


def preserve(path, trace, domain, arm):
    """Store decoded translation fields; discard host object names and unrelated messages."""
    import gzip
    import json
    pattern=ARM if arm else VTD
    translations=[list(m.groups()) for m in pattern.finditer(trace)]
    events=[line.split(" ",1)[0] for line in trace.splitlines() if line.startswith(
        ("vtd_inv_desc_cc_device ","vtd_inv_desc_iotlb_domain ","vtd_inv_desc_wait_sw ",
         "usb_xhci_slot_disable ","smmuv3_cmdq_opcode "))]
    payload={"architecture":"aarch64" if arm else "x86_64","rid":domain.rid,
             "pages":domain.pages,"translations":translations,"event_names":events}
    path.write_bytes(gzip.compress(json.dumps(payload,separators=(",",":")).encode(),mtime=0))
