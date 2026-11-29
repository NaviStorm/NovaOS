"""Couple a two-file transaction, a concurrent reader and the same F2 decision."""
from dataclasses import dataclass, replace
from explore import require
from namespace import Job, Op
from transactions import Transactions
from serial_oracle import HistoryOracle
from recovery import Recovery
from recovery_oracle import ResultOracle


@dataclass(frozen=True)
class JointState:
    volume: object
    io: object


class Joint:
    def __init__(self):
        writer = Job((Op("write", "a", value=2), Op("write", "b", value=2)), "pessimistic")
        reader = Job((Op("read", "a"), Op("read", "b")))
        self.jobs = writer, reader
        self.tx = Transactions(self.jobs)
        self.storage = Recovery()

    def initial(self):
        return JointState(self.tx.initial(), self.storage.initial())

    def moves(self, s):
        if s.io.answer:
            return
        actions = dict(self.tx.moves(s.volume))
        io = dict(self.storage.moves(s.io))
        if not s.io.frozen:
            for event, volume in actions.items():
                if event == "publish:0":
                    continue
                if event == "submit:0":
                    yield "handoff", JointState(volume, io["prepare"])
                else:
                    yield "tx/" + event, replace(s, volume=volume)
        accepted = s.volume.actors[0].phase == "Publishing"
        reader_done = s.volume.actors[1].phase in ("Committed", "Conflict", "Aborted")
        decided = s.io.f2 or s.io.frozen
        for name, log in io.items():
            if name == "F2" and accepted and not s.io.frozen:
                yield "durable-publish", JointState(actions["publish:0"], log)
            elif accepted and not decided and (name in ("F1", "F1-failed", "anchor-submit")
                                               or name.startswith("uncertain-")):
                yield "io/" + name, replace(s, io=log)
            elif name in ("deliver", "lose-reply", "lose-local-receipt") and decided:
                yield "io/" + name, replace(s, io=log)
            elif name == "query" and (s.io.frozen or (s.io.f2 and reader_done)):
                yield "io/query", replace(s, io=log)


class JointOracle:
    def __init__(self, jobs):
        self.history = HistoryOracle(jobs)
        self.result = ResultOracle()

    def initial(self, s):
        self.history.initial(s.volume)
        self.result.initial(s.io)

    def edge(self, old, event, s):
        if event in ("handoff", "durable-publish"):
            t, d = ("submit:0", "prepare") if event == "handoff" else ("publish:0", "F2")
            self.history.edge(old.volume, t, s.volume)
            self.result.edge(old.io, d, s.io)
        elif event.startswith("tx/"):
            require(old.io == s.io and not old.io.frozen, "effect-on-frozen-lineage")
            self.history.edge(old.volume, event[3:], s.volume)
        else:
            require(old.volume == s.volume, "device-changed-logical-view")
            self.result.edge(old.io, event[3:], s.io)
        published = s.volume.actors[0].phase == "Committed"
        require(published == s.io.f2, "fence-visibility-disagreement")
        public = tuple(r.data for r in s.volume.image if r.oid in (4, 5))
        require(public == ((2, 2) if published else (1, 1)), "torn-visible-batch")
        if s.volume.actors[1].phase == "Committed":
            require(s.volume.actors[1].results in ((1, 1), (2, 2)), "mixed-pair-observed")

    def terminal(self, s):
        outcome = self.result.terminal(s.io)
        if not s.io.frozen:
            self.history.terminal(s.volume)
        else:
            require(s.io.quarantine, "unreconciled-lineage-reused")
        return outcome + "/" + s.volume.actors[1].phase
