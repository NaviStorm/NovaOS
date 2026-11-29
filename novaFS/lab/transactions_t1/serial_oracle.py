"""A sequential reference interpreter and real-time history oracle.

Uses the scenario vocabulary, but no namespace resolver, apply routine, locking
algorithm, version check or publication routine from the authority.
"""
from functools import lru_cache
from itertools import permutations
from explore import require
from lease_oracle import cycle

BASE = ((1, 0, "", None, 0), (2, 1, "d", None, 0), (3, 1, "e", None, 0),
        (4, 2, "a", 1, 0), (5, 3, "b", 1, 0), (6, 2, "sub", None, 0),
        (7, 6, "leaf", 1, 0))


def object_id(handle):
    if handle in ("old-a", "alias-a", "readonly-a", "delegated-a"):
        return 4
    return {"root": 1, "d": 2, "e": 3, "a": 4, "b": 5, "sub": 6, "leaf": 7}[handle]


def subtree(image, ancestor):
    included = {ancestor}
    while True:
        expanded = included | {oid for oid, parent, *_ in image if parent in included}
        if expanded == included:
            return included
        included = expanded


def serial_run(image, job):
    db = {v[0]: list(v) for v in image}
    observations = []
    for op in job.ops:
        oid = object_id(op.handle)
        obj = db[oid]
        k = op.kind
        value = None
        if k == "read":
            value = obj[3]
        elif k == "meta":
            value = obj[4]
        elif k == "lookup":
            value = next((r[0] for r in db.values() if r[1:3] == [oid, op.name]), 0)
        elif k == "list":
            value = tuple(sorted(r[2] for r in db.values() if r[1] == oid))
        elif k in ("dir-s", "dir-x", "file-s", "file-x"):
            pass
        elif k in ("tree", "tree-x"):
            members = subtree(db.values(), oid)
            value = tuple(tuple(db[n]) for n in sorted(members))
        elif k == "write":
            obj[3] = op.value
        elif k == "set-meta":
            obj[4] = op.value
        elif k == "if-one":
            if observations[-1] == 1:
                obj[3] = op.value
        elif k == "add-read":
            obj[3] = observations[-1] + op.value
        elif k in ("create", "move"):
            target = oid if k == "create" else object_id(op.dest)
            if db[target][3] is not None or any(r[1:3] == [target, op.name] for r in db.values()):
                return None
            if k == "move":
                if target in subtree(db.values(), oid):
                    return None
                obj[1:3] = [target, op.name]
            else:
                new = max(db) + 1
                db[new] = [new, target, op.name, op.value, 0]
        else:
            raise ValueError(k)
        observations.append(value)
    return tuple(tuple(db[n]) for n in sorted(db)), tuple(observations)


@lru_cache(maxsize=4096)
def abstract_claims(image, operations):
    """Pairs of (semantic resource, is_exclusive), expanded independently."""
    result = set()
    for op in operations:
        oid = object_id(op.handle)
        affected = {oid}
        k = op.kind
        if k in ("file-s", "file-x"):
            for field in ("link", "data", "meta"):
                result.add(((field, oid), k == "file-x"))
        elif k in ("dir-s", "dir-x"):
            for field in ("link", "meta", "entries"):
                result.add(((field, oid), k == "dir-x"))
        elif k in ("tree", "tree-x"):
            for child in subtree(image, oid):
                for field in ("data", "meta", "entries", "link"):
                    result.add(((field, child), k == "tree-x"))
        elif k in ("lookup", "create"):
            result.add((("name", oid, op.name), k == "create"))
            if k == "create":
                result.add((("entries", oid), True))
        elif k == "list":
            result.add((("entries", oid), False))
        elif k == "move":
            target = object_id(op.dest)
            affected.add(target)
            me = next(r for r in image if r[0] == oid)
            result.update([(("name", me[1], me[2]), True), (("name", target, op.name), True),
                           (("entries", me[1]), True), (("entries", target), True),
                           (("link", oid), True)])
        elif k in ("meta", "set-meta"):
            result.add((("meta", oid), k == "set-meta"))
        else:
            result.add((("data", oid), k != "read"))
        for r in image:
            if subtree(image, r[0]) & affected:
                result.add((("link", r[0]), False))
    return frozenset(result)


def intersects(first, second):
    return any((key, True) in second or (exclusive and (key, False) in second)
               for key, exclusive in first)


