"""Abstract authenticated IPC envelope. Widths, encoding and credits are test fixtures."""
from dataclasses import dataclass, replace
from typing import NamedTuple, Optional
from explore import require

MAX_SEQUENCE = (1 << 64) - 1


class Request(NamedTuple):
    op: str
    owner: str = "session-a"
    worker: str = "caller-a"
    lineage: str = "L"
    epoch: int = 3
    token: int = 9
    digest: str = "intent-a"
    rights: int = 3
    size: int = 16
    received: int = 16


@dataclass(frozen=True)
class Ledger:
    pc: int = 0
    next_id: Optional[int] = 9
    leases: tuple = ()
    outcomes: tuple = ()
    effects: int = 0
    reply: str = ""


def dispatch(old, r, capacity, storage_available):
    def answer(code, **changes):
        return replace(old, pc=old.pc + 1, reply=code, **changes)
    if r.op not in ("open", "wait", "commit", "release", "query"):
        return answer("Invalid")
    if r.received != r.size or r.size != 16 or r.rights <= 0 or r.rights & ~3:
        return answer("Invalid")
    if r.epoch != 3 or r.lineage != "L":
        return answer("WrongScope")
    if r.op in ("open", "wait"):
        if r.op == "wait" and any(t[1] == r.worker for t in old.leases):
            # Two channels sharing an execution authority cannot synchronously wait
            # for the object already held by that authority. All envelopes concern A.
            return answer("WouldDeadlock")
        if len(old.leases) >= capacity or not storage_available:
            return answer("NoResources")
        if old.next_id is None:
            return answer("Exhausted")
        key = (r.owner, r.worker, old.next_id, r.digest, r.rights)
        nxt = None if old.next_id == MAX_SEQUENCE else old.next_id + 1
        return answer("Granted", next_id=nxt, leases=old.leases + (key,))
    result = next((v for v in old.outcomes if v[0][2] == r.token), None)
    key = result[0] if result else next((t for t in old.leases if t[2] == r.token), None)
    if not key or (r.owner, r.worker, r.digest) != (key[0], key[1], key[3]) or r.rights & ~key[4]:
        return answer("Denied")
    if (r.op == "commit" and not r.rights & 2) or (r.op == "query" and not r.rights & 1):
        return answer("Denied")
    if result:
        return answer(result[1] if r.op != "release" or result[1] == "Released" else "AlreadyDecided")
    if r.op == "query":
        return answer("Active")
    outcome = "Committed" if r.op == "commit" else "Released"
    return answer(outcome, leases=tuple(t for t in old.leases if t != key),
                  outcomes=old.outcomes + ((key, outcome),), effects=old.effects + (r.op == "commit"))


class Protocol:
    def __init__(self, script, start=9, capacity=1, oom_at=()):
        self.oom_at = oom_at
        self.script, self.start, self.capacity = script, start, capacity

    def initial(self):
        return Ledger(next_id=self.start)

    def moves(self, s):
        if s.pc < len(self.script):
            r, _ = self.script[s.pc]
            yield r.op + ":" + str(s.pc), dispatch(s, r, self.capacity, s.pc not in self.oom_at)


class ProtocolOracle:
    def __init__(self, expected):
        self.expected = expected

    def initial(self, s):
        require(not s.leases and not s.outcomes, "initial-ledger")

    def edge(self, old, event, s):
        code = self.expected[old.pc]
        require(s.next_id is None or 0 <= s.next_id <= MAX_SEQUENCE, "counter-overflow")
        require(s.reply == code, "bad-protocol-reply", str((event, code, s.reply)))
        require(old.outcomes == s.outcomes[:len(old.outcomes)], "rewritten-tombstone")
        require(s.effects == sum(v == "Committed" for _, v in s.outcomes), "duplicate-effect")
        require(len({k[2] for k in s.leases} | {k[2] for k, _ in s.outcomes}) ==
                len(s.leases) + len(s.outcomes), "token-reused")
        if code not in ("Granted", "Committed", "Released"):
            require((s.leases, s.outcomes, s.next_id, s.effects) ==
                    (old.leases, old.outcomes, old.next_id, old.effects), "failed-request-mutated")

    def terminal(self, s):
        require(s.pc == len(self.expected) and not s.leases, "leaked-handle")
        return "complete"
