"""Finite namespace and the coordinator's reservation compiler (laboratory only)."""
from typing import NamedTuple


class Entry(NamedTuple):
    oid: int
    parent: int
    name: str
    data: object = None
    meta: int = 0


INITIAL = (Entry(1, 0, ""), Entry(2, 1, "d"), Entry(3, 1, "e"),
           Entry(4, 2, "a", 1), Entry(5, 3, "b", 1), Entry(6, 2, "sub"),
           Entry(7, 6, "leaf", 1))

# Local handles predate any transaction. Capabilities are checked separately
# from conflict keys. No identifier in this model is a real system capability.
HANDLES = {"root": 1, "d": 2, "e": 3, "a": 4, "old-a": 4, "alias-a": 4,
           "delegated-a": 4, "readonly-a": 4, "b": 5, "sub": 6, "leaf": 7}
MUTATIONS = {"write", "add-read", "if-one", "set-meta", "create", "move"}


class Op(NamedTuple):
    kind: str
    handle: str
    name: str = ""
    dest: str = ""
    value: int = 0


class Job(NamedTuple):
    ops: tuple
    mode: str = "optimistic"
    form: str = "explicit"
    # Pessimistic underdeclaration and malformed wire requests are negative inputs.
    declared: object = None


class Refused(Exception):
    pass


def row(world, oid):
    return next(entry for entry in world if entry.oid == oid)


def parents(world, oid):
    while oid:
        yield oid
        oid = row(world, oid).parent


def checked_handle(op):
    if op.handle.startswith("other-volume") or op.dest.startswith("other-volume"):
        raise Refused("CrossVolume")
    if op.handle not in HANDLES or (op.dest and op.dest not in HANDLES):
        raise Refused("Denied")
    if op.handle == "readonly-a" and op.kind in (MUTATIONS | {"dir-x", "tree-x", "file-x"}):
        raise Refused("Denied")
    if op.kind in ("create", "lookup", "move") and (
            not op.name or op.name in (".", "..") or "/" in op.name or "\x00" in op.name):
        raise Refused("Invalid")
    if op.kind == "move" and not op.dest:
        raise Refused("Invalid")
    if op.kind not in MUTATIONS | {"read", "meta", "list", "tree", "tree-x", "dir-s", "dir-x", "file-s", "file-x", "lookup"}:
        raise Refused("Invalid")
    return HANDLES[op.handle]


def footprint(world, ops, mutant=""):
    keys = {}
    def put(key, mode):
        keys[key] = max(keys.get(key, 0), mode)

    def path(oid):
        for anc in parents(world, oid):
            put(("link", anc), 1)

    for op in ops:
        oid = checked_handle(op)
        entry = row(world, oid)
        path(oid)
        if op.kind in ("read", "write", "add-read", "if-one"):
            key = op.handle if mutant == "alias" and op.handle == "alias-a" else oid
            put(("data", key), 1 if op.kind == "read" else 2)
        elif op.kind in ("meta", "set-meta"):
            put(("meta", oid), 1 if op.kind == "meta" else 2)
        elif op.kind in ("lookup", "create"):
            put(("name", oid, op.name), 1 if op.kind == "lookup" else 2)
            if op.kind == "create":
                put(("entries", oid), 2)
        elif op.kind == "list":
            put(("entries", oid), 1)
        elif op.kind in ("file-s", "file-x"):
            for facet in ("link", "meta", "data"):
                put((facet, oid), 2 if op.kind == "file-x" else 1)
        elif op.kind in ("dir-s", "dir-x"):
            for facet in ("link", "meta", "entries"):
                put((facet, oid), 2 if op.kind == "dir-x" else 1)
        elif op.kind in ("tree", "tree-x"):
            for child in world:
                if oid in parents(world, child.oid):
                    for facet in ("data", "meta", "entries", "link"):
                        put((facet, child.oid), 2 if op.kind == "tree-x" else 1)
        elif op.kind == "move":
            dest = HANDLES[op.dest]
            path(dest)
            put(("link", oid), 2)
            for parent, name in ((entry.parent, entry.name), (dest, op.name)):
                put(("entries", parent), 2)
                put(("name", parent, name), 2)
    return tuple(sorted(keys.items(), key=lambda item: (item[0][0], isinstance(item[0][1], str),
                                                        item[0][1], item[0][2:])))


def collision(a, b):
    other = dict(b)
    return any(key in other and (mode == 2 or other[key] == 2) for key, mode in a)


def evaluate(world, op, reads):
    oid = checked_handle(op)
    entry = row(world, oid)
    if op.kind in ("read", "write", "if-one", "add-read", "file-s", "file-x") and entry.data is None:
        raise Refused("WrongType")
    if op.kind in ("create", "lookup", "list", "tree", "tree-x", "dir-s", "dir-x") and entry.data is not None:
        raise Refused("WrongType")
    if op.kind == "read":
        return entry.data, None
    if op.kind == "meta":
        return entry.meta, None
    if op.kind == "list":
        return tuple(sorted(e.name for e in world if e.parent == oid)), None
    if op.kind in ("dir-s", "dir-x", "file-s", "file-x"):
        return None, None
    if op.kind in ("tree", "tree-x"):
        return tuple(e for e in world if oid in parents(world, e.oid)), None
    if op.kind == "lookup":
        return next((e.oid for e in world if (e.parent, e.name) == (oid, op.name)), 0), None
    if op.kind == "set-meta":
        return None, entry._replace(meta=op.value)
    if op.kind == "write":
        return None, entry._replace(data=op.value)
    if op.kind in ("add-read", "if-one") and (not reads or type(reads[-1]) is not int):
        raise Refused("Invalid")
    if op.kind == "add-read":
        return None, entry._replace(data=reads[-1] + op.value)
    if op.kind == "if-one":
        return None, entry._replace(data=op.value) if reads[-1] == 1 else None
    if op.kind == "move":
        parent = HANDLES[op.dest]
        if row(world, parent).data is not None or oid in parents(world, parent):
            raise Refused("Invalid")
        if any((e.parent, e.name) == (parent, op.name) for e in world):
            raise Refused("Exists")
        return None, entry._replace(parent=parent, name=op.name)
    if any((e.parent, e.name) == (oid, op.name) for e in world):
        raise Refused("Exists")
    return None, Entry(max(e.oid for e in world) + 1, oid, op.name, op.value)


def overlay(world, changed):
    entries = {e.oid: e for e in world}
    entries.update((e.oid, e) for e in changed)
    return tuple(entries[i] for i in sorted(entries))
