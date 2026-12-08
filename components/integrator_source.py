# SPDX-License-Identifier: MIT
"""Export only the retained NovaOS blobs, without reading excluded data for attributes."""
import hashlib
from pathlib import Path
import subprocess as sp
import tempfile


def require(ok, message):
    if not ok:
        raise ValueError(f"NovaOS export: {message}")


def retained_paths(raw, excluded):
    retained = {}
    reserved = {n.casefold() for n in excluded}
    for entry in raw.split(b"\0"):
        if not entry:
            continue
        spec, name = entry.decode().split("\t", 1)
        if name.split("/")[0] == "novaFS" or name.startswith(("components/coreutils/", "components/cut/")):
            continue
        if name in excluded:
            continue
        mode, kind, oid = spec.split()
        require(kind == "blob" and mode in ("100644", "100755"), name)
        require(name not in retained and name.casefold() not in reserved, f"duplicate or alias {name}")
        require(all(part not in ("", ".", "..") and part.casefold() != ".git"
                    for part in name.split("/")), name)
        retained[name] = (mode, oid)
    return retained


def attributes(repo, scratch, retained, env):
    # Reconstruct only retained metadata in a private index. check-attr --cached
    # sees versioned attributes, including ancestor rules, without the worktree.
    # Reject conversions rather than silently changing git archive semantics.
    private = dict(env, GIT_INDEX_FILE=str(scratch / "attributes.index"))

    def git(*args, data=b""):
        return sp.check_output(["git", "-C", repo, "-c", "core.splitIndex=false",
                                "-c", "core.sparseCheckout=false", *args], input=data, env=private)

    eol = git("config", "--default=false", "--get", "core.autocrlf").strip().lower()
    require(eol in (b"false", b"no", b"off", b"0"), "review core.autocrlf")
    rows = b"".join(f"{mode} {oid}\t{name}\0".encode() for name, (mode, oid) in retained.items())
    git("update-index", "-z", "--index-info", data=rows)
    names = set(retained)
    for name in retained:
        for parent in Path(name).parents:
            if parent != Path("."):
                names.update((str(parent), str(parent) + "/"))
    keys = ("export-ignore", "export-subst", "filter", "working-tree-encoding", "ident", "text", "eol", "crlf")
    ordered = [name.encode() for name in sorted(names)]
    raw = git("check-attr", "--cached", "-z", "--stdin", *keys, data=b"\0".join(ordered) + b"\0")
    values = iter(raw.split(b"\0"))
    for name in ordered:
        for key in keys:
            require(next(values, None) == name and next(values, None) == key.encode(), "attribute response")
            require(next(values, None) in (b"unspecified", b"unset"),
                    f"review archive conversion {key} for {name.decode()}")
    require(list(values) == [b""], "incomplete attribute response")


def export(repo, revision, stage, excluded, git, env):
    raw = git(repo, "ls-tree", "-rz", revision)
    retained = retained_paths(raw, set(excluded))
    with tempfile.TemporaryDirectory(dir=stage.parent) as tmp:
        attributes(repo, Path(tmp), retained, env)
    export_retained(repo, stage, retained, env)


def export_retained(repo, stage, retained, env):
    # Feed only retained object IDs. git archive can consult excluded blobs
    # while resolving attributes even when no excluded bytes reach the tar.
    with tempfile.TemporaryFile(dir=stage.parent) as request:
        for _, oid in retained.values():
            request.write(oid.encode() + b"\n")
        request.seek(0)
        with sp.Popen(["git", "-C", repo, "cat-file", "--batch"], stdin=request,
                      stdout=sp.PIPE, env=env) as proc:
            try:
                for name, (mode, oid) in retained.items():
                    header = proc.stdout.readline().split()
                    require(len(header) == 3 and header[:2] == [oid.encode(), b"blob"], name)
                    remaining = int(header[2])
                    require(remaining >= 0, name)
                    digest = hashlib.sha1(b"blob " + header[2] + b"\0")
                    path = stage / name
                    require(path.resolve() == path, name)
                    path.parent.mkdir(parents=True, exist_ok=True)
                    with path.open("xb") as dest:
                        while remaining:
                            block = proc.stdout.read(min(remaining, 1024 * 1024))
                            require(block, f"short object {name}")
                            digest.update(block)
                            dest.write(block)
                            remaining -= len(block)
                    require(proc.stdout.read(1) == b"\n" and digest.hexdigest() == oid, name)
                    path.chmod(int(mode, 8) & 0o777)
                require(not proc.stdout.read(1), "trailing Git data")
            finally:
                proc.stdout.close()
            require(proc.wait() == 0, "incomplete OS export")
