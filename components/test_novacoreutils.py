# SPDX-License-Identifier: MIT
"""Offline checks. Pass the local Foundation Git repository and a scratch parent."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

import novacoreutils as nc
import novafs_source as fs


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
                nc.assemble(args.repo, dest, "HEAD", False, args.novafs)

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

    def test_parallel_make_gates_every_cargo_entry(self):
        # Isolated Makefile, real ABI checker, sentinel instead of the toolchain.
        osdir = self.base / "novaOS"
        components = self.base / "components"
        osdir.mkdir()
        components.mkdir()
        original = nc.HERE.parent / "novaOS"
        shutil.copyfile(original / "Makefile", osdir / "Makefile")
        (osdir / "scripts").symlink_to(original / "scripts")
        for p in (Path(nc.__file__), nc.LOCK, Path(fs.__file__), fs.LOCK):
            shutil.copyfile(p, components / p.name)
        # Stop at the boundary of the threads harness. No VM or real toolchain.
        (osdir / "tests").mkdir()
        (osdir / "tests/threads.py").write_text(
            'import subprocess\nsubprocess.run(["cargo", "build"], check=True)\n')
        marker = self.base / "called"
        for name in ("cargo", "rustup"):
            stub = self.base / name
            stub.write_text('#!/bin/sh\necho "$CARGO_NET_OFFLINE $@" >> "$MARKER"\nexit 91\n')
            stub.chmod(0o700)
        env = dict(os.environ, PATH=str(self.base) + os.pathsep + os.environ["PATH"],
                   MARKER=str(marker), MAKEFLAGS="", MAKEFILES="", CARGO_NET_OFFLINE="false")
        def run(allowed):
            for goal in ("kernel", "materiel-pilote-test", "vtd-edu-test", "cli-image", "threads-test"):
                marker.unlink(missing_ok=True)
                proc = subprocess.run(["make", "-j8", "ARCH=x86_64", "CARGO_NET_OFFLINE=false", goal], cwd=osdir,
                                      env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
                self.assertNotEqual(proc.returncode, 0, proc.stdout)
                self.assertEqual(marker.exists(), allowed, proc.stdout)
                if allowed:
                    calls = marker.read_text().splitlines()
                    self.assertTrue(all(c.startswith("true ") for c in calls), calls)
                    self.assertIn("build", marker.read_text())
                else:
                    self.assertIn(b"NovaOS assembly:", proc.stdout)
        run(False)
        receipt = components / ".novacoreutils.json"
        receipt.write_text(json.dumps({"coreutils": self.pin}))
        run(False)
        nc.export(args.repo, components, "coreutils", self.pin)
        run(False)
        good = {"coreutils": self.pin, "novaFS": fs.pin()}
        receipt.write_text(json.dumps(good))
        run(False)
        fs.export(args.novafs, self.base, fs.pin(), nc.git)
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
    args = parser.parse_args()
    unittest.main(argv=[__file__], verbosity=2)