class HistoryOracle:
    def __init__(self, jobs):
        self.jobs = tuple(jobs)

    def initial(self, s):
        require(tuple(s.image) == BASE and s.generation == 0, "initial-volume")
        self.inspect(s)

    def edge(self, old, event, s):
        label, actor = event.split(":")
        i = int(actor)
        prev, now = old.actors[i], s.actors[i]
        if label != "publish":
            require((old.image, old.generation) == (s.image, s.generation), "private-visible")
        else:
            require(prev.phase == "Publishing" and now.phase == "Committed", "decision-order")
            require(s.generation == old.generation + int(old.image != s.image), "generation")
        if label == "begin":
            require(set(now.before) == {j for j, a in enumerate(old.actors) if a.phase == "Committed"},
                    "real-time-fence")
            require(now.auth_epoch == s.policy[i], "wrong-policy-capture")
        if label == "submit":
            require(prev.auth_epoch == old.policy[i], "stale-policy-at-publication", actor)
            require(prev.live, "revoked-publisher", actor)
        if label in ("apply", "grant", "validate"):
            require(prev.auth_epoch == old.policy[i], "stale-policy-at-use", actor)
        if label == "apply":
            job = self.jobs[i]
            op = job.ops[len(prev.results)]
            prefix = job._replace(ops=job.ops[:len(prev.results)])
            private_view, _ = serial_run(prev.snapshot, prefix)
            need = abstract_claims(private_view, (op,))
            for j, peer in enumerate(old.actors):
                if i != j and peer.locks:
                    require(not intersects(need, self.claims(j, old)), "mandatory-access", actor)
            granted = self.claims(i, old)
            require(all((k, True) in granted or (not x and (k, False) in granted)
                        for k, x in need), "undeclared-use")
        self.inspect(s)

    def claims(self, i, s):
        j = self.jobs[i]
        return abstract_claims(s.actors[i].snapshot or s.image,
                               j.ops if j.declared is None else j.declared)

    def inspect(self, s):
        holders = [i for i, a in enumerate(s.actors) if a.locks]
        for pos, i in enumerate(holders):
            for j in holders[:pos]:
                require(not intersects(self.claims(i, s), self.claims(j, s)),
                        "semantic-exclusion", str((j, i)))
        require(len(s.queue) == len(set(s.queue)) and set(s.queue) ==
                {i for i, t in enumerate(s.actors) if t.phase in ("Queue", "Validate")}, "rank-table")
        edges = {}
        publishers = [str(i) for i, t in enumerate(s.actors) if t.phase == "Publishing"]
        require(len(publishers) <= 1, "single-publisher")
        for rank, i in enumerate(s.queue):
            require(not s.actors[i].locks, "queued-with-locks")
            def pending(n):
                spec = self.jobs[n]
                return abstract_claims(s.image, spec.ops if spec.declared is None else spec.declared)
            need = pending(i)
            edges[str(i)] = {str(j) for j in holders if intersects(need, self.claims(j, s))}
            edges[str(i)].update(str(j) for j in s.queue[:rank] if intersects(need, pending(j)))
        for i, a in enumerate(s.actors):
            if a.phase == "Ready":
                edges[str(i)] = set(publishers)
            if a.phase == "Publishing":
                edges[str(i)] = {"device-completion"}
            if a.phase in ("Committed", "Aborted", "Conflict"):
                require(not a.private and not a.locks, "terminal-holds-resources")
        require(not cycle(edges), "transaction-wait-cycle")
        history = tuple((i, a.before, a.results) for i, a in enumerate(s.actors)
                        if a.phase == "Committed")
        require(self.serializable(history, tuple(s.image)), "not-strictly-serializable",
                str(tuple(i for i, _, _ in history)))

    @lru_cache(maxsize=8192)
    def serializable(self, history, final):
        # Search every serial order compatible with all response-before-begin edges.
        for order in permutations(history):
            db, done = BASE, set()
            for i, required, observed in order:
                if not set(required) <= done:
                    break
                result = serial_run(db, self.jobs[i])
                if result is None or result[1] != observed:
                    break
                db = result[0]
                done.add(i)
            else:
                if db == final:
                    return True
        return False

    def terminal(self, s):
        require(all(a.phase in ("Committed", "Aborted", "Conflict") for a in s.actors),
                "transaction-stranded")
        return "/".join(a.reason or a.phase for a in s.actors)
