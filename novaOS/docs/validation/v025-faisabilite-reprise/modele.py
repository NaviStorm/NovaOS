# SPDX-License-Identifier: MIT
"""Offline feasibility model. No hardware interface and no transferable grant."""
from dataclasses import dataclass
from itertools import chain

# All intervals are [start, end), in host physical bytes.
def interval(a, b, width):
    if not (type(width) is int and 1 <= width <= 64 and type(a) is int
            and type(b) is int and 0 <= a < b <= 1 << width):
        raise ValueError("range")
    return a, b


def decode(base, limit, width, shift):
    """Effective fields. Caller must independently know the granularity."""
    if not (type(shift) is int and type(width) is int and 0 <= shift < width <= 64):
        raise ValueError("geometry")
    if any(type(x) is not int or not 0 <= x < 1 << width for x in (base, limit)):
        raise ValueError("width")
    mask = (1 << shift) - 1
    a, b = base & ~mask, (limit | mask) + 1
    return None if b <= a else interval(a, b, width)


def covers(spans, target):
    start, end = target
    for lo, hi in sorted(spans):
        if lo > start:
            return False
        start = max(start, hi)
        if start >= end:
            return True
    return False


def placement(required, excluded, width, shifts, *, crossing_proven=False):
    """Exact existence for one low and one high interval, fixed granularities.
    Pure set arithmetic. No MMIO probes or register programming."""
    if not required or type(width) is not int or not 32 <= width <= 64:
        raise ValueError("geometry")
    for a, b in (*required, *excluded):
        interval(a, b, width)
    low_shift, high_shift = shifts
    for shift, bits in ((low_shift, 32), (high_shift, width)):
        if type(shift) is not int or not 0 <= shift < bits:
            raise ValueError("granularity")
    if any(x < b and a < y for a,b in required for x,y in excluded):
        return None
    # Try both orders. Alignment at either end may require splitting a span.
    def fit(a,b,bits,shift):
        if a >= b:
            return None
        mask = (1 << shift)-1
        lo,hi = a & ~mask, ((b-1) | mask)+1
        if hi > 1 << bits or any(x < hi and lo < y for x,y in excluded):
            return None
        return lo,hi
    start,end = min(a for a,_ in required), max(b for _,b in required)
    # The specification describes PHM above or below 4 GiB. Do not credit
    # a straddling window without an independent implementation guarantee.
    bands = [(0,width)] if crossing_proven is True else [(0,32),(1 << 32,width)]
    for floor, ceiling in bands:
        low = (0,32,low_shift)
        high = (floor,ceiling,high_shift)
        for first, second, reverse in ((low,high,False),(high,low,True)):
            # Longest reachable prefix leaves the smallest remainder.
            limit = min([1 << first[1]] + [x for x,_ in excluded if x > start])
            limit &= ~((1 << first[2])-1)
            left = fit(start,min(end,limit),*first[1:])
            if left and left[0] < first[0]:
                left = None
            rest = [(max(a,left[1]),b) if left else (a,b) for a,b in required]
            rest = [(a,b) for a,b in rest if a<b]
            right = fit(min(a for a,_ in rest),end,*second[1:]) if rest else None
            if right and right[0] < second[0]:
                right = None
            if not rest or right:
                return (right,left) if reverse else (left,right)
    return None


def bypass(edges, sources, forbidden, cuts, complete):
    """Return a shortest residual path. A cut represents an independently
    proven directed barrier for this traffic class and interval only."""
    if complete is not True or not sources or not forbidden or not cuts <= edges:
        return ("unknown",)
    paths = [(s,) for s in sorted(sources)]
    seen = set(sources)
    for path in paths:
        if path[-1] in forbidden:
            return path
        for a, b in sorted(edges - cuts):
            if a == path[-1] and b not in seen:
                seen.add(b)
                paths.append(path + (b,))
    return ()


@dataclass(frozen=True)
class Unit:
    name: str
    # Strong semantics must be established for the implementation.
    strong: bool
    epm: bool
    prs: bool
    low: tuple  # base, inclusive limit field, shift
    high: tuple
    tes: bool
    tables_deny: bool
    alternative: bool = False  # independently enforced for this whole interval


