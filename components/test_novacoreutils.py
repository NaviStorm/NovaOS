# SPDX-License-Identifier: MIT
"""Offline checks. Pass the local Foundation Git repository and a scratch parent."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import re
import unittest

import novacoreutils as nc
import novafs_source as fs
import novasdk_source as sdk


class LockTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=args.scratch)
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.pin = nc.pins()["coreutils"]

    def test_offline_objects_including_separate_cut(self):
        for name, pin in nc.pins().items():
            nc.export(args.repo, self.base, name, pin)
            nc.check(self.base / name, pin)
            with self.assertRaises(ValueError):
                nc.export(args.repo, self.base, name, pin)

    def test_modified_missing_extra_and_link(self):
        nc.export(args.repo, self.base, "coreutils", self.pin)
        root = self.base / "coreutils"
        path = root / "cat.rs"
        original = path.read_bytes()
        extra = root / "unexpected.rs"
        extra.write_bytes(original)
        with self.assertRaises(ValueError):
            nc.check(root, self.pin)
        extra.unlink()
        path.write_bytes(original + b" ")
        with self.assertRaises(ValueError):
            nc.check(root, self.pin)
        path.unlink()
        with self.assertRaises(ValueError):
            nc.check(root, self.pin)
        other = self.base / "other"
        other.write_bytes(original)
        path.symlink_to(other)
        with self.assertRaises(ValueError):
            nc.check(root, self.pin)

    def test_wrong_commit_tree_or_digest_leaves_no_output(self):
        for key, value in (("commit", "0" * 40),
                           ("tree", "0" * 40), ("sha256", "0" * 64)):
            with self.subTest(key=key), self.assertRaises((ValueError, subprocess.CalledProcessError)):
                nc.export(args.repo, self.base, "coreutils", dict(self.pin, **{key: value}))
            self.assertFalse((self.base / "coreutils").exists())

    def test_no_checkout_overwrite(self):
        for dest in (args.repo, args.novafs, nc.HERE, self.base):
            with self.assertRaises(ValueError):
                nc.assemble(args.repo, dest, "HEAD", False, args.novafs, args.novasdk, args.novakernel, args.novadrivers, args.novashell, args.novanet, args.novaauth, args.novakeystore)

    def test_storage_commit_tree_and_digest(self):
        for key, value in (("commit", "0" * 40), ("tree", "0" * 40),
                           ("sha256", "0" * 64), ("files", 1)):
            with self.subTest(key=key), self.assertRaises((ValueError, subprocess.CalledProcessError)):
                fs.export(args.novafs, self.base, dict(fs.pin(), **{key: value}), nc.git)
            self.assertFalse((self.base / "novaFS").exists())
        with self.assertRaises(subprocess.CalledProcessError):
            fs.export(self.base / "absent", self.base, fs.pin(), nc.git)
        fs.export(args.novafs, self.base, fs.pin(), nc.git)
        with self.assertRaises(ValueError):
            fs.export(args.novafs, self.base, fs.pin(), nc.git)

    def test_storage_modes_config_and_outputs(self):
        pin = fs.pin()
        fs.export(args.novafs, self.base, pin, nc.git)
        root = self.base / "novaFS"
        def refuse():
            with self.assertRaises(ValueError):
                fs.check(root, pin, built=True)
        exe = root / "lab/run"
        mode = exe.stat().st_mode
        exe.chmod(0o600)
        refuse()
        exe.chmod(mode)
        extra = root / ".cargo/extra.toml"
        extra.touch()
        refuse()
        extra.unlink()
        config = root / ".cargo/config.toml"
        saved = self.base / "saved"
        config.rename(saved)
        refuse()
        config.symlink_to(saved)
        refuse()
        config.unlink()
        saved.rename(config)
        target = root / "target"
        target.symlink_to(self.base)
        refuse()
        target.unlink()
        target.mkdir()
        with self.assertRaises(ValueError):
            fs.check(root, pin)
        fs.check(root, pin, built=True)

    def test_sdk_locked_objects_and_no_fallback(self):
        lock = sdk.pin()
        missing = self.base / "missing"
        output = self.base / "assembly"
        with self.assertRaises(FileNotFoundError):
            nc.assemble(args.repo, output, "HEAD", False, args.novafs, missing, args.novakernel, args.novadrivers, args.novashell, args.novanet, args.novaauth, args.novakeystore)
        self.assertFalse(output.exists())
        empty = self.base / "empty.git"
        subprocess.run(["git", "init", "-q", "--bare", empty], check=True)
        with self.assertRaises(subprocess.CalledProcessError):
            sdk.export(empty, self.base, lock, nc.git)
        for key in ("commit", "tree", "projection", "projection_tree", "source"):
            wrong = dict(lock)
            wrong[key] = lock["projection"] if key == "commit" else "0" * 40
            with self.subTest(key=key), self.assertRaises((ValueError, subprocess.CalledProcessError)):
                sdk.export(args.novasdk, self.base, wrong, nc.git)
        # A dirty checkout must not influence the locked Git export.
        clone = self.base / "clone"
        subprocess.run(["git", "clone", "--quiet", "--no-local", "--no-tags", "--no-checkout",
                        str(args.novasdk.resolve()), clone], check=True,
                       env=dict(nc.ENV, GIT_ALLOW_PROTOCOL="file"))
        nc.git(clone, "checkout", "--quiet", "--detach", lock["commit"])
        gate = "novaOS/user/gate.rs"
        (clone / gate).write_bytes(b"not an SDK")
        sdk.export(clone, self.base, lock, nc.git)
        self.assertEqual((self.base / gate).read_bytes(),
                         nc.git(clone, "cat-file", "blob", lock["files"][gate]["blob"]))
        with self.assertRaises((OSError, ValueError)):
            sdk.export(clone, self.base, lock, nc.git)

    def test_sdk_occupied_and_symlink(self):
        output = self.base / "occupied"
        output.mkdir()
        (output / "keep").write_text("unchanged")
        link = self.base / "link"
        link.symlink_to(output)
        for p in (link, output):
            with self.assertRaises(ValueError):
                nc.assemble(args.repo, p, "HEAD", False, args.novafs, args.novasdk, args.novakernel, args.novadrivers, args.novashell, args.novanet, args.novaauth, args.novakeystore)
        self.assertEqual((output / "keep").read_text(), "unchanged")
        (self.base / "novaOS").symlink_to(output)
        with self.assertRaises(ValueError):
            sdk.export(args.novasdk, self.base, sdk.pin(), nc.git)
        self.assertEqual(list(output.iterdir()), [output / "keep"])

    def test_parallel_make_gates_sdk_consumers(self):
        # Isolated Makefile, real ABI checker, sentinel instead of the toolchain.
        osdir = self.base / "novaOS"
        components = self.base / "components"
        osdir.mkdir()
        components.mkdir()
        original = nc.HERE.parent / "novaOS"
        shutil.copyfile(original / "Makefile", osdir / "Makefile")
        sdk.export(args.novasdk, self.base, sdk.pin(), nc.git)
        shutil.copyfile(original / "scripts/target.sh", osdir / "scripts/target.sh")
        package = nc.kernel.pin()
        for name in package["notices"]:
            dest = self.base / name
            if not dest.exists():
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(nc.HERE.parent / name, dest)
        nc.kernel.export(args.novakernel, self.base, package, nc.git)
        network = nc.net.pin()
        revision = nc.git(nc.HERE.parent, "rev-parse", "HEAD").decode().strip()
        for name in nc.net.INTEGRATOR | nc.auth.neighbours(nc.auth.pin()) | nc.keystore.NEIGHBOURS:
            dest = self.base / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            spec = nc.git(nc.HERE.parent, "ls-tree", revision, "--", name).split()
            dest.write_bytes(nc.git(nc.HERE.parent, "cat-file", "blob", spec[2].decode()))
            dest.chmod(int(spec[0], 8) & 0o777)
        document = nc.keystore.pin()
        nc.keystore.export(args.novakeystore, self.base, document, nc.git)
        nc.net.export(args.novanet, self.base, network, nc.git)
        identity = nc.auth.pin()
        nc.auth.export(args.novaauth, self.base, identity, nc.git)
        shell = nc.shell.pin()
        shutil.copyfile(nc.HERE / "LICENSE", components / "LICENSE")
        for name in nc.shell.MIXED:
            dest = self.base / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            self.assertFalse(dest.exists())
            shutil.copyfile(nc.HERE.parent / name, dest)
        nc.shell.export(args.novashell, self.base, shell, nc.git)
        driver = nc.drivers.pin()
        nc.drivers.export(args.novadrivers, self.base, driver, nc.git)
        # Resolve the original generator's cross-references in this isolated
        # fixture. Never fill a missing provider input from the checkout.
        imported = sdk.pin()["files"].keys() | package["files"].keys() | driver["files"].keys() | shell["files"].keys() | network["files"].keys() | identity["files"].keys() | document["files"].keys()
        for table in ("abi/syscalls.toml", "abi/services.toml", "scripts/generate_abi.py"):
            text = (osdir / table).read_text()
            for name in re.findall(r"[a-zA-Z0-9_./-]+[.](?:rs|md)\b", text):
                target = (osdir / name).resolve()
                self.assertTrue(target.is_relative_to(self.base))
                if target.relative_to(self.base).as_posix() in imported:
                    self.assertTrue(target.is_file(), f"Missing imported input: {target}")
                    continue
                if not target.exists() and (original / name).is_file():
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(original / name, target)
        for p in (Path(nc.__file__), nc.LOCK, Path(fs.__file__), fs.LOCK, Path(sdk.__file__), sdk.LOCK,
                  Path(nc.kernel.__file__), nc.kernel.LOCK, Path(nc.projection.__file__),
                  Path(nc.drivers.__file__), nc.drivers.LOCK, Path(nc.shell.__file__), nc.shell.LOCK,
                  Path(nc.keystore.__file__), nc.keystore.LOCK,
                  Path(nc.auth.__file__), nc.auth.LOCK, Path(nc.net.__file__), nc.net.LOCK, Path(nc.integrator_source.__file__)):
            shutil.copyfile(p, components / p.name)
        # Stop at the boundary of the threads harness. No VM or real toolchain.
        (osdir / "tests").mkdir(exist_ok=True)
        (osdir / "tests/threads.py").write_text(
            'import subprocess\nsubprocess.run(["cargo", "build"], check=True)\n')
        (osdir / "tests/materiel_modeles.py").write_text(
            'import subprocess\nsubprocess.run(["rustup", "run", "stable", "rustc"], check=True)\n')
        marker = self.base / "called"
        for name in ("cargo", "rustup"):
            stub = self.base / name
            stub.write_text('#!/bin/sh\necho "$CARGO_NET_OFFLINE $@" >> "$MARKER"\nexit 91\n')
            stub.chmod(0o700)
        env = dict(os.environ, PATH=str(self.base) + os.pathsep + os.environ["PATH"],
                   MARKER=str(marker), MAKEFLAGS="", MAKEFILES="", CARGO_NET_OFFLINE="false")
        def run(allowed):
            cargo = ("kernel", "materiel-pilote-test", "vtd-edu-test", "cli-image", "threads-test")
            models = ("mount-progress-test", "instances-modele-test", "vi-memoire-test", "materiel-modeles-test")
            for goal in cargo + models:
                marker.unlink(missing_ok=True)
                proc = subprocess.run(["make", "-j8", "ARCH=x86_64", "CARGO_NET_OFFLINE=false", goal], cwd=osdir,
                                      env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
                self.assertNotEqual(proc.returncode, 0, proc.stdout)
                self.assertEqual(marker.exists(), allowed, proc.stdout)
                if allowed:
                    calls = marker.read_text().splitlines()
                    self.assertTrue(all(c.startswith("true ") for c in calls), calls)
                    self.assertIn("build" if goal in cargo else "rustc", marker.read_text())
                else:
                    self.assertIn(b"NovaOS assembly:", proc.stdout)
        run(False)
        receipt = components / ".novacoreutils.json"
        receipt.write_text(json.dumps({"coreutils": self.pin}))
        run(False)
        nc.export(args.repo, components, "coreutils", self.pin)
        run(False)
        good = {"novaOS": nc.git(nc.HERE.parent, "rev-parse", "HEAD").decode().strip(),
                "coreutils": self.pin, "novaFS": fs.pin()}
        receipt.write_text(json.dumps(good))
        run(False)
        fs.export(args.novafs, self.base, fs.pin(), nc.git)
        run(False)  # No SDK receipt, even with correct historic bytes.
        good["novaSDK"] = sdk.receipt(sdk.pin())
        receipt.write_text(json.dumps(good))
        run(False)
        good["novaKernel"] = nc.kernel.receipt(package)
        receipt.write_text(json.dumps(good))
        run(False)  # Four valid suppliers cannot stand in for the fifth.
        good["novaDrivers"] = nc.drivers.checked_receipt(self.base, driver)
        receipt.write_text(json.dumps(good))
        checksum = receipt.with_suffix(".sha256")
        checksum.write_bytes(nc.receipt_digest(receipt.read_bytes()))
        run(False)  # Five suppliers and a correct local digest still lack NovaShell.
        checksum.unlink()
        good["novaShell"] = nc.shell.checked_receipt(self.base, shell)
        receipt.write_text(json.dumps(good))
        checksum.write_bytes(nc.receipt_digest(receipt.read_bytes()))
        run(False)  # Six complete providers cannot stand in for NovaNet.
        checksum.unlink()
        good["novaNet"] = nc.net.checked_receipt(self.base, revision, network, sdk.pin(), package, driver, shell)
        nc.net.check_history(nc.HERE.parent, revision, good["novaNet"], nc.git)
        receipt.write_text(json.dumps(good))
        checksum.write_bytes(nc.receipt_digest(receipt.read_bytes()))
        run(False)  # Seven providers and a valid checksum still lack NovaAuth.
        checksum.unlink()
        proof = nc.auth.history_proof(nc.HERE.parent, revision, identity, nc.git)
        good["novaAuth"] = nc.auth.checked_receipt(self.base, revision, identity, proof, sdk.pin(), package,
                                                  driver, shell, network)
        nc.auth.check_history(nc.HERE.parent, revision, identity, good["novaAuth"], nc.git)
        receipt.write_text(json.dumps(good))
        checksum.write_bytes(nc.receipt_digest(receipt.read_bytes()))
        run(False)  # Eight providers still lack the documentary projection.
        checksum.unlink()
        proof = nc.projection.history_proof(nc.HERE.parent, revision, nc.keystore.NEIGHBOURS, nc.git)
        good["novaKeyStore"] = nc.keystore.checked_receipt(self.base, revision, document, proof, sdk.pin(),
                                                          package, driver, shell, network, identity)
        receipt.write_text(json.dumps(good))
        # A partial publication and invalid JSON provenance must stop parallel Make.
        run(False)
        valid = receipt.read_bytes()
        for invalid in (
            json.dumps({k: v for k, v in good.items() if k != "novaOS"}).encode(),
            json.dumps(dict(good, novaOS="invalid")).encode(),
            json.dumps(dict(good, novaOS="0" * 40)).encode(),
            json.dumps(dict(good, unexpected=True)).encode(),
            b'{"novaOS":"other",' + valid[1:],
        ):
            receipt.write_bytes(invalid)
            checksum.write_bytes(nc.receipt_digest(invalid))
            run(False)
        checksum.write_bytes(nc.receipt_digest(valid))
        receipt.write_text(json.dumps(dict(good, novaOS="1" * 40)))
        run(False)
        receipt.write_bytes(valid)
        saved_checksum = self.base / "saved-checksum"
        checksum.rename(saved_checksum)
        checksum.symlink_to(saved_checksum)
        run(False)
        checksum.unlink()
        saved_checksum.rename(checksum)
        run(True)
        receipt.write_text(json.dumps(dict(good, novaSDK=dict(good["novaSDK"], commit="0" * 40))))
        run(False)
        receipt.write_text(json.dumps(good))
        gate = osdir / "user/gate.rs"
        saved = self.base / "saved-gate"
        gate.rename(saved)
        run(False)
        gate.symlink_to(saved)
        run(False)
        gate.unlink()
        os.link(saved, gate)
        run(False)
        gate.unlink()
        saved.rename(gate)
        mode = gate.stat().st_mode
        gate.chmod(0o755)
        run(False)
        gate.chmod(mode)
        data = gate.read_bytes()
        gate.write_bytes(bytes([data[0] ^ 1]) + data[1:])
        run(False)
        gate.write_bytes(data)
        extra = osdir / "libs/nova-system/build.rs"
        extra.touch()
        run(False)
        extra.unlink()
        run(True)
        receipt.write_text(json.dumps(dict(good, novaFS=dict(fs.pin(), commit="f" * 40))))
        run(False)
        receipt.write_text(json.dumps(good))
        lock = self.base / "novaFS/Cargo.lock"
        data = lock.read_bytes()
        lock.write_bytes(data + b"\n")
        run(False)
        lock.write_bytes(data)
        receipt.write_text(json.dumps(dict(good, coreutils=dict(self.pin, commit="f" * 40))))
        run(False)
        receipt.write_text(json.dumps(good))
        (components / "coreutils/cat.rs").write_text("changed")
        run(False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    parser.add_argument("scratch", type=Path)
    parser.add_argument("--novafs", required=True, type=Path)
    parser.add_argument("--novasdk", required=True, type=Path)
    parser.add_argument("--novakernel", required=True, type=Path)
    parser.add_argument("--novadrivers", required=True, type=Path)
    parser.add_argument("--novashell", required=True, type=Path)
    parser.add_argument("--novanet", required=True, type=Path)
    parser.add_argument("--novaauth", required=True, type=Path)
    parser.add_argument("--novakeystore", required=True, type=Path)
    args = parser.parse_args()
    unittest.main(argv=[__file__], verbosity=2)
