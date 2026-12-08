#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Compare committed assemblies and retain the actual catalogue failure, including its exit."""
import argparse
import collections
import csv
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import stat
import subprocess as sp
import sys
import tempfile

if not __debug__:
    raise SystemExit("Assertions required")
BASE = "23a80e9e43ec57871b0205628e01f20d03eb3257"
ANCHOR = "cc4f80099881c580d7c8d3632b55a0ee641fa7be"
PREFIX = "components/raccordement/novakeystore/"
CONTROL = {"components/" + name for name in (
    "check_sdk_registry.py", "novaauth_source.py", "novacoreutils.py", "projection_source.py",
    "test_novacoreutils.py", "novakeystore_source.py", "novakeystore.lock.json")}
CONTROL.update(("novaOS/Makefile", "components/raccordement/README.md",
                "components/raccordement/README.en.md"))
RECEIPT = "components/.novacoreutils.json"
GENERATED = {RECEIPT, "components/.novacoreutils.sha256"}
API = "novaOS/docs/api-publiques/"
ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
ENV.update(GIT_OPTIONAL_LOCKS="0", GIT_NO_REPLACE_OBJECTS="1", GIT_NO_LAZY_FETCH="1",
           GIT_ALLOW_PROTOCOL="", PYTHONDONTWRITEBYTECODE="1", CARGO_NET_OFFLINE="true")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(obj):
    return (json.dumps(obj, sort_keys=True, indent=2, ensure_ascii=False) + "\n").encode()


def git(*args):
    return sp.check_output(["git", "-C", opt.history, *args], env=ENV)


def inventory(root):
    result = {}
    for p in root.rglob("*"):
        assert not p.is_symlink(), p.name
        if p.is_dir():
            continue
        st = p.stat()
        assert stat.S_ISREG(st.st_mode)
        with p.open("rb") as f:
            digest = hashlib.file_digest(f, "sha256").hexdigest()
        result[p.relative_to(root).as_posix()] = [oct(stat.S_IMODE(st.st_mode)), digest]
    return result


def compare():
    old, new = opt.reference, opt.candidate
    a, b = [json.loads((root / RECEIPT).read_bytes()) for root in (old, new)]
    rev = b["novaOS"]
    assert a["novaOS"] == BASE
    git("merge-base", "--is-ancestor", BASE, rev)
    changed = set(git("diff", "--name-only", "-z", BASE, rev).decode().split("\0")[:-1])
    assert all(n in CONTROL or n.startswith(PREFIX) for n in changed)
    assert not git("diff", "--diff-filter=D", "--name-only", BASE, rev)
    doc = b.pop("novaKeyStore")
    for record, commit in ((a, BASE), (b, rev)):
        assert record.pop("novaOS") == commit
        assert record["novaNet"].pop("novaOS") == commit
        assert record["novaAuth"].pop("novaOS") == commit
        # Both genuine receipt checks already validated the revision-specific commit and trees.
        record["novaAuth"].pop("history")
    assert a == b
    for root in (old, new):
        sp.run([sys.executable, "-B", "components/novacoreutils.py", "check"],
               cwd=root, env=ENV, check=True, stdout=sp.DEVNULL)
    left, right = inventory(old), inventory(new)
    delta = {n for n in left.keys() | right.keys() if left.get(n) != right.get(n)}
    assert delta == changed | GENERATED, sorted(delta ^ (changed | GENERATED))
    for n in changed:
        spec = git("ls-tree", rev, "--", n).split()
        assert right[n] == [oct(int(spec[0], 8) & 0o777), sha(git("cat-file", "blob", spec[2]))]
    same = {n: row for n, row in left.items() if n not in delta}
    assert same == {n: row for n, row in right.items() if n not in delta}
    assert all(n in same for n in doc["mixed"]) and len(doc["mixed"]) == 7
    assert "novaOS/kernel/build.rs" in same
    locks = {n: r[1] for n, r in same.items() if re.fullmatch(r"components/nova[a-z]+\.lock\.json", n)}
    assert len(locks) == 8
    for n in doc["mixed"]:
        assert git("show", rev + ":" + n) == (new / n).read_bytes()
    source = {n: r for n, r in same.items() if Path(n).suffix.lower() in
              (".rs", ".s", ".asm", ".c", ".h", ".cc", ".cpp", ".hpp", ".ld", ".toml", ".lock")}
    material = {n: r for n, r in same.items() if n.startswith(
        (API, "novaOS/scripts/inventaire_externe/", "novaOS/docs/novakeystore/")) or n in {
            "novaOS/scripts/catalogue_api_externes.py", "novaOS/scripts/controle_api_publiques.py",
            "novaOS/tests/cycles_catalogue.py", "novaOS/tests/registre_api_publiques.py",
            "novaOS/tests/abi_registre.py", "novaOS/LICENSE"}}
    (opt.private / "identical.json").write_bytes(encode(same))
    (opt.private / "catalogue-inputs.json").write_bytes(encode(material))
    return dict(base=BASE, revision=rev, changed=sorted(delta), identical=len(same),
                identical_sha256=sha(encode(same)), source_subset=len(source), source_sha256=sha(encode(source)),
                catalogue_inputs=len(material), catalogue_inputs_sha256=sha(encode(material)),
                unchanged_locks=locks, mixed=doc["mixed"], binary_results_reused=0)


