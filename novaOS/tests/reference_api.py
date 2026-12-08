"""Qualifie les fichiers distribués avec un lecteur indépendant du générateur."""
import hashlib
import json
import re
import sys
import unittest
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import unquote, urlsplit

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1] / "scripts/inventaire_externe"))
from historique import NETWORK_EDITIONS, records
from natif import REVISIONS
from reference_api import LANGS, OUT, outputs, page_name
from reference_model import catalogue, order, registry_links, resolve_links


def js_data(path):
    source = path.read_text()
    return json.loads(source.split("=",1)[1].removesuffix(";\n"))


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.targets = []

    def handle_starttag(self, tag, attrs):
        for key,value in attrs:
            if key in ("src","href"):
                self.targets.append((tag,key,value))


class NativeEditionOrder(unittest.TestCase):
    snapshots = ("0.21.0-phase4", "0.24.0-tickets", "abi-v1-erratum", "audit-cc4f800")
    network = ("v0.25.0-udp-lab", "v0.25.0-tcp-lab", "v0.25.0-config-lab", "v0.25.0-auto-lab")

    @staticmethod
    def row(edition, module="", arch="", provider="novaos"):
        return dict(provider=provider, edition=edition, module=module, architecture=arch)

    def test_native_history_includes_lab_without_git_snapshots(self):
        self.assertEqual(tuple(REVISIONS), self.snapshots)
        self.assertEqual(tuple(NETWORK_EDITIONS), self.network)
        editions = self.snapshots + self.network
        rows = [self.row(e) for e in reversed(editions)]
        self.assertEqual([r["edition"] for r in sorted(rows, key=order)], list(editions))

    def test_unknown_native_edition_is_rejected(self):
        with self.assertRaises(ValueError):
            order(self.row("unlisted"))

    def test_secondary_keys_and_external_versions(self):
        rows = [self.row(self.network[0], m, a) for m, a in
                (("a", "arm"), ("a", "x86"), ("b", "arm"))]
        self.assertEqual(sorted(reversed(rows), key=order), rows)
        self.assertLess(order(self.row("9", provider="node")), order(self.row("10", provider="node")))

    def test_native_observations_survive_rendering_in_historical_order(self):
        editions = self.snapshots + self.network
        source = [r for r in records() if r["provider"] == "novaos"]
        self.assertEqual({r["edition"] for r in source}, set(editions))
        expected = Counter((r["id"], r["edition"], r["module"], r["architecture"]) for r in source)
        actual = Counter()
        for ident, card in catalogue().items():
            native = [r for r in card["rows"] if r["edition"] in editions]
            ranks = [editions.index(r["edition"]) for r in native]
            self.assertEqual(ranks, sorted(ranks, reverse=True), ident)
            actual.update((ident, r["edition"], r["module"], r.get("architecture", "")) for r in native)
        self.assertEqual(actual, expected)


class RegistryReferences(unittest.TestCase):
    def test_internal_registry_and_mixed_references(self):
        row = dict(edition="v0.25.0-tcp-lab", native_ids="nova.card nova.network.tcp-accept",
                   replacement="nova.card")
        pins = {"nova.network.tcp-accept": "registry"}
        resolve_links(row, {"nova.card"}, pins)
        self.assertEqual(row["registry_links"], pins)
        self.assertEqual(row["native_ids"], "nova.card nova.network.tcp-accept")
        for change, cards in [
            ({}, set()),  # broken internal link
            ({"native_ids": "nova.missing"}, {"nova.card"}),
            ({"replacement": "nova.network.tcp-accept"}, {"nova.card"}),
            ({"edition": "audit-cc4f800"}, {"nova.card"}),
            ({}, {"nova.card", "nova.network.tcp-accept"}),
        ]:
            with self.subTest(change=change, cards=cards), self.assertRaises(ValueError):
                resolve_links(dict(row, **change), cards, pins)

    def test_registry_pin_requires_unique_unchanged_line(self):
        line = b"network.example,lab\n"
        pin = dict(id="network.example", line="2", sha256=hashlib.sha256(line).hexdigest())
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "registry.csv"
            path.write_bytes(b"id,status\n" + line)
            self.assertTrue(registry_links(path, [pin])["nova.network.example"].endswith("#L2"))
            with self.assertRaises(ValueError):
                registry_links(path, [pin, pin])
            for body in (b"", line * 2, line.replace(b"lab", b"proposed"), b"other,lab\n" + line):
                path.write_bytes(b"id,status\n" + body)
                with self.assertRaises(ValueError):
                    registry_links(path, [pin])