@dataclass(frozen=True)
class Frame:
    epoch: str
    units: tuple
    facts: frozenset
    width: int = 39
    sensitive: tuple = ((0x2000, 0x4000), (0x100002000, 0x100003000))
    mmio: tuple = ((0x80000000, 0x80100000),)
    reserved: tuple = ((0x7000, 0x8000),)
    # Target unit only. Other units remain independently fenced.
    rtps: bool = False
    requested: int = 0
    completed: int = 0
    pending: frozenset = frozenset()
    grants: frozenset = frozenset()
    paths: frozenset = frozenset({("peer", "bridge"), ("bridge", "protected")})
    cuts: frozenset = frozenset({("bridge", "protected")})
    graph_complete: bool = True


# Symbolic resources belong to one synthetic NIC, never a storage requester.
GRANT = frozenset({("nic", "tx", "read"), ("nic", "rx", "write"),
                   ("nic", "vector", "irq")})


# Each frame describes the entire interval through the next boundary.
# A fact means an independently established property, never a sampled bit.
ALWAYS = frozenset("""
authenticated_chain continuous_history complete_map unit_closure protected_control
runtime_smm_bounded no_peer_bypass no_cache_alias no_internal_writes
neighbors_preserved firmware_reservations irq_contained fault_survival
""".split())
STOP = frozenset("""
no_rearm old_submissions_closed engine_idle posted_complete ats_pri_closed
old_irq_purged alias_closure no_competing_writer
""".split())
EXIT = frozenset("final_map_bound ebs_success callbacks_safe boot_only_ended".split())
PLAN = frozenset("""
transition_authority cold_or_dormant old_objects_pinned legacy_queues_safe
fresh_tables_visible independent_denial transition_ir_safe
""".split())
ROOT = frozenset("ordered_completion contexts_invalidated iotlb_wait device_tlb_wait".split())
LIVE = frozenset("""
translation_effective direct_paths_closed ir_source_checked compatibility_blocked
iec_wait vector_clean bar_exclusive mac_phy_exclusive bounded_ring3
""".split())
END = frozenset("""
lease_invalid stop_ack final_drain routes_removed translations_removed
final_invalidations cpu_irq_purge no_late_access scrubbed
""".split())
PHASES = ("load", "stop", "exit", "prepare", "switch", "lease", "withdraw", "reuse")
REQUIRED = (
    ALWAYS, ALWAYS | STOP, ALWAYS | STOP | EXIT,
    ALWAYS | STOP | EXIT | PLAN,
    ALWAYS | STOP | EXIT | PLAN | ROOT,
    ALWAYS | EXIT | LIVE | ROOT | {"old_epoch_dead"},
    ALWAYS | EXIT | {"old_epoch_dead", "lease_invalid", "withdrawal_fenced"},
    ALWAYS | EXIT | {"old_epoch_dead"} | END,
)


def barrier(f, expected, phase, target):
    if not expected or len(f.units) != len(expected) or {u.name for u in f.units} != expected:
        return "unit_set"
    if not f.sensitive or type(f.width) is not int or not 32 <= f.width <= 64:
        return "geometry"
    for a, b in chain(f.sensitive, f.mmio, f.reserved):
        interval(a, b, f.width)
    overlaps = lambda p, q: p[0] < q[1] and q[0] < p[1]
    if any(overlaps(p, q) for p in f.sensitive for q in f.mmio + f.reserved):
        return "sensitive_collision"
    geometries = set()
    for u in f.units:
        if any(type(getattr(u, k)) is not bool for k in
               ("strong", "epm", "prs", "tes", "tables_deny", "alternative")):
            return "unknown"
        # Only cold/dormant startup is represented. Switch covers the outgoing
        # TES=0 interval. Lease starts at effective TES=1, before any grant.
        if u.tes != (u.name == target and phase in ("lease", "withdraw", "reuse")):
            return "translation_sequence"
        if (u.tes or (u.name == target and phase in ("prepare", "switch"))) and not u.tables_deny:
            return "unsafe_tables"
        if u.epm != u.prs:
            return "pending"
        spans = ()
        if u.prs:
            lb, ll, ls = u.low
            hb, hl, hs = u.high
            spans = tuple(p for p in (decode(lb, ll, 32, ls),
                                      decode(hb, hl, f.width, hs)) if p)
            if any(a < (1 << 32) < b for a,b in spans):
                return "crossing_unproven"
            if any(overlaps(p, q) for p in spans for q in f.mmio + f.reserved):
                return "pmr_collision"
        geometries.add(spans)
        # Conservative profile keeps its bootstrap fence during the whole
        # trace. With TES on, weak PMR needs independently safe page tables.
        if not u.alternative and not all(covers(spans, p) for p in f.sensitive):
            return "hole"
    if len(geometries) != 1:
        return "inconsistent"
    return None


