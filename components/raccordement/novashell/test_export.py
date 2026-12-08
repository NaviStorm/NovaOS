#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Regression tests for the retained-object exporter. Only disposable local Git objects."""
import argparse
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import novacoreutils as nc


class Export(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.repo = self.root / "repo"
        nc.git(self.root, "init", "-q", "--template=", self.repo)
        nc.git(self.repo, "config", "core.autocrlf", "false")
        self.raw = bytes(range(256)) + b"\r\n$Format:%H$"
        self.files = {"bin/data.sig": ("100644", self.blob(self.raw)),
                      "executable": ("100755", self.blob(b"#!/bin/sh\n"))}
        # Deliberately conflicting checkout attributes must not override the retained index.
        (self.repo / ".gitattributes").write_text("* export-ignore\n")

    def blob(self, data):
        return sp.check_output(["git", "-C", self.repo, "hash-object", "-w", "--stdin"],
                               input=data, env=nc.ENV).decode().strip()

    def attr(self, data, name=".gitattributes"):
        self.files[name] = ("100644", self.blob(data))
        with tempfile.TemporaryDirectory(dir=self.root) as scratch_index:
            nc.integrator_source.attributes(self.repo, Path(scratch_index), self.files, nc.ENV)

    def test_binary_and_modes(self):
        self.attr(b"*.sig binary\n")
        out = self.root / "out"
        out.mkdir()
        nc.integrator_source.export_retained(self.repo, out, self.files, nc.ENV)
        self.assertEqual((out / "bin/data.sig").read_bytes(), self.raw)
        self.assertEqual((out / "bin/data.sig").stat().st_mode & 0o111, 0)
        self.assertEqual((out / "executable").stat().st_mode & 0o111, 0o111)
        self.assertFalse((self.repo / ".git/index").exists())

    def test_conversions(self):
        for attr in ("export-ignore", "export-subst", "text", "ident", "filter=lfs",
                     "working-tree-encoding=UTF-16", "eol=crlf", "crlf"):
            with self.subTest(attr=attr), self.assertRaisesRegex(ValueError, "archive conversion"):
                self.attr(("* " + attr + "\n").encode())
        with self.assertRaisesRegex(ValueError, "archive conversion"):
            self.attr(b"bin export-ignore\n")
        self.files.pop(".gitattributes")
        with self.assertRaisesRegex(ValueError, "archive conversion"):
            self.attr(b"data.sig export-subst\n", "bin/.gitattributes")

    def test_local_attributes(self):
        directory = self.repo / ".git/info"
        directory.mkdir(exist_ok=True)
        (directory / "attributes").write_text("bin/data.sig export-ignore\n")
        with self.assertRaisesRegex(ValueError, "archive conversion"):
            self.attr(b"")

    def test_path_and_type(self):
        for name, mode in (("../escape", "100644 blob"), ("components/SHELL/main.rs", "100644 blob"),
                           ("link", "120000 blob"), ("sub", "160000 commit")):
            with self.subTest(name=name), self.assertRaises(ValueError):
                nc.integrator_source.retained_paths((mode + " " + "1"*40 + "\t" + name + "\0").encode(),
                                                   {"components/shell/main.rs"})

    def test_false_blob(self):
        oid = self.files["bin/data.sig"][1]
        loose = self.repo / ".git/objects" / oid[:2] / oid[2:]
        other = self.blob(b"wrong")
        loose.chmod(0o600)
        loose.write_bytes((self.repo / ".git/objects" / other[:2] / other[2:]).read_bytes())
        out = self.root / "out"
        out.mkdir()
        with self.assertRaises(ValueError):
            nc.integrator_source.export_retained(self.repo, out, self.files, nc.ENV)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("scratch", type=Path)
    scratch = cli.parse_args().scratch.resolve(strict=True)
    unittest.main(argv=[__file__], verbosity=2)
