"""S/X authority, queued IPC completions and holder lifecycle in a finite fixture."""
from dataclasses import dataclass, replace


def set_at(items, index, value):
    return items[:index] + (value,) + items[index + 1:]


def overlaps(left, right):
    return any(a and b and max(a, b) == 2 for a, b in zip(left, right))


@dataclass(frozen=True)
class Slot:
    stage: str
    held: tuple
    credit: bool = False
    live: bool = True
    retry: int = 0


@dataclass(frozen=True)
class LeaseState:
    slots: tuple
    queue: tuple
    inbox_full: bool = False


class Leases:
    def __init__(self, requests, *, arrivals=False, lifecycle=False, credits=None,
                 conversion=None, partial_order=None, mutant=""):
        if not requests or len({len(s) for s in requests}) != 1:
            raise ValueError("uniform nonempty resource universe required")
        if not all(any(s) and all(m in (0, 1, 2) for m in s) for s in requests):
            raise ValueError("invalid scope or empty request")
        self.requests = tuple(requests)
        self.empty = (0,) * len(requests[0])
        self.arrivals = arrivals
        self.lifecycle = lifecycle
        self.credits = len(requests) if credits is None else credits
        self.conversion = dict(conversion or ())
        self.partial_order = partial_order
        self.mutant = mutant

    def initial(self):
        stage = "New" if self.arrivals else "Queue"
        return LeaseState(tuple(Slot(stage, self.empty) for _ in self.requests),
                          () if self.arrivals else tuple(range(len(self.requests))))

    def demand(self, i, slot):
        if i in self.conversion and slot.retry:
            return self.conversion[i]
        return self.requests[i]

    def moves(self, s):
        credits_used = sum(a.credit for a in s.slots)
        for i, slot in enumerate(s.slots):
            def update(stage, queue=s.queue, full=s.inbox_full, **changes):
                return LeaseState(set_at(s.slots, i, replace(slot, stage=stage, **changes)),
                                  queue, full)
            rankless = tuple(j for j in s.queue if j != i)
            label = lambda name: name + ":" + str(i)
            need = self.demand(i, slot)
            if slot.stage == "New":
                yield label("arrive"), update("Queue", s.queue + (i,))
            elif slot.stage == "Queue":
                if self.lifecycle:
                    yield label("cancel"), update("Cancelled", rankless, held=self.empty)
                    yield label("die"), update("Cancelled", rankless, held=self.empty, live=False)
                # Fault injection implements the actual hold-and-wait protocol.
                if self.mutant in ("partial", "cycle") and slot.held == self.empty:
                    first = self.partial_order[i]
                    bits = tuple(m if j == first else 0 for j, m in enumerate(need))
                    if not any(overlaps(bits, s.slots[j].held) for j in range(len(s.slots)) if j != i):
                        yield label("partial"), update("Queue", held=bits)
                    continue
                if any(overlaps(need, other.held) for j, other in enumerate(s.slots) if i != j):
                    continue
                older = s.queue[:s.queue.index(i)]
                if self.mutant not in ("barging", "cycle", "partial") and any(
                        overlaps(need, self.demand(j, s.slots[j])) for j in older):
                    continue
                if (older and self.credits < len(s.slots) and credits_used + 1 == self.credits
                        and self.mutant != "barging"):
                    continue
                if credits_used == self.credits:
                    continue
                yield label("grant"), update("Owned", rankless, held=need, credit=True)
            elif slot.stage == "Owned":
                if i in self.conversion and not slot.retry:
                    # Abort the old attempt. The new footprint goes to the tail.
                    yield label("replan"), update("Queue", s.queue + (i,), credit=False, retry=1,
                                                  held=slot.held if self.mutant == "upgrade" else self.empty)
                if self.lifecycle:
                    yield label("expire"), update("Cancelled", held=self.empty, credit=False, live=False)
                    yield label("revoke"), update("Cancelled", held=self.empty, credit=False, live=False)
                    yield label("die"), update("Cancelled", held=self.empty, credit=False, live=False)
                    yield label("submit"), update("Closing")
                else:
                    yield label("finish"), update("Done", held=self.empty, credit=False)
            elif slot.stage == "Closing":
                if self.lifecycle and slot.live:
                    yield label("die"), update("Closing", live=False)
                # A completion slot was reserved before admission. A full client inbox
                # can delay delivery but cannot block the publisher.
                if self.mutant == "client-ack" and (not slot.live or s.inbox_full):
                    yield label("wait-client"), update("AwaitClient")
                else:
                    yield label("complete"), update("Done", held=self.empty, credit=False)
        if self.lifecycle and not s.inbox_full:
            yield "fill:reply", replace(s, inbox_full=True)
