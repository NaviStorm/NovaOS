"""Contre-exemples du contrôle de registre et de la parité documentaire."""
import copy
import csv
import os
import re
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import controle_api_publiques as audit


class Registre(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = audit.read_toml(audit.BASE / "schema.toml")
        cls.calls = audit.read_toml(audit.ROOT / "novaOS/abi/syscalls.toml")["call"]
        with (audit.BASE / "registre.csv").open(encoding="utf-8", newline="") as stream:
            cls.rows = list(csv.DictReader(stream))

    def altered(self, identifier, **changes):
        return [dict(row, **changes) if row["id"] == identifier else row for row in self.rows]

    def test_sources_et_matrice(self):
        mapped, paired = audit.validate(self.rows, self.schema, self.calls)
        self.assertEqual(mapped, len(self.calls))
        self.assertGreaterEqual(paired, 1)
        self.assertEqual(audit.matrix(self.rows), (audit.BASE / "couverture.md").read_text())
        self.assertEqual(audit.matrix(self.rows), audit.matrix(list(reversed(self.rows))))

    def test_refus_declarations(self):
        for rid, changes in (
            ("platform.fans", {"decision": "silently-skip"}),
            ("process.affinity", {"id": "process.sample"}),
            ("process.self", {"native_selectors": "-"}),
            ("process.self", {"native_selectors": "PROCESS_ID NO_SUCH_SELECTOR"}),
            ("process.sample", {"authority": "global"}),
            ("devices.raw", {"authority": "root"}),
            ("keystore.use", {"qualification": "stable-both"}),
            ("network.snmp1", {"api": "legacy fallback"}),
            ("sdk.rust", {"stability": "stable"}),
            ("sdk.rust", {"evidence": "https://github.com/NaviStorm/NovaOS/blob/main/README.md"}),
            ("sdk.rust", {"evidence": "../outside"}),
            ("sdk.rust", {"stability": "deprecated", "deprecation": "none"}),
        ):
            with self.subTest(rid=rid, changes=changes), self.assertRaises(ValueError):
                audit.validate(self.altered(rid, **changes), self.schema, self.calls)

    def test_contrat_novakeystore_dans_les_deux_langues(self):
        records = [r for r in self.rows if r["domain"] == "keystore"]
        expected = {r["api"].removeprefix("proposal:keystore.") for r in records}
        self.assertEqual(len(expected), len(records))
        for row in records:
            self.assertEqual((row["owner"], row["implementation"], row["target"], row["qualification"]),
                             ("NovaKeyStore", "proposed", "pre-v0.30.0", "not-run"))
        directory = audit.BASE.parent / "novakeystore"
        for lang in ("fr", "en"):
            with self.subTest(lang=lang):
                content = (directory / f"contrat.{lang}.md").read_text()
                operations = [name for line in content.splitlines() if line.startswith("| `")
                              for name in re.findall(r"`([a-z]+)`", line.split("|")[1])]
                self.assertEqual(sorted(operations), sorted(expected))

    def test_parite_sans_modifier_les_sources(self):
        row = next(r for r in self.rows if r["id"] == "process.self")
        directory = audit.BASE / "fiches/process/self"
        fr, en = (audit.read_toml(directory / name) for name in ("fr.toml", "en.toml"))
        for field in ("signature", "example", "since", "authority"):
            bad = copy.deepcopy(en)
            if field == "authority":
                del bad["reference"][field]
            else:
                bad[field] += "x"
            with self.subTest(field=field), patch.object(audit, "read_toml", side_effect=[fr, bad]), self.assertRaises(ValueError):
                audit.check_card(row, self.schema, directory)

    def test_preavis_calendaire_et_derogation(self):
        with tempfile.TemporaryDirectory(prefix="audit-api-preavis-", dir=os.environ["NOVAOS_TMPDIR"]) as tmp:
            root = Path(tmp)
            for file in ("fr.md", "en.md", "notice.md", "decision.md", "retrait.toml"):
                (root / file).touch()
            row = {"id": "test.key", "deprecation": "retrait.toml", "stability": "deprecated"}
            record = dict(id=row["id"], announced="2024-02-29", earliest_retirement="2026-02-28",
                          version="2.0", replacement="test.next", migration_fr="fr.md", migration_en="en.md",
                          notice="notice.md", decision="decision.md")
            with patch.object(audit, "BASE", root), patch.object(audit, "ROOT", root):
                with patch.object(audit, "read_toml", return_value=record):
                    audit.check_deprecation(row)
                    record["earliest_retirement"] = "2026-02-27"
                    with self.assertRaisesRegex(ValueError, "24 mois"):
                        audit.check_deprecation(row)
                    record["moa_exception"] = "absente.md"
                    with self.assertRaises(ValueError):
                        audit.check_deprecation(row)
                    record["moa_exception"] = "decision.md"
                    audit.check_deprecation(row)
                    record["migration_en"] = "fr.md"
                    audit.check_deprecation(row)  # Un même guide peut contenir les deux langues.
                    record["migration_en"] = "guide-manquant.md"
                    with self.assertRaises(ValueError):
                        audit.check_deprecation(row)


if __name__ == "__main__":
    unittest.main(verbosity=2)
