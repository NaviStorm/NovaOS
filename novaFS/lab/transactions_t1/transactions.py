"""Native transaction contract model. All state and device effects are in memory."""
from dataclasses import dataclass, replace
from admission import set_at
from namespace import INITIAL, Refused, collision, evaluate, footprint, overlay


@dataclass(frozen=True)
class Attempt:
    phase: str = "New"
    base: int = 0
    snapshot: tuple = ()
    private: tuple = ()
    results: tuple = ()
    locks: tuple = ()
    before: tuple = ()
    live: bool = True
    reason: str = ""
    auth_epoch: int = 0


@dataclass(frozen=True)
class Volume:
    image: tuple
    generation: int
    actors: tuple
    queue: tuple = ()
    policy: tuple = ()


class Transactions:
    def __init__(self, jobs, *, interrupt=None, abort=False, policy_change=None, mutant=""):
        self.policy_change = policy_change
        self.jobs = tuple(jobs)
        self.interrupt = interrupt
        self.abort = abort
        self.mutant = mutant

    def initial(self):
        return Volume(INITIAL, 0, tuple(Attempt() for _ in self.jobs), policy=(0,) * len(self.jobs))

    def requested(self, world, i):
        j = self.jobs[i]
        return footprint(world, j.ops if j.declared is None else j.declared, self.mutant)

    def moves(self, s):
        for i, a in enumerate(s.actors):
            job = self.jobs[i]
            label = lambda name: name + ":" + str(i)
            excluded = tuple(j for j in s.queue if j != i)
            def update(phase, *, queue=s.queue, image=s.image, generation=s.generation, **kw):
                actors = set_at(s.actors, i, replace(a, phase=phase, **kw))
                return Volume(image, generation, actors, queue, s.policy)

            def end(phase, reason):
                return update(phase, queue=excluded, locks=(), private=(), snapshot=(), reason=reason)

            if a.phase in ("Committed", "Aborted", "Conflict"):
                continue
            if self.policy_change == i and s.policy[i] == 0:
                yield label("rotate"), replace(s, policy=set_at(s.policy, i, 1))
            if (a.phase not in ("New", "Publishing") and s.policy[i] != a.auth_epoch and
                    not (self.mutant == "stale-policy" and a.phase == "Ready")):
                yield label("expired-authority"), end("Aborted", "policy-incarnation")
                continue
            if a.phase != "New" and a.live and self.interrupt and self.interrupt[0] == i:
                action = self.interrupt[1]
                if a.phase == "Publishing" or self.mutant == "stale-right":
                    yield label(action), update(a.phase, live=False)
                else:
                    yield label(action), update("Aborted", queue=excluded, locks=(), private=(), snapshot=(),
                                                live=False, reason=action)
            if self.abort and a.phase in ("Active", "Ready", "Queue", "Validate"):
                yield label("abort"), end("Aborted", "cancelled")
            if a.phase == "New":
                before = tuple(j for j, peer in enumerate(s.actors) if peer.phase == "Committed")
                try:
                    if job.mode not in ("pessimistic", "optimistic") or job.form not in ("implicit", "explicit") or not job.ops:
                        raise Refused("Invalid")
                    if job.form == "implicit" and len(job.ops) != 1:
                        raise Refused("Invalid")
                    self.requested(s.image, i)
                except Refused as err:
                    yield label("reject"), end("Aborted", str(err))
                    continue
                if job.mode == "pessimistic":
                    yield label("begin"), update("Queue", queue=s.queue + (i,), before=before, auth_epoch=s.policy[i])
                else:
                    snapshot = INITIAL if self.mutant == "stale-start" else s.image
                    yield label("begin"), update("Active", base=s.generation, snapshot=snapshot, before=before, auth_epoch=s.policy[i])
            elif a.phase in ("Queue", "Validate"):
                need = self.requested(s.image, i)
                if any(collision(need, peer.locks) for j, peer in enumerate(s.actors) if i != j):
                    continue
                if any(collision(need, self.requested(s.image, j)) for j in s.queue[:s.queue.index(i)]):
                    continue
                if a.phase == "Queue":
                    yield label("grant"), update("Active", queue=excluded, locks=need,
                                                 base=s.generation, snapshot=s.image)
                elif self.stale(a, s):
                    yield label("conflict"), end("Conflict", "version")
                else:
                    yield label("validate"), update("Ready", locks=need, queue=excluded)
            elif a.phase == "Active":
                pc = len(a.results)
                if pc == len(job.ops):
                    if job.mode == "optimistic":
                        yield label("prepare"), update("Validate", queue=s.queue + (i,))
                    else:
                        yield label("prepare"), update("Ready")
                    continue
                op = job.ops[pc]
                snapshot = s.image if self.mutant == "read-committed" else a.snapshot
                view = overlay(snapshot, a.private)
                try:
                    need = footprint(view, (op,), self.mutant)
                    if job.mode == "pessimistic":
                        owned = dict(a.locks)
                        if any(owned.get(k, 0) < m for k, m in need):
                            raise Refused("ReplanRequired")
                    else:
                        requested = dict(self.requested(a.snapshot, i))
                        if any(requested.get(k, 0) < m for k, m in need):
                            raise Refused("ReplanRequired")
                    if any(collision(need, peer.locks) for j, peer in enumerate(s.actors) if j != i):
                        yield label("conflict"), end("Conflict", "reserved")
                        continue
                    if job.mode == "optimistic" and any(
                            collision(need, self.requested(s.image, j)) for j in s.queue):
                        yield label("conflict"), end("Conflict", "rank")
                        continue
                    result, change = evaluate(view, op, a.results)
                except Refused as err:
                    yield label("reject"), end("Aborted", str(err))
                    continue
                changes = a.private if change is None else overlay(a.private, (change,))
                image = overlay(s.image, changes) if self.mutant == "dirty-visible" else s.image
                yield label("apply"), update("Active", private=changes, results=a.results + (result,),
                                             image=image)
            elif a.phase == "Ready":
                if any(peer.phase == "Publishing" for peer in s.actors):
                    continue
                if self.stale(a, s):
                    yield label("conflict"), end("Conflict", "version")
                elif not a.live and self.mutant != "stale-right":
                    yield label("reject"), end("Aborted", "revoked")
                else:
                    yield label("submit"), update("Publishing")
            elif a.phase == "Publishing":
                image = overlay(s.image, a.private)
                yield label("publish"), update("Committed", locks=(), private=(), snapshot=(), image=image,
                                               generation=s.generation + int(image != s.image))

    def stale(self, a, s):
        return a.base != s.generation and self.mutant not in ("unchecked", "read-committed", "stale-start")
