"""Independent interpretation of the Q35 VT-d queue, interrupt and DMA evidence."""
import re
from collections import Counter


def require(ok, message):
    if not ok:
        raise ValueError(message)


def checked_queue(words, head, tail, last_wait, status_pa, hid_rid, disk_rid):
    # This fixture uses a fresh queue and fewer than 256 descriptors per boot.
    require(head == tail and 0 <= head < 4096 and head % 16 == 0, "QI not drained")
    used = head // 8
    require(len(words) == 512 and not any(words[used:]), "unknown queue history")
    descriptors = {
        4 << 32 | 0x14: ("disk", "iec"),
        5 << 32 | 0x14: ("hid", "iec"),
        disk_rid << 32 | 1 << 16 | 0x31: ("disk", "cc"),
        hid_rid << 32 | 6 << 16 | 0x31: ("hid", "cc"),
        1 << 16 | 0xe2: ("disk", "iotlb-dr"),
        6 << 16 | 0xe2: ("hid", "iotlb-dr"),
    }
    batch = []
    waits = []
    for i in range(0, used, 2):
        low, high = words[i:i+2]
        if low & 15 != 5:
            require(low in descriptors and high == 0, "unscoped invalidation")
            batch.append(descriptors[low])
            continue
        seq = len(waits) + 1
        require(low == (seq << 32 | 0x25) and high == status_pa, "stale or misdirected WAIT")
        require(bool(batch) and len({owner for owner, _ in batch}) == 1, "mixed lease batch")
        ops = [op for _, op in batch]
        require(ops in (["iec"], ["iotlb-dr"], ["cc", "iotlb-dr"]), "missing drain or unknown sequence")
        waits.append(dict(sequence=seq, owner=batch[0][0], operations=ops))
        batch.clear()
    require(not batch and last_wait == len(waits), "unacknowledged batch")
    return waits


TRANSLATION = re.compile(r"vtd_dmar_translate dev ([\da-f]+):([\da-f]+)\.([\da-f]+) iova 0x([\da-f]+) -> gpa 0x([\da-f]+) mask 0x([\da-f]+)")
LOOKUP = re.compile(r"vtd_ir_irte_get index (\d+) low (0x[\da-f]+) high (0x[\da-f]+)")
INTERRUPT = re.compile(r"vtd_ir_remap index (\d+) trigger (\d+) vector (\d+) deliver (\d+) dest (0x[\da-f]+) mode (\d+)")
DESCRIPTOR = re.compile(r"vtd_inv_desc invalidate desc type .+ high (0x[\da-f]+) low (0x[\da-f]+)")
WAIT = re.compile(r"vtd_inv_desc_wait_sw wait invalidate status write addr (0x[\da-f]+) data (0x[\da-f]+)")


CACHE = re.compile(r"vtd_iotlb_page_(?:hit IOTLB page hit|update IOTLB page update) sid (0x[\da-f]+) iova (0x[\da-f]+) slpte (0x[\da-f]+) domain (0x[\da-f]+)")
REGISTER = re.compile(r"vtd_reg_write addr (0x[\da-f]+) size (0x[\da-f]+) value (0x[\da-f]+)")

