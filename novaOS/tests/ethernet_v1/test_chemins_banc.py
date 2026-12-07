"""Vérification des chemins du banc sans démarrer de machine."""

from pathlib import Path
import tempfile
import unittest

import chemins_banc as chemins


class Chemins(unittest.TestCase):
    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.base = Path(dossier.name).resolve()
        self.wt = self.base / "OS-worktrees"
        (self.wt / "tmp").mkdir(parents=True)

    def test_separation(self):
        build = self.base / "OS-build"
        build.mkdir()
        archive = self.base / "OS-archives/historique-worktrees-20261207"
        (archive / "preuve").mkdir(parents=True)
        ancien = self.wt / "preuve"
        ancien.symlink_to(archive / "preuve")
        tmp = self.wt / "tmp"
        self.assertEqual(chemins.construction(tmp), build)
        self.assertEqual(chemins.historique(tmp.parent), archive)
        self.assertEqual(chemins.arbres(ancien.resolve().parent), self.wt)
        self.assertEqual(chemins.arbres(self.wt), self.wt)

    def test_destination_manquante(self):
        with self.assertRaises(FileNotFoundError):
            chemins.construction(self.wt / "tmp")
        with self.assertRaises(FileNotFoundError):
            chemins.historique(self.wt)

    def test_banc_autonome(self):
        tmp = self.base / "temporaire"
        tmp.mkdir()
        self.assertEqual(chemins.construction(tmp), tmp)
        self.assertEqual(chemins.historique(self.base), self.base)
        self.assertEqual(chemins.arbres(self.base), self.base)


if __name__ == "__main__":
    unittest.main()