class Reference(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = list(records())
        cls.index = js_data(OUT / "data/index.js")
        cls.cards = {}
        for path in sorted((OUT / "data").glob("??.js")):
            part = js_data(path)
            if part.keys() & cls.cards.keys():
                raise AssertionError("identifiant dupliqué entre fascicules")
            cls.cards.update(part)

    def test_identifiers_and_every_edition(self):
        expected = Counter((r["id"],r["edition_axis"],r["edition"],r["module"],r["architecture"]) for r in self.raw)
        observed = Counter((ident,r["edition_axis"],r["edition"],r["module"],r.get("architecture",""))
                           for ident,c in self.cards.items() for r in c["rows"])
        self.assertEqual(expected,observed)
        entries = self.index["entries"]
        self.assertEqual(Counter(e[0] for e in entries), Counter(self.cards.keys()))
        for ident,name,bucket,profiles in entries:
            c = self.cards[ident]
            self.assertEqual(bucket,hashlib.sha256(ident.encode()).hexdigest()[:2])
            self.assertEqual(name,c["name"])
            self.assertEqual(len(profiles),len(c["rows"]))
            for idx,row in zip(profiles,c["rows"],strict=True):
                self.assertEqual(self.index["profiles"][idx],
                                 [row["platform"],row["component"],row["module"],row["domain"],row["edition_axis"]+" · "+row["edition"],row.get("architecture","")])

    def test_all_native_manual_entries_and_anchors(self):
        ids = {r["id"] for r in self.raw if r["provider"] in ("novaos","nova-sdk")}
        expected = {"ref-"+hashlib.sha256(i.encode()).hexdigest()[:20] for i in ids}
        for lang in LANGS:
            md = (OUT/f"manuel.{lang}.md").read_text()
            anchors = re.findall(r'<a id="([^"]+)"></a>',md)
            self.assertEqual(Counter(anchors),Counter(expected))
            self.assertEqual(set(re.findall(r"\]\(#(ref-[a-f0-9]+)\)",md)),expected)
            self.assertIn("fn current_process_id()",md)

    def test_local_resources_and_cross_references(self):
        for page in OUT.glob("*.html"):
            parser = Links()
            parser.feed(page.read_text())
            for tag,key,target in parser.targets:
                url = urlsplit(target)
                if url.scheme:
                    self.assertEqual((tag,key,url.scheme),("a","href","https"))
                elif url.path:
                    local = (page.parent/unquote(url.path)).resolve()
                    self.assertTrue(local.is_relative_to(OUT) and local.is_file(),str(local))
        for card in self.cards.values():
            for row in card["rows"]:
                self.assertEqual(urlsplit(row["reference"]).scheme,"https")
                self.assertTrue(row["evidence"])
                if "example_source" in row:
                    self.assertTrue((OUT/row["example_source"]).is_file())
                for k in ("native_ids","replacement"):
                    for link in row.get(k,"").split():
                        if k == "native_ids" and link in row.get("registry_links", {}):
                            self.assertNotIn(link, self.cards)
                        else:
                            self.assertIn(link,self.cards)

    def test_registry_only_provenance_and_manual_links(self):
        expected = {(r["id"], r["edition"]): ["nova." + i for i in r["native_ids"].split()]
                    for r in self.raw if r["edition"] in NETWORK_EDITIONS}
        register = (OUT.parent / "registre.csv").read_text().splitlines()
        base = ("https://github.com/NaviStorm/NovaOS/blob/"
                "accf28479ba381577ac6ab9e572b28e95fdbc26c/novaOS/docs/api-publiques/registre.csv#L")
        targets = Counter()
        for ident, card in self.cards.items():
            for row in card["rows"]:
                links = row.get("registry_links", {})
                if not links:
                    continue
                ids = expected.pop((ident, row["edition"]))
                self.assertEqual(row["native_ids"].split(), ids)
                self.assertEqual(set(links), set(ids) - self.cards.keys())
                for key, href in links.items():
                    self.assertTrue(href.startswith(base))
                    line = int(href.removeprefix(base))
                    self.assertGreater(line, 0)
                    self.assertEqual("nova." + register[line - 1].split(",", 1)[0], key)
                    targets[key, href] += 1
        self.assertFalse(expected)
        self.assertEqual((len(targets), sum(targets.values())), (44, 130))
        for lang in LANGS:
            text = (OUT / f"manuel.{lang}.md").read_text()
            label = js_data(OUT / f"data/ui.{lang}.js")["labels"]["registry_only"]
            for (key, href), count in targets.items():
                self.assertEqual(text.count(f"[{key}]({href}) ({label})"), count)

    def test_combined_homepages_and_bookmarks(self):
        assets = HERE.parents[1] / "scripts/inventaire_externe/integral"
        sys.path.insert(0,str(assets))
        import importlib.util
        spec=importlib.util.spec_from_file_location("nova_site",assets/"site.py")
        module=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        homepage=module.homepage
        meta=js_data(OUT/"integral/meta.js")
        observed=meta["observations"]+sum(len(e[3]) for e in self.index["entries"])
        self.assertEqual(meta["totalObservations"],observed)
        for lang in LANGS:
            home=(OUT/page_name(lang)).read_bytes()
            self.assertEqual(home,(OUT/f"catalogue.{lang}.html").read_bytes())
            self.assertEqual(home,homepage(lang,meta["total"],observed))
            sep=" " if lang=="fr" else ","
            text=home.decode()
            for n in [meta["total"],observed]:
                self.assertIn(f"{n:,}".replace(",",sep),text)
            self.assertEqual(text.count("<form "),1)
            self.assertIn("integral/meta.js",text)
            self.assertNotIn("location.replace",text)
            self.assertIn(f"{12345:,}".replace(",",sep),homepage(lang,12345,67890).decode())

    def test_language_parity(self):
        fr,en = [js_data(OUT/f"data/ui.{lang}.js") for lang in LANGS]
        self.assertEqual(fr["labels"].keys(),en["labels"].keys())
        self.assertEqual(fr["groups"],en["groups"])
        self.assertTrue(all(k in fr["labels"] for group in fr["groups"].values() for k in group))
        for card in self.cards.values():
            for row in card["rows"]:
                for value in row.values():
                    if isinstance(value,list):
                        self.assertEqual(len(value),2)
                        self.assertTrue(all(isinstance(v,str) and v.strip() for v in value))

    def test_absent_information_stays_unknown(self):
        r = self.cards["posix.CMPLX"]["rows"][0]
        for k in ("declaration","parameters","returns","description","example","first_available"):
            self.assertNotIn(k,r)
        glibc = self.cards["glibc._Exit"]["rows"][0]
        self.assertIn("GLIBC_",glibc["notation"])
        self.assertNotIn("declaration",glibc)
        signal = next(r for r in self.cards["mac.signal"]["rows"] if r["edition_axis"]=="macOS SDK")
        self.assertNotIn("parameters",signal)
        self.assertIn("(*(",signal["declaration"])

    def test_contract_sources_and_examples(self):
        def first(i):
            return self.cards[i]["rows"][0]
        self.assertIn("DENIED",first("nova.sys.SPAWN")["errors"])
        self.assertIn("EXEC_TICKET",self.cards["nova.sys.SPAWN"]["events"][0]["en"])
        self.assertEqual(first("posix.pthread_atfork")["parameters"],"void (*)(void), void (*)(void), void (*)(void)")
        self.assertEqual(first("posix.read")["returns"],"ssize_t")
        self.assertIn("socketpair(",first("posix.socketpair")["example"])
        self.assertIn("current_process_id()",first("nova.process.self")["example"])
        self.assertTrue(first("nova.sdk.rust.thread::spawn")["example_source"].endswith("main.rs"))
        self.assertIn("VK_ERROR_INCOMPATIBLE_DRIVER",first("vulkan.vkCreateInstance")["errors"])
        self.assertIn("tensor",first("onnx.Abs")["declaration"])
        self.assertIn("Outputs",first("onnx.Abs")["declaration"])

    def test_historical_and_planned(self):
        current = self.cards["node.fs.rmdir.option.recursive"]["rows"][0]
        self.assertEqual((current["removed"],current["deprecated_date"],current["replacement"]),
                         ("25.0.0","2020-10-15","node.fs.rm"))
        self.assertNotIn("removed",self.cards["node.fs.rmdir"]["rows"][0])
        pending = self.cards["nova.additional.audio"]["rows"][0]
        self.assertIn("planned_target",pending)
        self.assertNotIn("first_available",pending)

    def test_future_identity_all_outputs(self):
        synthetic = catalogue()["nova.process.self"]
        ident = "nova.test.future"
        # Keep the original target of the synthetic card’s native self-reference.
        files = dict(outputs({ident:synthetic, "nova.process.self":synthetic}))
        for lang in LANGS:
            self.assertIn(ident,files[f"manuel.{lang}.md"])
            self.assertNotIn(page_name(lang),files)  # The combined generator owns the two entry points.
        self.assertIn(ident,files["data/index.js"])
        self.assertIn(ident,files["data/"+hashlib.sha256(ident.encode()).hexdigest()[:2]+".js"])


if __name__ == "__main__":
    unittest.main()