def catalogue(root, rev, label):
    directory = git("rev-parse", "--absolute-git-dir").decode().strip()
    with tempfile.TemporaryDirectory(dir=opt.private) as tmp:
        env = dict(ENV, GIT_DIR=directory, GIT_WORK_TREE=str(root),
                   GIT_INDEX_FILE=str(Path(tmp) / "index"))
        def index(*args, data=None):
            return sp.check_output(["git", "-c", "core.splitIndex=false", "-c", "core.sparseCheckout=false",
                                    *args], input=data, cwd=root, env=env)
        index("read-tree", rev)
        entries = {}
        for provider in ("sdk", "kernel", "drivers", "shell", "net", "auth") + (
                ("keystore",) if rev != BASE else ()):
            rows = json.loads((root / ("components/nova" + provider + ".lock.json")).read_bytes())["files"]
            assert not entries.keys() & rows.keys()
            entries.update(rows)
        index("update-index", "-z", "--index-info", data=b"".join(
            f"{r['mode']} {r['blob']}\t{n}\0".encode() for n, r in entries.items()))
        for lang in ("fr", "en"):
            n = "novaOS/docs/novakeystore/contrat." + lang + ".md"
            assert index("ls-files", "--stage", "--", n).split()[1] == git("rev-parse", BASE + ":" + n).strip()
        outputs = {}
        for name, args in (
            ("anchor", ["novaOS/scripts/inventaire_externe/controle.py", "--against", ANCHOR]),
            ("cycles", ["novaOS/tests/cycles_catalogue.py", "-v"]),
            ("full", ["novaOS/scripts/catalogue_api_externes.py"]),
        ):
            command = [sys.executable, "-B", *args]
            p = sp.run(command, cwd=root, env=env, stdout=sp.PIPE, stderr=sp.STDOUT)
            (opt.private / f"{label}-{name}.log").write_bytes(p.stdout)
            (opt.private / f"{label}-{name}.json").write_bytes(encode(dict(
                argv=command, cwd=str(root), exit=p.returncode, revision=rev, sha256=sha(p.stdout),
                environment={k: env[k] for k in ("PATH", "GIT_INDEX_FILE", "GIT_DIR", "GIT_WORK_TREE",
                                                  "GIT_ALLOW_PROTOCOL", "PYTHONDONTWRITEBYTECODE")})))
            outputs[name] = dict(exit=p.returncode, argv=["$PY", "-B", *args])
            if name == "full":
                assert p.returncode == 1 and b'list(REVISIONS).index(row["edition"])' in p.stdout
                assert b"ValueError: list.index(x): x not in list" in p.stdout
                normalized = p.stdout.replace(os.fsencode(root) + b"/", b"$ASSEMBLY/")
                (opt.private / (label + ".normalized")).write_bytes(normalized)
                outputs[name].update(status="FAILED (historical)", normalized_sha256=sha(normalized))
            else:
                assert p.returncode == 0
                if name == "cycles":
                    assert b"Ran 15 tests" in p.stdout and p.stdout.rstrip().endswith(b"OK")
                else:
                    assert b"22509 observations, 9387 identifiants" in p.stdout
    return outputs


def operations():
    root = opt.candidate
    with (root / API / "registre.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    ks = [r for r in rows if r["domain"] == "keystore"]
    assert len(ks) == 15
    names = {r["id"]: r["api"] for r in ks}
    assert names["keystore.audit"] == "proposal:keystore.watch"
    for r in ks:
        assert [r[k] for k in ("owner", "implementation", "abi", "stability", "target",
                               "qualification", "native_selectors")] == [
            "NovaKeyStore", "proposed", "IPC-proposed", "design", "pre-v0.30.0", "not-run", "-"]
    users = [r["id"] for r in rows if r["evidence"] == "novaOS/docs/novakeystore/contrat.fr.md"]
    assert sorted(users) == sorted([*names, "identity.crypto"])
    for lang in ("fr", "en"):
        raw = (root / f"novaOS/docs/novakeystore/contrat.{lang}.md").read_text()
        q = chr(96)
        found = [n for line in raw.splitlines() if line.startswith("| " + q)
                 for n in re.findall(q + "([a-z]+)" + q, line.split("|")[1])]
        assert sorted("proposal:keystore." + n for n in found) == sorted(names.values())
    sys.path.insert(0, str(root / "novaOS/scripts/inventaire_externe"))
    import reference_model as model
    missing = collections.Counter(r["edition"] for r in model.records()
                                  if r["provider"] == "novaos" and r["edition"] not in model.REVISIONS)
    assert missing == {"v0.25.0-udp-lab": 35, "v0.25.0-tcp-lab": 51,
                       "v0.25.0-config-lab": 30, "v0.25.0-auto-lab": 14}
    return dict(operations=names, readers=sorted(users), missing_editions=missing)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("history", "reference", "candidate", "private"):
        cli.add_argument(name, type=lambda s: Path(s).resolve())
    opt = cli.parse_args()
    opt.private.mkdir(mode=0o700)
    report = compare()
    report.update(operations())
    left = catalogue(opt.reference, BASE, "base")
    right = catalogue(opt.candidate, report["revision"], "candidate")
    assert left == right
    assert (opt.private / "base.normalized").read_bytes() == (opt.private / "candidate.normalized").read_bytes()
    report.update(catalogue=right, python=platform.python_version(), host=platform.machine(),
                  interpreter_sha256=sha(Path(sys.executable).read_bytes()),
                  git=git("--version").decode().strip(), make=sp.check_output(["make", "--version"]).decode().splitlines()[0])
    print(encode(report).decode(), end="")
