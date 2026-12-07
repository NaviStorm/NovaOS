"""Finite inputs and independently expected failures for the T1 campaigns."""
from admission import Leases
from lease_oracle import LeaseOracle
from namespace import Job, Op
from transactions import Transactions
from serial_oracle import HistoryOracle
from recovery import Recovery, IndependentVolumes
from recovery_oracle import ResultOracle, VolumesOracle
from protocol import Protocol, ProtocolOracle, Request, MAX_SEQUENCE
from retry import Retries, RetryOracle
from joint import Joint, JointOracle


def lease(requests, **kw):
    def build(mutant=""):
        m = Leases(requests, mutant=mutant, **kw)
        return m, LeaseOracle(requests, m.credits, kw.get("conversion"), mutant == "cycle")
    return build


def tx(*jobs, **kw):
    def build(mutant=""):
        return Transactions(jobs, mutant=mutant, **kw), HistoryOracle(jobs)
    return build


def optimistic(*ops):
    return Job(ops)


def pessimistic(*ops, declared=None):
    return Job(ops, "pessimistic", declared=declared)


def implicit(op):
    return Job((op,), form="implicit")


def wire(script, **kw):
    def build(mutant=""):
        return Protocol(script, **kw), ProtocolOracle([v for _, v in script])
    return build


def replay_window():
    r = Request
    return [(r("open"), "Granted"), (r("query"), "Active"),
            (r("wait", owner="delegate-b"), "WouldDeadlock"),
            (r("open", owner="session-b", worker="caller-b"), "NoResources"),
            (r("commit", owner="session-b"), "Denied"),
            (r("commit", digest="substituted"), "Denied"),
            (r("commit", rights=1), "Denied"), (r("commit", epoch=2), "WrongScope"),
            (r("commit"), "Committed"), (r("commit"), "Committed"), (r("query"), "Committed"),
            (r("commit", rights=1), "Denied"), (r("query", rights=2), "Denied"),
            (r("release"), "AlreadyDecided"), (r("query", owner="session-b"), "Denied")]


def negative_input():
    r = Request
    return [(r("open", received=7), "Invalid"), (r("open", size=17, received=17), "Invalid"),
            (r("open", rights=4), "Invalid"), (r("open", rights=0), "Invalid"),
            (r("unknown"), "Invalid"), (r("open", lineage="other"), "WrongScope"),
            (r("open", rights=1), "Granted"), (r("commit"), "Denied"),
            (r("commit", rights=1), "Denied"), (r("release", rights=1), "Released"),
            (r("release", rights=1), "Released"), (r("open"), "Granted"),
            (r("release", token=10), "Released")]


A, B = Op("read", "a"), Op("read", "b")
WA, WB = Op("write", "a", value=2), Op("write", "b", value=2)
INC = Op("add-read", "old-a", value=1)
LS = Op("list", "d")
LOOK = Op("lookup", "d", "new")
CREATE = Op("create", "d", "new", value=5)
MOVE = Op("move", "sub", "moved", "e")
META = Op("meta", "old-a")
SETMETA = Op("set-meta", "delegated-a", value=17)

def joint(mutant=""):
    m = Joint()
    return m, JointOracle(m.jobs)


