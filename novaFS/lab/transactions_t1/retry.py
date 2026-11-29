"""Bounded optimistic conflicts, ranked retries and pessimistic fallback."""
from dataclasses import dataclass, replace
from admission import set_at
from explore import require


@dataclass(frozen=True)
class Ticket:
    phase: str = "New"
    rank: int = -1
    base: int = -1
    retries: int = 0


@dataclass(frozen=True)
class RetryState:
    tickets: tuple
    next_rank: int = 0
    head: int = 0
    disturbances: int = 0


class Retries:
    def __init__(self, count=3, disturbances=2, threshold=1, mutant=""):
        self.count, self.disturbances, self.threshold = count, disturbances, threshold
        self.mutant = mutant

    def initial(self):
        return RetryState((Ticket(),) * self.count)

    def moves(self, s):
        waiting = [t.rank for t in s.tickets if t.phase == "Queued"]
        owner = any(t.phase == "Exclusive" for t in s.tickets)
        if self.mutant == "symmetric-retry":
            if all(t.phase == "Private" and t.base == s.head for t in s.tickets):
                yield "collide-together", replace(s, tickets=tuple(replace(t, phase="Backoff") for t in s.tickets))
            if all(t.phase == "Backoff" for t in s.tickets):
                yield "resume-together", replace(s, tickets=tuple(replace(t, phase="Private") for t in s.tickets))
        # A finite upstream generation change can invalidate speculative readers.
        if s.disturbances < self.disturbances and not owner and not waiting:
            yield "advance-head", replace(s, head=s.head + 1, disturbances=s.disturbances + 1)
        for i, t in enumerate(s.tickets):
            evt = lambda a: a + ":" + str(i)
            def transition(updated, **kw):
                return replace(s, tickets=set_at(s.tickets, i, updated), **kw)
            if t.phase == "New":
                yield evt("arrive"), transition(replace(t, phase="Private", rank=s.next_rank,
                                                         base=s.head), next_rank=s.next_rank + 1)
            elif t.phase == "Private":
                if owner or waiting or t.base != s.head:
                    nxt = t.retries + 1
                    rank = s.next_rank if self.mutant == "new-retry-rank" else t.rank
                    phase = "Queued" if nxt >= self.threshold or owner or waiting else "Retry"
                    yield evt("conflict"), transition(replace(t, phase=phase, retries=nxt, rank=rank,
                                                              base=-1), next_rank=s.next_rank + (rank != t.rank))
                else:
                    yield evt("commit"), transition(replace(t, phase="Done"), head=s.head + 1)
            elif t.phase == "Retry":
                yield evt("resume"), transition(replace(t, phase="Private", base=s.head))
            elif t.phase == "Queued" and not owner and t.rank == min(waiting):
                yield evt("fallback"), transition(replace(t, phase="Exclusive", base=s.head))
            elif t.phase == "Exclusive":
                yield evt("commit"), transition(replace(t, phase="Done"), head=s.head + 1)


class RetryOracle:
    def __init__(self, max_retries):
        self.max_retries = max_retries

    def initial(self, s):
        require(all(t.phase == "New" for t in s.tickets), "initial-tickets")

    def edge(self, old, event, s):
        ranks = [t.rank for t in s.tickets if t.phase != "New"]
        require(len(set(ranks)) == len(ranks), "nonunique-rank")
        require(sum(t.phase == "Exclusive" for t in s.tickets) <= 1, "double-fallback")
        require(all(t.retries <= self.max_retries for t in s.tickets), "retry-starvation")
        if ":" in event:
            a, i = event.split(":")
            i = int(i)
            before, after = old.tickets[i], s.tickets[i]
            if a != "arrive":
                require(before.rank == after.rank, "retry-lost-seniority", str(i))
            if a == "fallback":
                require(not any(t.phase == "Queued" and t.rank < before.rank for t in old.tickets),
                        "fallback-barged")
            if a == "commit":
                require(before.base == old.head, "stale-retry-published")
        completed = sum(t.phase == "Done" for t in s.tickets)
        require(s.head == completed + s.disturbances, "lost-retry-publication")

    def terminal(self, s):
        require(all(t.phase == "Done" for t in s.tickets), "stranded-retry")
        return "complete"
