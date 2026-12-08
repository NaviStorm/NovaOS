#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Assemble pinned NovaOS, NovaCoreUtils, NovaFS, NovaSDK, NovaKernel, NovaDrivers, NovaShell, NovaNet, NovaAuth and NovaKeyStore inputs offline."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

import integrator_source
import novaauth_source as auth
import novakeystore_source as keystore
import novanet_source as net
import novashell_source as shell
import novadrivers_source as drivers
import projection_source as projection
import novafs_source as fs
import novakernel_source as kernel
import novasdk_source as sdk

HERE = Path(__file__).resolve().parent
LOCK = HERE / "novacoreutils.lock.json"
URL = "https://github.com/NovaOS-Foundation/NovaCoreUtils.git"
ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
ENV.update(GIT_NO_REPLACE_OBJECTS="1", GIT_NO_LAZY_FETCH="1",
           GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0", GIT_ALLOW_PROTOCOL="")


def git(repo, *args):
    return subprocess.check_output(["git", "-C", repo, *args], env=ENV)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pins():
    data = json.loads(LOCK.read_text())
    require(data["repository"] == URL and set(data["trees"]) == {"coreutils", "cut"},
            "Unexpected NovaCoreUtils lock")
    for entry in data["trees"].values():
        for key, size in (("commit", 40), ("tree", 40), ("sha256", 64)):
            require(re.fullmatch("[0-9a-f]{%d}" % size, entry[key]), f"Invalid {key}")
    return data["trees"]


def digest(root):
    # Include every path and byte. No links, executable files or ignored extras.
    require(root.is_dir() and not root.is_symlink(),
            f"Missing or unsafe {root}. Run components/novacoreutils.py assemble --help")
    rows = []
    def visit(directory):
        for p in directory.iterdir():
            require(not p.is_symlink(), f"Unexpected link {p}")
            if p.is_dir():
                require(any(p.iterdir()), f"Unexpected empty directory {p}")
                visit(p)
            else:
                require(p.is_file() and not p.stat().st_mode & 0o111, f"Unexpected type or mode {p}")
                rows.append((p.relative_to(root).as_posix(), hashlib.sha256(p.read_bytes()).hexdigest()))
    visit(root)
    return hashlib.sha256(json.dumps(sorted(rows), separators=(",", ":")).encode()).hexdigest()


def check(root, pin):
    require(digest(root) == pin["sha256"], f"Source mismatch in {root}")


def verify(parent, cut=False):
    require(parent.resolve(strict=True) == parent, "Linked assembly root")
    receipt = parent / ".novacoreutils.json"
    require(not receipt.is_symlink() and receipt.is_file() and receipt.stat().st_nlink == 1,
            "No prepared sources. Run make assemble COREUTILS_REPO=... NOVAFS_REPO=... NOVASDK_REPO=... NOVAKERNEL_REPO=... NOVADRIVERS_REPO=... NOVASHELL_REPO=... NOVANET_REPO=... NOVAAUTH_REPO=... NOVAKEYSTORE_REPO=... ASSEMBLY=... first")
    raw = receipt.read_bytes()
    recorded = json.loads(raw, object_pairs_hook=kernel.unique)
    validate(parent, recorded, cut)
    # Detect accidental substitution even by another well-formed integrator SHA.
    # This local checksum is not a signature. The assembly requires a trusted writer.
    checksum = receipt.with_suffix(".sha256")
    require(not checksum.is_symlink() and checksum.is_file() and checksum.stat().st_nlink == 1
            and checksum.read_bytes() == receipt_digest(raw), "Wrong or missing assembly receipt digest")


def receipt_digest(raw):
    return (hashlib.sha256(raw).hexdigest() + "\n").encode("ascii")


def validate(parent, recorded, cut):
    expected = {"novaOS", "coreutils", "novaFS", "novaSDK", "novaKernel", "novaDrivers", "novaShell", "novaNet", "novaAuth", "novaKeyStore"}
    require(isinstance(recorded, dict) and set(recorded) in (expected, expected | {"cut"}),
            "Invalid assembly receipt fields")
    revision = recorded["novaOS"]
    require(isinstance(revision, str) and re.fullmatch("[0-9a-f]{40}", revision)
            and revision != "0" * 40, "Invalid NovaOS revision")
    locked = pins()
    for name in (["coreutils", "cut"] if cut or "cut" in recorded or os.path.lexists(parent / "cut") else ["coreutils"]):
        require(recorded.get(name) == locked[name], f"Wrong revision for {name}")
        check(parent / name, locked[name])
    kit = sdk.pin()
    require(recorded.get("novaSDK") == sdk.receipt(kit), "Missing or wrong NovaSDK provenance")
    sdk.check(parent.parent, kit)
    storage = fs.pin()
    require(recorded.get("novaFS") == storage, "Missing or wrong NovaFS revision")
    fs.check(parent.parent / "novaFS", storage, built=True)
    package = kernel.pin()
    require(recorded.get("novaKernel") == kernel.receipt(package), "Missing or wrong NovaKernel provenance")
    kernel.check(parent.parent, package)
    driver = drivers.pin()
    drivers.distinct(driver, kit, package)
    checked = drivers.checked_receipt(parent.parent, driver)
    require(json.dumps(recorded.get("novaDrivers"), sort_keys=True) == json.dumps(checked, sort_keys=True),
            "Missing or wrong NovaDrivers provenance")
    shell_lock = shell.pin()
    shell.distinct(shell_lock, kit, package, driver)
    expected_shell = shell.checked_receipt(parent.parent, shell_lock)
    require(json.dumps(recorded.get("novaShell"), sort_keys=True) == json.dumps(expected_shell, sort_keys=True),
            "Missing or wrong NovaShell provenance")
    net_lock = net.pin()
    network = net.checked_receipt(parent.parent, revision, net_lock, kit, package, driver, shell_lock)
    require(json.dumps(recorded.get("novaNet"), sort_keys=True) == json.dumps(network, sort_keys=True),
            "Missing or wrong NovaNet provenance")
    require(isinstance(recorded.get("novaAuth"), dict), "Missing NovaAuth provenance")
    auth_lock = auth.pin()
    identity = auth.checked_receipt(parent.parent, revision, auth_lock, recorded["novaAuth"].get("history"),
                                    kit, package, driver, shell_lock, net_lock)
    require(json.dumps(recorded.get("novaAuth"), sort_keys=True) == json.dumps(identity, sort_keys=True),
            "Missing or wrong NovaAuth provenance")
    document = recorded["novaKeyStore"]
    require(isinstance(document, dict), "Missing NovaKeyStore provenance")
    expected_doc = keystore.checked_receipt(parent.parent, revision, keystore.pin(), document.get("history"),
                                             kit, package, driver, shell_lock, net_lock, auth_lock)
    require(json.dumps(document, sort_keys=True) == json.dumps(expected_doc, sort_keys=True),
            "Wrong NovaKeyStore provenance")


def export(repo, parent, name, pin):
    target = parent / name
    require(not target.exists() and not target.is_symlink(), f"Refusing to replace {target}")
    rev = pin["commit"]
    require(git(repo, "cat-file", "-t", rev) == b"commit\n", "Expected commit")
    tree = git(repo, "rev-parse", f"{rev}:components/{name}").decode().strip()
    require(tree == pin["tree"], f"Unexpected tree for {name}")
    with tempfile.TemporaryDirectory(dir=parent) as tmp:
        stage = Path(tmp) / name
        stage.mkdir()
        for row in git(repo, "ls-tree", "-rz", tree).split(b"\0"):
            if not row:
                continue
            meta, path = row.split(b"\t", 1)
            mode, kind, oid = meta.decode().split()
            parts = path.decode("ascii").split("/")
            require((mode, kind) == ("100644", "blob") and all(
                re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*", s) for s in parts),
                "Unsafe dependency entry")
            dest = stage.joinpath(*parts)
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("xb") as f:
                f.write(git(repo, "cat-file", "blob", oid))
        check(stage, pin)
        stage.rename(target)


def assemble(repo, output, revision, cut, fs_repo, sdk_repo, kernel_repo, drivers_repo, shell_repo, net_repo, auth_repo, keystore_repo):
    source = HERE.parent
    repo = repo.resolve(strict=True)
    fs_repo = fs_repo.resolve(strict=True)
    sdk_repo = sdk_repo.resolve(strict=True)
    kernel_repo = kernel_repo.resolve(strict=True)
    drivers_repo = drivers_repo.resolve(strict=True)
    shell_repo = shell_repo.resolve(strict=True)
    net_repo = net_repo.resolve(strict=True)
    auth_repo = auth_repo.resolve(strict=True)
    keystore_repo = keystore_repo.resolve(strict=True)
    require(not output.is_symlink() and not output.exists(), f"Destination already exists: {output}")
    require(output.absolute() == output.resolve(), "Linked destination parent")
    output = output.resolve()
    require(not any(output.is_relative_to(p) for p in (source, repo, fs_repo, sdk_repo, kernel_repo, drivers_repo, shell_repo, net_repo, auth_repo, keystore_repo)), "Use a separate build directory")
    sha = git(source, "rev-parse", "--verify", "--end-of-options", revision + "^{commit}").decode().strip()
    require(re.fullmatch("[0-9a-f]{40}", sha), "Invalid source commit")
    inputs = (LOCK, Path(__file__).resolve(), fs.LOCK, Path(fs.__file__).resolve(),
              sdk.LOCK, Path(sdk.__file__).resolve(), kernel.LOCK, Path(kernel.__file__).resolve(),
              drivers.LOCK, Path(drivers.__file__).resolve(), Path(projection.__file__).resolve(),
              shell.LOCK, Path(shell.__file__).resolve(), net.LOCK, Path(net.__file__).resolve(),
              keystore.LOCK, Path(keystore.__file__).resolve(),
              auth.LOCK, Path(auth.__file__).resolve(), Path(integrator_source.__file__).resolve())
    for path in inputs:
        require(git(source, "show", f"{sha}:components/{path.name}") == path.read_bytes(),
                f"Use the committed assembler and lock for {sha}")
    kit = sdk.pin()
    package = kernel.pin()
    require(not package["files"].keys() & kit["files"].keys(), "Overlapping Kernel and SDK imports")
    driver = drivers.pin()
    drivers.distinct(driver, kit, package)
    shell_lock = shell.pin()
    shell.distinct(shell_lock, kit, package, driver)
    network = net.pin()
    net.owners(network, kit, package, driver, shell_lock)
    identity = auth.pin()
    auth.distinct(identity, kit, package, driver, shell_lock, network)
    document = keystore.pin()
    keystore.distinct(document, kit, package, driver, shell_lock, network, identity)
    selected = pins()
    storage = fs.pin()
    # Reserve the destination exclusively, even if another assembler races this one.
    # A failed export never gets a receipt. Retry in a new directory.
    output.mkdir(mode=0o700)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / "assembly"
        stage.mkdir()
        excluded = {*kit["files"], *package["files"], *driver["files"], *shell_lock["files"], *network["files"], *identity["files"], *document["files"]}
        integrator_source.export(source, sha, stage, excluded, git, ENV)
        for path in inputs:
            require((stage / "components" / path.name).read_bytes() == path.read_bytes(),
                    f"Archive mismatch for {path.name}")
        sdk.export(sdk_repo, stage, kit, git)
        keystore.export(keystore_repo, stage, document, git)
        fs.export(fs_repo, stage, storage, git)
        for name in (["coreutils", "cut"] if cut else ["coreutils"]):
            export(repo, stage / "components", name, selected[name])
        kernel.export(kernel_repo, stage, package, git)
        auth.export(auth_repo, stage, identity, git)
        net.export(net_repo, stage, network, git)
        # The Drivers neighbour inventory includes the shared tests directory.
        installed_shell = shell.export(shell_repo, stage, shell_lock, git)
        installed = drivers.export(drivers_repo, stage, driver, git)
        installed_net = net.checked_receipt(stage, sha, network, kit, package, driver, shell_lock)
        net.check_history(source, sha, installed_net, git)
        proof = auth.history_proof(source, sha, identity, git)
        installed_auth = auth.checked_receipt(stage, sha, identity, proof, kit, package, driver, shell_lock, network)
        auth.check_history(source, sha, identity, installed_auth, git)
        doc_proof = projection.history_proof(source, sha, keystore.NEIGHBOURS, git)
        installed_doc = keystore.checked_receipt(stage, sha, document, doc_proof, kit, package, driver,
                                                 shell_lock, network, identity)
        keystore.check_history(source, sha, installed_doc, git)
        receipt = {n: selected[n] for n in (["coreutils", "cut"] if cut else ["coreutils"])}
        receipt.update(novaFS=storage, novaSDK=sdk.receipt(kit), novaKernel=kernel.receipt(package),
                       novaDrivers=installed, novaShell=installed_shell, novaNet=installed_net, novaAuth=installed_auth,
                       novaKeyStore=installed_doc, novaOS=sha)
        relative = "components/.novacoreutils.json"
        require(not os.path.lexists(stage / relative), "Unexpected embedded receipt")
        for item in list(stage.iterdir()):
            require(not os.path.lexists(output / item.name), "Occupied assembly entry")
            item.rename(output / item.name)
        validate(output / "components", receipt, cut)
        pending = Path(tmp) / "receipt"
        with pending.open("x") as f:
            json.dump(receipt, f)
        with (output / relative).with_suffix(".sha256").open("xb") as f:
            f.write(receipt_digest(pending.read_bytes()))
        # Exclusive publication on the same filesystem, only after all nine checks.
        os.link(pending, output / relative)
        pending.unlink()
    print(f"NovaOS {sha}  NovaCoreUtils {selected['coreutils']['commit']}  NovaFS {storage['commit']}  NovaSDK {kit['commit']}  NovaKernel {package['commit']}  NovaDrivers {driver['commit']}  NovaShell {shell_lock['commit']}  NovaNet {network['commit']}  NovaAuth {identity['commit']}  NovaKeyStore {document['commit']}  {output}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(required=True, dest="action")
    build = sub.add_parser("assemble", help="Export committed sources to a new build directory")
    build.add_argument("repo", type=Path, help="Local NovaCoreUtils Git repository, bare or ordinary")
    build.add_argument("output", type=Path, help="New directory under OS-build")
    build.add_argument("--novafs-repo", required=True, type=Path, help="Local NovaFS Git repository")
    build.add_argument("--novasdk-repo", required=True, type=Path, help="Local NovaSDK Git repository")
    build.add_argument("--novakernel-repo", required=True, type=Path)
    build.add_argument("--novadrivers-repo", required=True, type=Path)
    build.add_argument("--novashell-repo", required=True, type=Path)
    build.add_argument("--novanet-repo", required=True, type=Path)
    build.add_argument("--novaauth-repo", required=True, type=Path)
    build.add_argument("--novakeystore-repo", required=True, type=Path)
    build.add_argument("--revision", default="HEAD")
    build.add_argument("--with-cut", action="store_true", help="Also export the separate laboratory sources")
    check_parser = sub.add_parser("check", help="Verify prepared sources before compilation")
    check_parser.add_argument("--with-cut", action="store_true")
    direct = sub.add_parser("run", help="Check all inputs, then run a trusted recipe from the assembly root")
    direct.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    require(Path(os.path.abspath(__file__)) == HERE / "novacoreutils.py", "Linked assembly entry point")
    if args.action == "assemble":
        assemble(args.repo, args.output, args.revision, args.with_cut, args.novafs_repo, args.novasdk_repo,
                 args.novakernel_repo, args.novadrivers_repo, args.novashell_repo, args.novanet_repo, args.novaauth_repo,
                 args.novakeystore_repo)
    elif args.action == "run":
        command = args.command
        if command[:1] == ["--"]:
            command = command[1:]
        require(command, "Supply a command after run --")
        verify(HERE)
        offline = dict(ENV, CARGO_NET_OFFLINE="true", RUSTUP_AUTO_INSTALL="0", PYTHONDONTWRITEBYTECODE="1")
        subprocess.run(command, cwd=HERE.parent, env=offline, check=True)
    else:
        verify(HERE, args.with_cut)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
        raise SystemExit(f"NovaOS assembly: {exc}") from exc