CASES = {
    "joint-f2": joint,
    "ab-ba": lease(((2, 2), (2, 2)), partial_order=(0, 1)),
    "ring-three": lease(((2, 2, 0), (0, 2, 2), (2, 0, 2)), partial_order=(0, 1, 2)),
    "two-upgrades": lease(((1, 0), (1, 0)), conversion=((0, (2, 0)), (1, (2, 0)))),
    "extend": lease(((2, 0), (0, 2)), conversion=((0, (2, 2)),)),
    "readers-writer": lease(((1, 0), (2, 0), (1, 0), (1, 0)), arrivals=True),
    "disjoint-credit": lease(((2, 0), (2, 0), (0, 2)), credits=2),
    "last-credit": lease(((2, 0), (0, 2)), credits=1),
    "holder-lifecycle": lease(((2, 0), (2, 1)), arrivals=True, credits=1, lifecycle=True),
    "tied-retry": lambda mutant="": (Retries(2, 0, 1, mutant), RetryOracle(1)),
    "fair-retry": lambda mutant="": (Retries(3, 2, 2, mutant), RetryOracle(2)),
    "lost-update": tx(optimistic(A, INC), optimistic(A, INC)),
    "skew": tx(optimistic(B, Op("if-one", "a", value=0)), optimistic(A, Op("if-one", "b", value=0))),
    "fractured-read": tx(optimistic(A, B), optimistic(WA, WB)),
    "real-time": tx(implicit(WA), implicit(A)),
    "private": tx(pessimistic(WA, A, WB), optimistic(A, B), abort=True),
    "phantom": tx(optimistic(LS, LS), implicit(CREATE)),
    "private-create-lookup": tx(optimistic(CREATE, LOOK, LS), implicit(LS)),
    "private-rename-lookup": tx(optimistic(Op("move", "old-a", "new", "e"), Op("lookup", "e", "new"), A), implicit(LS)),
    "negative-name": tx(optimistic(LOOK, LOOK), implicit(CREATE)),
    "meta": tx(optimistic(META, META), implicit(SETMETA)),
    "whole-file": tx(pessimistic(Op("file-x", "old-a")), implicit(SETMETA)),
    "shared-file": tx(pessimistic(Op("file-s", "a")), pessimistic(Op("read", "alias-a"))),
    "two-handles": tx(pessimistic(Op("write", "old-a", value=9)), pessimistic(Op("read", "alias-a"))),
    "delegate": tx(pessimistic(WA), optimistic(Op("read", "delegated-a"))),
    "subtree-move": tx(pessimistic(Op("tree", "d")), pessimistic(MOVE)),
    "subtree-move-in": tx(pessimistic(Op("tree", "e")), pessimistic(MOVE)),
    "subtree-write": tx(pessimistic(Op("tree-x", "d")), implicit(Op("write", "leaf", value=9))),
    "ancestor-move": tx(pessimistic(Op("tree", "sub")), pessimistic(Op("move", "d", "moved", "e"))),
    "directory-x": tx(pessimistic(Op("dir-x", "d")), implicit(CREATE)),
    "directory-s": tx(pessimistic(Op("dir-s", "d")), implicit(CREATE)),
    "move-old-handle": tx(implicit(Op("move", "old-a", "new-a", "e")),
                          optimistic(Op("read", "delegated-a"), Op("write", "alias-a", value=8))),
    "late-footprint": tx(pessimistic(WA, WB, declared=(WA,))),
    "late-upgrade": tx(pessimistic(A, WA, declared=(A,))),
    "last-op-refusal": tx(pessimistic(WA, Op("move", "sub", "b", "e"))),
    "read-only-right": tx(implicit(Op("write", "readonly-a", value=2))),
    "cross-volume": tx(pessimistic(WA, Op("read", "other-volume:a"))),
    "invalid-implicit": tx(Job((WA, WB), form="implicit")),
    "unknown-handle": tx(implicit(Op("meta", "unknown"))),
    "invalid-dataflow": tx(implicit(INC)),
    "three-histories": tx(optimistic(A, INC), implicit(WB), optimistic(A, B)),
    "two-independent": tx(implicit(WA), implicit(WB)),
    "policy-incarnation": tx(implicit(Op("write", "delegated-a", value=2)), implicit(B), policy_change=0),
    "revoke": tx(implicit(WA), implicit(B), interrupt=(0, "revoke")),
    "death": tx(pessimistic(WA, WB), implicit(B), interrupt=(0, "die")),
    "recovery-absent": lambda mutant="": (Recovery("absent", mutant), ResultOracle()),
    "recovery-offline": lambda mutant="": (Recovery("unavailable", mutant), ResultOracle()),
    "independent-lineage": lambda mutant="": (IndependentVolumes(mutant), VolumesOracle()),
    "ipc-replay": wire(replay_window()),
    "ipc-negative": wire(negative_input()),
    "ipc-oom": wire([(Request("open"), "NoResources"), (Request("open"), "Granted"),
                     (Request("release"), "Released")], oom_at=(0,)),
    "counter-end": wire([(Request("open"), "Granted"), (Request("release", token=MAX_SEQUENCE), "Released"),
                         (Request("open"), "Exhausted")], start=MAX_SEQUENCE),
}

# Each negative control must violate its own named property and replay from reset.
MUTANTS = (
    ("ab-ba", "partial", "wait-or-exit-with-grant"),
    ("ab-ba", "cycle", "wait-cycle"), ("ring-three", "cycle", "wait-cycle"),
    ("two-upgrades", "upgrade", "wait-or-exit-with-grant"),
    ("readers-writer", "barging", "barged-ahead-of-waiter"),
    ("last-credit", "barging", "last-credit-barging"),
    ("holder-lifecycle", "client-ack", "client-dependent-completion"),
    ("tied-retry", "symmetric-retry", "progress-cycle"),
    ("fair-retry", "new-retry-rank", "retry-lost-seniority"),
    ("two-handles", "alias", "semantic-exclusion"),
    ("lost-update", "unchecked", "not-strictly-serializable"),
    ("skew", "unchecked", "not-strictly-serializable"),
    ("fractured-read", "read-committed", "not-strictly-serializable"),
    ("phantom", "read-committed", "not-strictly-serializable"),
    ("negative-name", "read-committed", "not-strictly-serializable"),
    ("real-time", "stale-start", "not-strictly-serializable"),
    ("private", "dirty-visible", "private-visible"), ("revoke", "stale-right", "revoked-publisher"),
    ("policy-incarnation", "stale-policy", "stale-policy-at-publication"),
    ("recovery-absent", "early-ack", "success-before-durable-fence"),
    ("recovery-absent", "missing-means-abort", "invented-outcome"),
    ("recovery-offline", "trust-restore", "unjustified-freshness"),
    ("independent-lineage", "global-freeze", "independent-lineage-stranded"),
)
