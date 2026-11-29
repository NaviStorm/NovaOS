"""Versioned factual inventories. No SDK, comments or source bodies are redistributed."""
import gzip
import hashlib
import io
import json
import os
from pathlib import Path

BASE = Path(__file__).resolve().parents[3] / "docs/api-publiques/catalogue"
OUT = BASE / "integral"
FIELDS = ("id", "name", "kind", "declaration", "facts")


def json_bytes(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def file_hash(path):
    with path.open("rb") as f:
        h = hashlib.sha256()
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
        return h.hexdigest()


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_bytes() == data:
        return
    temp = path.with_name(path.name + ".tmp." + str(os.getpid()))
    temp.write_bytes(data)
    temp.replace(path)


def packed(data):
    stream = io.BytesIO()
    with gzip.GzipFile(fileobj=stream, mode="wb", mtime=0, compresslevel=6) as f:
        f.write(data)
    return stream.getvalue()


def key(prefix, *parts):
    return prefix + "." + digest(json_bytes(parts))[:32]


class Module:
    def __init__(self, provider, edition, name, arch, ref, evidence):
        self.meta = dict(provider=provider, edition=edition, module=name, architecture=arch,
                         reference=ref, evidence=evidence)
        self.records = {}
        self.repeated = 0

    def add(self, ident, name, kind, decl="", **facts):
        if not all(isinstance(x, str) and x for x in (ident, name, kind)):
            raise ValueError("missing identity")
        row = [ident, name, kind, decl, {k: v for k, v in facts.items() if v not in (None, "", [], {})}]
        old = self.records.get(ident)
        if old is not None:
            if old != row:
                raise ValueError("conflicting declarations " + ident)
            self.repeated += 1
        self.records[ident] = row

    def finish(self, expected, skipped=None):
        actual = len(self.records)
        skipped = {k: v for k, v in (skipped or {}).items() if v}
        if expected != actual + self.repeated + sum(skipped.values()):
            raise ValueError("unreconciled denominator " + str(self.meta))
        raw = b"".join(json_bytes(self.records[k]) + b"\n" for k in sorted(self.records))
        sha = digest(raw)
        if actual:
            write(OUT / "objects" / (sha + ".jsonl.gz"), packed(raw))
        return dict(self.meta, expected=expected, unique=actual, repeated=self.repeated,
                    skipped=skipped, sha256=sha)


def manifest(name, modules, **metadata):
    data = dict(schema=1, fields=FIELDS, **metadata, modules=sorted(modules, key=lambda m:
                (m["module"], m["architecture"], m["edition"], m["evidence"])))
    path = OUT / (name + ".json")
    if path.exists():
        previous = path.read_bytes()
        def editions(snapshot):
            return {(m["provider"], m["edition"], m["architecture"]) for m in snapshot["modules"]}
        before = editions(json.loads(previous))
        after = editions(data)
        if after - before:
            for archived in OUT.glob(name + "-history-*.json"):
                if editions(json.loads(archived.read_bytes())) & (after - before):
                    raise ValueError("edition already archived; examine its existing manifest")
        if before - after:
            if not after or before & after:
                raise ValueError("partial replacement of previous editions; retain them or use a new manifest name")
            # A successive release can replace the current pointer while the old edition remains searchable.
            archive = OUT / (name + "-history-" + digest(previous) + ".json")
            write(archive, previous)
    write(path, json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True).encode() + b"\n")


def locked(path):
    item = json.loads((BASE / "collecte.lock.json").read_text())["inputs"][path.name]
    if file_hash(path) != item["sha256"]:
        raise ValueError("invalid source digest " + path.name)
    return item["url"], item["sha256"]
