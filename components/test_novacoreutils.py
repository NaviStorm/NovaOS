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
        for dest in (args.repo, nc.HERE, self.base):
            with self.assertRaises(ValueError):
                nc.assemble(args.repo, dest, "HEAD", False)

    def test_parallel_make_gates_every_cargo_entry(self):
        # Isolated Makefile, real ABI checker, sentinel instead of the toolchain.
        osdir = self.base / "novaOS"
        components = self.base / "components"
        osdir.mkdir()
        components.mkdir()
        original = nc.HERE.parent / "novaOS"
        shutil.copyfile(original / "Makefile", osdir / "Makefile")
        (osdir / "scripts").symlink_to(original / "scripts")
        for p in (Path(nc.__file__), nc.LOCK):
            shutil.copyfile(p, components / p.name)
        marker = self.base / "called"
        for name in ("cargo", "rustup"):
            stub = self.base / name
            stub.write_text('#!/bin/sh\necho "$@" >> "$MARKER"\nexit 91\n')
            stub.chmod(0o700)
        env = dict(os.environ, PATH=str(self.base) + os.pathsep + os.environ["PATH"],
                   MARKER=str(marker), MAKEFLAGS="", MAKEFILES="")
        def run(allowed):
            for goal in ("kernel", "materiel-pilote-test", "vtd-edu-test"):
                marker.unlink(missing_ok=True)
                proc = subprocess.run(["make", "-j8", "ARCH=x86_64", goal], cwd=osdir,
                                      env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
                self.assertNotEqual(proc.returncode, 0, proc.stdout)
                self.assertEqual(marker.exists(), allowed, proc.stdout)
                if allowed:
                    self.assertIn("cargo build", marker.read_text())
                else:
                    self.assertIn(b"NovaCoreUtils:", proc.stdout)
        run(False)
        receipt = components / ".novacoreutils.json"
        receipt.write_text(json.dumps({"coreutils": self.pin}))
        run(False)
        nc.export(args.repo, components, "coreutils", self.pin)
        run(True)
        receipt.write_text(json.dumps({"coreutils": dict(self.pin, commit="f" * 40)}))
        run(False)
        receipt.write_text(json.dumps({"coreutils": self.pin}))
        (components / "coreutils/cat.rs").write_text("changed")
        run(False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    parser.add_argument("scratch", type=Path)
    args = parser.parse_args()
    unittest.main(argv=[__file__], verbosity=2)
