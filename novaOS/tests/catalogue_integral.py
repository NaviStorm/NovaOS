"""Semantic and provenance regressions for the expanded corpus, using published observations."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS=Path(__file__).resolve().parents[1]/"scripts/inventaire_externe/integral"
sys.path.insert(0,str(SCRIPTS))
import corpus
import posix_local
from corpus import Module
from history import changes,profiles
from site_data import projected_rows


def named(p,m,e,a,symbol):
    found=[]
    for profile in profiles(p,m,a,e):
        found.extend(r for r in projected_rows(profile) if r[1]==symbol)
    return found


class Integral(unittest.TestCase):
    def test_versions_and_missing_are_distinct(self):
        a=["id.a","f","function","void f()",{}]
        b=["id.a","f","function","int f()",{}]
        old=["id.b","g","constant","",{}]
        self.assertEqual([s[0] for s in changes([a,old],[b])],["changed","not-observed-in-second"])

    def test_khronos_stable_identity_and_gates(self):
        a,b=[named("Khronos","Vulkan",v,"registry","vkCreateInstance") for v in ("1.3.296","1.4.363")]
        self.assertEqual(len(a),1)
        self.assertEqual(a[0][0],b[0][0])
        self.assertIn("VK_ERROR_OUT_OF_HOST_MEMORY",b[0][4]["errors"])
        self.assertTrue(b[0][4]["availability"])

    def test_musl_all_public_headers(self):
        d=json.loads((corpus.OUT/"musl.json").read_text())
        for arch in ("aarch64","x86_64"):
            p=d["header_coverage"][arch]
            self.assertEqual(p["headers"],len(set(p["accepted"])))
            self.assertFalse(p["failed"])
            self.assertTrue(named("musl","unistd.h","1.2.5",arch,"read"))

    def test_microsoft_attributes_and_fields(self):
        p="Microsoft"
        name="Windows.Win32.System.Threading"
        r=named(p,name,"71.0.45-preview","metadata","Apis.GetCurrentProcessId")[0]
        self.assertIn("u32",r[3])
        self.assertTrue(r[4]["documentation"].startswith("https://learn.microsoft.com/"))
        self.assertTrue(r[4]["platform_requirements"])
        m=profiles(p,"Windows.Foundation","metadata","windows-rs 0.58.0")
        ks={r[2] for group in m for r in projected_rows(group)}
        self.assertTrue({"property","event","method","interface"}<=ks)

    def test_qt_gtk_and_server_public_contracts(self):
        self.assertTrue(named("Qt QML","QtQuick","6.12.0","QML tooling","Item.width"))
        self.assertTrue(named("Qt meta-object","QtWidgets","6.12.0","arm64","QAbstractButton::text"))
        self.assertTrue(named("GObject Introspection","Gtk","4.0","aarch64-linux-gnu","Button.clicked"))
        rs=named("SQLite","libsqlite3-dev","3.46.1-7+deb13u2","x86_64-linux-gnu","sqlite3_libversion_number")
        self.assertEqual({r[2] for r in rs},{"c.func","c.macro"})
        self.assertTrue(any("int" in r[3] for r in rs if r[2]=="c.func"))

    def test_clang_overloads_and_apple_stable_id(self):
        sdk="Apple macOS"
        editions=("14.5","27.2")
        ids=[]
        for edition in editions:
            r=named(sdk,"Foundation",edition,"arm64","URL")
            self.assertTrue(r)
            ids.append({x[0] for x in r})
        self.assertTrue(ids[0]&ids[1])

    def test_optional_posix_tree_and_missing_targets(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get("NOVAOS_TMPDIR")) as tmp:
            root=Path(tmp)
            for d in ("idx","utilities"): (root/d).mkdir()
            (root/"idx/utilities.html").write_text('<a href="../utilities/a.html">a</a><a href="../utilities/b.html">b</a><a href="https://example.org/private.html">other</a>')
            (root/"utilities/a.html").write_text("synthetic")
            with patch.object(corpus,"OUT",root/"result"):
                posix_local.run(root)
                d=json.loads((corpus.OUT/"posix-issue8-local.json").read_text())
                self.assertEqual((d["modules"][0]["expected"],d["modules"][0]["unique"]),(2,1))
                self.assertEqual(d["failures"]["headers"],"missing-official-index")

    def test_edition_history_survives_updates(self):
        def edition(v):
            return Module("SDK",v,"Public","arm64","https://example.org","00"*32).finish(0)
        with tempfile.TemporaryDirectory(dir=os.environ.get("NOVAOS_TMPDIR")) as tmp, patch.object(corpus,"OUT",Path(tmp)):
            corpus.manifest("sdk",[edition("1")])
            original=(Path(tmp)/"sdk.json").read_bytes()
            corpus.manifest("sdk",[edition("2"),edition("3")])
            archived=list(Path(tmp).glob("sdk-history-*.json"))
            self.assertEqual([p.read_bytes() for p in archived],[original])
            current=(Path(tmp)/"sdk.json").read_bytes()
            with self.assertRaisesRegex(ValueError,"partial replacement"):
                corpus.manifest("sdk",[edition("3")])
            with self.assertRaisesRegex(ValueError,"already archived"):
                corpus.manifest("sdk",[edition("1")])
            self.assertEqual((Path(tmp)/"sdk.json").read_bytes(),current)

    def test_reject_partial_and_conflicting_publications(self):
        m=Module("x","1","mod","arch","https://example.org","00"*32)
        m.add("id","f","function","int f()")
        with self.assertRaises(ValueError):
            m.add("id","f","function","int f(int)")
        with self.assertRaises(ValueError):
            m.finish(2)


if __name__=="__main__":
    unittest.main()
