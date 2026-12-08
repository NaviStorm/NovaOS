#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Compare Git attributes and actual exported bytes with the installed projection."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile

BASE = "9ac2510853d98149863b2eb6079dd919a4e34ca8"
ROOT = Path(__file__).resolve().parents[4]
LOCK = json.loads((ROOT / "components/novadrivers.lock.json").read_bytes())


def check(ok, what):
    if not ok:
        raise ValueError(what)


def verify(provider, installed, scratch):
    files = LOCK["files"]
    names = sorted(files)
    keys = [n for n in names if n.endswith(".gitattributes")]
    check(len(keys) == 2, "attributes")
    for n, row in files.items():
        p = installed / n
        check(p.resolve(strict=True) == p and p.is_file() and
              hashlib.sha256(p.read_bytes()).hexdigest() == row["sha256"] and
              bool(p.stat().st_mode & 0o111) == (row["mode"] == "100755"), n)
    with tempfile.TemporaryDirectory(dir=scratch) as tmp:
        env = dict(os.environ, GIT_INDEX_FILE=str(Path(tmp) / "index"), GIT_ATTR_NOSYSTEM="1",
                   GIT_NO_REPLACE_OBJECTS="1", GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL="")
        for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_OBJECT_DIRECTORY",
                    "GIT_ALTERNATE_OBJECT_DIRECTORIES"):
            env.pop(key, None)

        def git(repo, *args):
            return subprocess.check_output(["git", "-C", repo, "-c", "core.attributesFile=/dev/null",
                                            *args], env=env)

        def attrs(repo, *opts):
            out = git(repo, "check-attr", *opts, "-z", "--all", "--", *names).split(b"\0")
            check(out.pop() == b"" and len(out) % 3 == 0, "attributes response")
            return sorted(tuple(x.decode() for x in out[i:i+3]) for i in range(0, len(out), 3))

        git(tmp, "init", "-q", "--template=")
        actual = attrs(tmp, "--cached")  # empty scratch index
        check(not actual, "unexpected local attributes")
        gitdir = str(Path(tmp) / ".git")
        actual = git(installed, "--git-dir=" + gitdir, "--work-tree=" + str(installed),
                     "check-attr", "-z", "--all", "--", *names)
        for repo, rev in ((ROOT, BASE), (provider, LOCK["commit"])):
            git(repo, "read-tree", rev)
            check(git(repo, "check-attr", "--cached", "-z", "--all", "--", *names) == actual, rev)
            archive = git(repo, "archive", "--format=tar", rev, "--", *names)
            seen = set()
            with tarfile.open(fileobj=io.BytesIO(archive)) as stream:
                for m in stream:
                    if m.isdir():
                        continue
                    check(m.isfile() and m.name in files and m.name not in seen, m.name)
                    seen.add(m.name)
                    check(stream.extractfile(m).read() == (installed / m.name).read_bytes()
                          and bool(m.mode & 0o111) == (files[m.name]["mode"] == "100755"), m.name)
            check(seen == set(names), "incomplete export")
        rows = attrs(provider, "--cached")
        for name in names:
            if name.startswith("novaOS/tests/killer_e2400/paquet/") and name.endswith((".pkg01", ".sig")):
                check((name, "binary", "set") in rows and (name, "text", "unset") in rows, name)
        return dict(base=BASE, provider=LOCK["commit"], files=len(names), attributes=rows, rules=keys)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("provider", "installed", "scratch"):
        cli.add_argument(name, type=lambda s: Path(s).resolve(strict=True))
    print(json.dumps(verify(**vars(cli.parse_args())), indent=2, sort_keys=True))