def pmr_blocks(strong, tes, request, in_range, prs):
    """Architecture guarantee for an effective PMR on one routed path only."""
    if any(type(x) is not bool for x in (strong, tes, in_range, prs)):
        return False
    if request not in ("remapped", "pass_through", "translated"):
        return False
    return prs and in_range and (strong or not tes or request != "remapped")


def evaluate(trace, expected, epoch, target="u0"):
    """First failing boundary. No state here can authorize physical I/O."""
    if not epoch or not isinstance(epoch, str) or target not in expected:
        return ("STOP", "load", "epoch")
    for i, (phase, need) in enumerate(zip(PHASES, REQUIRED)):
        # QUARANTINE is an obligation to retain resources, never proof of containment.
        failure = "STOP" if i == 0 else "QUARANTINE"
        if i >= len(trace) or trace[i][0] != phase:
            return (failure, phase, "order")
        f = trace[i][1]
        if f.epoch != epoch:
            return (failure, phase, "epoch")
        if type(f.rtps) is not bool or (i < 4 and f.rtps != trace[0][1].rtps):
            return (failure, phase, "root_state")
        if any(type(v) is not int for v in (f.requested, f.completed)):
            return (failure, phase, "completion")
        # Fresh abstract tickets for root load, live policy and withdrawal.
        # They model correlated observations, not hardware sequence registers.
        ticket = (0, 0, 0, 0, 1, 2, 3, 3)[i]
        ack = 2 if phase == "withdraw" else ticket
        if (f.requested, f.completed) != (ticket, ack) or (ticket and not f.rtps):
            return (failure, phase, "completion")
        if f.pending and phase not in ("load", "lease", "withdraw"):
            return (failure, phase, "outstanding")
        allowed = GRANT if phase in ("lease", "withdraw") else frozenset()
        if not f.grants <= allowed or (phase == "lease" and f.grants != GRANT):
            return (failure, phase, "rights")
        if bypass(f.paths, {"peer"}, {"protected"}, f.cuts, f.graph_complete):
            return (failure, phase, "bypass")
        if i and any(getattr(f, k) != getattr(trace[0][1], k)
                     for k in ("width", "sensitive", "mmio", "reserved", "paths", "cuts")):
            return (failure, phase, "map_changed")
        if i:
            before = {u.name: u for u in trace[i-1][1].units}
            for u in f.units:
                if u.name not in before:
                    return (failure, phase, "unit_set")
                old = before[u.name]
                if any(getattr(u, k) != getattr(old, k) for k in
                       ("strong", "epm", "prs", "low", "high", "alternative")):
                    return (failure, phase, "fence_changed")
        missing = sorted(need - f.facts)
        if missing:
            return (failure, phase, missing[0])
        try:
            reason = barrier(f, expected, phase, target)
        except (ValueError, TypeError):
            reason = "geometry"
        if reason:
            return (failure, phase, reason)
    if len(trace) != len(PHASES):
        return ("QUARANTINE", "reuse", "extra")
    return ("MODEL_ONLY", "reuse", "conditional")


def example(names=("u0", "u1"), dormant=True):
    # Entirely fictitious addresses, acknowledgments, platform and epoch.
    result = []
    for i, phase in enumerate(PHASES):
        units = tuple(Unit(n, True, True, True, (0x2000, 0x3000, 12),
                           (0x100002000, 0x100002000, 12), i >= 5 and n == names[0], i >= 3)
                      for n in names)
        frame = Frame("sim", units, frozenset(REQUIRED[i]),
                      rtps=dormant or i >= 4, requested=(0,0,0,0,1,2,3,3)[i],
                      completed=(0,0,0,0,1,2,2,3)[i],
                      pending=frozenset({"posted", "irq"}) if i in (0,5,6) else frozenset(),
                      grants=GRANT if i in (5,6) else frozenset())
        result.append((phase, frame))
    return result