def inspect_trace(trace, mounted, final, retired=None, peer_offset=None):
    hid, disk = mounted["hid_rid"], mounted["disk_rid"]
    maps = {hid: {v[0]: (v[1], k) for k, v in mounted["hid_pages"].items()},
            disk: {0x8000000 + i*4096: (phys, str(i)) for i, phys in enumerate(mounted["disk_pages"])}}
    routes = {4: (disk, 0x51), 5: (hid, 0x54)}
    translations = {hid: Counter(), disk: Counter()}
    lookups, interrupts = Counter(), Counter()
    cache_hits = Counter()
    tail_writes = []
    peer_line = None
    used = []
    completions = []
    compact = []
    offset = 0
    for raw in trace.splitlines(keepends=True):
        late = peer_offset is not None and offset >= peer_offset
        if late and peer_line is None:peer_line=len(compact)
        offset += len(raw)
        line = raw.decode("ascii", errors="replace").strip()
        name = line.partition(" ")[0]
        require(name not in {"vtd_inv_desc_cc_global", "vtd_inv_desc_iotlb_global", "vtd_inv_desc_cc_domain",
                             "vtd_dmar_fault"}, "global invalidation or device fault")
        rid = None
        if name == "vtd_reg_write":
            match=REGISTER.fullmatch(line)
            require(match, "unknown VT-d MMIO write")
            address,size,value=(int(v, 0) for v in match.groups())
            require(address == 0x88 and size == 8, "unexpected VT-d reconfiguration after bootstrap")
            tail_writes.append(value)
        elif name in ("vtd_iotlb_page_hit","vtd_iotlb_page_update"):
            match=CACHE.fullmatch(line)
            require(match, "unknown VT-d cache entry")
            rid,iova,leaf,did=(int(v, 0) for v in match.groups())
            require(rid in maps and (iova & ~4095) in maps[rid] and did == (6 if rid == hid else 1),
                    "IOTLB domain or iova")
            frame,key=maps[rid][iova & ~4095]
            rights=(mounted["hid_pages"][key][2] if rid == hid else mounted["disk_rights"][int(key)])
            require(leaf == frame | rights, "cached permissions or frame")
            cache_hits[rid]+=1
        elif name == "vtd_dmar_translate":
            match = TRANSLATION.fullmatch(line)
            require(match, "unknown translation format")
            bus, slot, func, iova, gpa, mask = (int(v, 16) for v in match.groups())
            rid = bus << 8 | slot << 3 | func
            require(rid in maps and iova & ~4095 in maps[rid] and mask == 4095, "unleased translation")
            expected, key = maps[rid][iova & ~4095]
            require(gpa & ~4095 == expected, "unexpected translated frame")
            translations[rid][key] += 1
        elif name == "vtd_ir_irte_get":
            match = LOOKUP.fullmatch(line)
            require(match, "unknown IRTE lookup")
            index, source, route = (int(v, 0) for v in match.groups())
            require(index in routes, "unassigned interrupt handle")
            rid, vector = routes[index]
            # This QEMU trace prints data[1] (SID) before data[0] (delivery).
            require(source == (1 << 18 | rid) and route == (vector << 16 | 1), "IRTE source or delivery")
            lookups[index] += 1
        elif name == "vtd_ir_remap":
            match = INTERRUPT.fullmatch(line)
            require(match, "unknown interrupt delivery")
            index, trigger, vector, mode, dest, dm = (int(v, 0) for v in match.groups())
            require(index in routes and (trigger, vector, mode, dest, dm) == (0, routes[index][1], 0, 0, 0),
                    "wrong LAPIC delivery")
            rid = routes[index][0]
            interrupts[index] += 1
        elif name == "vtd_inv_desc":
            match = DESCRIPTOR.fullmatch(line)
            require(match, "unknown QI descriptor")
            high, low = (int(v, 0) for v in match.groups())
            used.extend([low, high])
        elif name == "vtd_inv_desc_wait_sw":
            match = WAIT.fullmatch(line)
            require(match, "unknown QI WAIT")
            dest, value = (int(v, 0) for v in match.groups())
            require(dest == final["root"] + 7*4096, "WAIT destination")
            completions.append(value)
        else:
            continue
        require(not (late and retired is not None and rid == retired), "activity after retirement")
        compact.append(line)
    require(len(used) <= 512, "unexpected queue wrap")
    batches = checked_queue(used + [0]*(512-len(used)), final["head"], final["tail"], final["wait"],
                            final["root"]+7*4096, hid, disk)
    require(batches == final["batches"] and completions == [b["sequence"] for b in batches], "queue trace/readback")
    expected_tail=[]
    current_tail=0
    for batch in batches:
        current_tail+=16*(len(batch["operations"])+1)
        expected_tail.append(current_tail)
    require(tail_writes==expected_tail and all(cache_hits[rid] for rid in maps), "VT-d updates or missing IOTLB evidence")
    require(lookups == interrupts and all(interrupts[i] for i in routes), "unattributed MSI-X")
    require(all(translations[hid][k] for k in ("report","event","interrupt")) and
            set(translations[disk]) == {str(i) for i in range(7)}, "incomplete DMA evidence")
    return dict(translations={str(k): dict(v) for k,v in translations.items()}, interrupts=dict(interrupts),
                descriptors=len(used)//2, waits=completions, peer_line=peer_line, cache_entries=dict(cache_hits),
                iqt_writes=tail_writes), compact
