#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""06B evidence only. Compare a frozen five-provider reference and the six-provider build."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess as sp
import sys
import tempfile

BASE = "0a13fe404f891e7ddf6b88e80aa0db30d312ec5e"
SHELL = "b9e283e801f67ebc536d7ae235f768375cd03da3"
MANIFEST = "4e7502ef1a26f7ee1485b0e66860c3952864b490eaf821d8322e42b70dc9e21b"


def check(ok, label):
    if not ok:
        raise ValueError(label)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def deps(path, root):
    files = path.read_text().splitlines()[0].split()[1:]
    return sorted({(root / "novaOS" / f).resolve(strict=True).relative_to(root).as_posix() for f in files})


def compare(old, new, shell, repo):
    meta = shell / "migration"
    manifest = meta / "SHA256SUMS"
    check(sha(manifest) == MANIFEST, "06A manifest")
    for line in manifest.read_text().splitlines():
        digest, name = line.split(maxsplit=1)
        check(sha(shell / name) == digest, name)
    # Pinned evidence helpers only. The production assembler never imports these.
    sys.path[:0] = [str(new / "components"), str(shell / "tools")]
    import novacoreutils as nc
    import assemble as a
    import cache
    nc.verify(new / "components")
    prior = read(meta / "evidence/comparison.json")
    receipt = Path("components/.novacoreutils.json")
    before, after = read(old / receipt), read(new / receipt)
    check(before["novaOS"] == BASE and after["novaShell"]["commit"] == SHELL, "source revisions")
    check(sha(old / receipt) == prior["system_receipt"], "reference receipt")
    check({**before, "novaOS": after["novaOS"], "novaShell": after["novaShell"]} == after, "other imports")
    check(a.source_identity(old) == read(meta / "source.lock.json")["assembled_inputs"], "06A inputs")
    previous, current = a.inputs_tree(old), a.inputs_tree(new)
    delta = sorted(n for n in current.keys() | previous.keys() if current.get(n) != previous.get(n))
    allowed = {"components/" + n for n in (".novacoreutils.sha256", "check_sdk_registry.py",
               "integrator_source.py", "novacoreutils.py", "novashell.lock.json", "novashell_source.py",
               "test_novacoreutils.py")} | {"novaOS/Makefile"}
    check(all(n in allowed or n.startswith("components/raccordement/novashell/") for n in delta), delta)
    # Compare raw retained export with the actual prior git-archive based assembly,
    # including binary files and executable modes, checking the complete path set.
    excluded = set().union(*(read(new / "components" / (k.lower() + ".lock.json"))["files"] for k in ("novaSDK", "novaKernel", "novaDrivers", "novaShell")))
    names = set(nc.git(repo, "ls-tree", "-rz", "--name-only", BASE).decode().split("\0")[:-1])
    names = {n for n in names - excluded if not n.startswith(("novaFS/", "components/coreutils/", "components/cut/"))}
    with tempfile.TemporaryDirectory(dir=new.parent) as temp:
        dest = Path(temp)
        nc.integrator_source.export(repo, BASE, dest, excluded, nc.git, nc.ENV)
        retained = a.inputs_tree(dest)
        check(retained == {n: previous[n] for n in names}, "archive compatibility")
        export = dict(identity=a.source_identity(dest), executable=sum(m == "100755" for m, _ in retained.values()),
                      nul_bytes_files=sum(b"\0" in (dest / n).read_bytes() for n in names),
                      attributes={n: (dest / n).read_text() for n in names if Path(n).name == ".gitattributes"})
    versions = {k: sp.check_output(cmd, text=True, env=a.ENV).strip() for k, cmd in (
        ("rustc", ["rustup", "run", "stable", "rustc", "-Vv"]),
        ("cargo", ["rustup", "run", "stable", "cargo", "-V"]),
        ("git", ["git", "--version"]), ("make", ["make", "--version"]),
        ("clang_registry", ["/usr/bin/clang", "--version"]))}
    versions["clang_registry"] = versions["clang_registry"].splitlines()[0]
    check(versions == prior["versions"], "toolchain")
    crates = cache.inventory(new)
    check(crates == read(meta / "evidence/cache.json"), "offline inputs")
    products = runpy.run_path(str(new / "components/raccordement/novakernel/compare.py"))["products"]
    targets = {}
    for isa, known in prior["targets"].items():
        release = new / "novaOS/target" / isa / "release"
        paths = products(release, known["products"])
        digests = {name: sha(path) for name, path in paths.items()}
        check(digests == known["products"], [k for k in digests if digests[k] != known["products"].get(k)])
        service, = release.glob("build/novaos-*/out/service-target/" + isa + "/release/nsh.d")
        lib = sha(service.parent / "libnova_cli.rlib")
        host = new / "novaOS/build/host06" / (isa.split("-")[0] + "-vi_memoire")
        check(lib == known["nova_cli_rlib"] and sha(host) == known["vi_memoire_darwin"], isa)
        used = {name: deps(service.parent / (name + ".d"), new) for name in ("nsh", "vi", "libnova_cli")}
        used["vi_memoire"] = deps(host.with_suffix(".d"), new)
        check(used == known["dependencies"], "compiler inputs")
        check({n: current[n] for n in set().union(*used.values())} == known["direct_and_transitive"], "input hashes")
        shared = {p.stem: [n for n in deps(p, new) if n.startswith("components/libraries/")]
                  for p in service.parent.glob("*.d")}
        check(shared == known["shared_readers"], "shared readers")
        targets[isa] = dict(products=digests, nova_cli_rlib=lib, vi_memoire_compile_only=sha(host),
                            inputs=used, shared_readers=sorted(shared), matches=len(digests) + 2)
    return dict(base=BASE, revision=after["novaOS"], supplier=SHELL, reference_manifest=MANIFEST,
                receipt=sha(new / receipt), old=a.source_identity(old), new=a.source_identity(new),
                differences=delta, retained=export, versions=versions, crates=len(crates["crates"]),
                targets=targets, catalogue_reused=read(meta / "evidence/catalogue.json"))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("before", "after", "shell", "repo"):
        cli.add_argument(key, type=lambda s: Path(s).resolve(strict=True))
    args = cli.parse_args()
    print(json.dumps(compare(args.before, args.after, args.shell, args.repo), indent=2, sort_keys=True))
