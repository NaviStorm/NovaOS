"""Refus vérifiés avant tout lancement QEMU ou création d’un magasin."""
import ast
import json
import os
import re
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch
import sys

NOVA = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(NOVA / "scripts"))
from politique_ovmf import verifier_accord, verifier_flash_reseau


class Politique(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.racine = Path(temp.name).resolve()
        self.accord = self.racine / "accord"
        self.dest = self.racine / "copie.fd"
        self.entrees = {"archive": "5o", "pe": "pe", "authenticode": "h"}
        self.demande = dict(version=1, profil="diagnostic-a8", destination=str(self.dest),
                            variables=["db"], entrees=self.entrees, expire_unix=int(time.time())+60)
        env = patch.dict(os.environ, {"NOVAOS_ACCORD_OVMF": str(self.accord)})
        env.start()
        self.addCleanup(env.stop)

    def ecrire(self, demande):
        self.accord.write_text(json.dumps(demande))
        self.accord.chmod(0o600)

    def verifier(self):
        verifier_accord("diagnostic-a8", self.dest, **self.entrees)

    def test_absence_et_non_creation(self):
        with patch.dict(os.environ, clear=True), self.assertRaises(PermissionError):
            self.verifier()
        self.assertEqual(list(self.racine.iterdir()), [])

    def test_operation_destination_valeurs_et_expiration(self):
        for cle, valeur in (("variables", ["db", "KEK"]), ("profil", "ethernet-q35"),
                            ("destination", str(self.racine)), ("entrees", {**self.entrees, "pe":"autre"}),
                            ("expire_unix", int(time.time())-1), ("version", 2)):
            with self.subTest(champ=cle):
                self.ecrire({**self.demande, cle: valeur})
                with self.assertRaises(PermissionError):
                    self.verifier()
                self.assertFalse(self.accord.with_name(self.accord.name + ".consomme").exists())
                self.assertFalse(self.dest.exists())

    def test_non_transfert_non_rejeu(self):
        self.ecrire(self.demande)
        with self.assertRaises(PermissionError):
            verifier_accord("ethernet-q35", self.dest, **self.entrees)
        with self.assertRaises(PermissionError):
            verifier_accord("diagnostic-a8-historique", self.dest, **self.entrees)
        self.verifier()
        with self.assertRaises(FileExistsError):
            self.verifier()

    def test_permissions_et_liens(self):
        self.ecrire(self.demande)
        self.accord.chmod(0o644)
        with self.assertRaises(PermissionError):
            self.verifier()
        self.accord.chmod(0o600)
        autre = self.racine / "lien"
        autre.symlink_to(self.accord)
        with patch.dict(os.environ, {"NOVAOS_ACCORD_OVMF": str(autre)}), self.assertRaises(PermissionError):
            self.verifier()

    def test_profils_reseau(self):
        for arch, rom, nv in (("arm","code.fd","vars.fd"),("q35","OVMF_CODE.fd","variables.fd")):
            args = ["qemu", "-drive", f"if=pflash,unit=0,format=raw,readonly=on,file=/tmp/{rom}",
                    "-drive", f"if=pflash,unit=1,format=raw,snapshot=on,file=/tmp/{nv}"]
            verifier_flash_reseau(args, arch)
            for autre in (args[:-2], args+args[-2:], args+["-pflash", "ailleurs"],
                          args+["-device", "uefi-vars-x64"], args+["-bios", "autre"],
                          [*args[:-1], args[-1].replace("snapshot=on","snapshot=off")],
                          [*args[:-1], args[-1]+",file=/tmp/tiers.fd"]):
                with self.subTest(arch=arch, options=autre), self.assertRaises(PermissionError):
                    verifier_flash_reseau(autre, arch)

    def test_lanceurs_q35_refusent_avant_toute_sortie(self):
        import subprocess
        source = self.racine / "noyau.elf"
        source.write_bytes(b"temoin synthetique")
        for nom, prefixe, dossier in (
            ("port_qemu.py", ["q35", "udp"], "ovmf-q35-01/variante"),
            ("port_q35_stockage.py", ["port"], "finale-20261125/q35-pio-firmware-02"),
        ):
            ref = self.racine / dossier
            ref.mkdir(parents=True)
            (ref/"OVMF_VARS.fd").write_bytes(b"gabarit synthetique")
            sortie = self.racine / (nom+".sortie")
            args = [sys.executable, "-B", NOVA/"tests/ethernet_v1"/nom, *prefixe, source, sortie,
                    self.racine, self.racine, self.racine, self.racine]
            env = {k:v for k,v in os.environ.items() if k != "NOVAOS_ACCORD_OVMF"}
            ret = subprocess.run(args, capture_output=True, env=env)
            self.assertNotEqual(ret.returncode, 0)
            self.assertIn(b"Accord OVMF", ret.stderr)
            self.assertFalse(sortie.exists())
            self.assertEqual((ref/"OVMF_VARS.fd").read_bytes(), b"gabarit synthetique")

    def test_gardes_des_constructeurs(self):
        cibles = {
            "boot/diagnostic-5e/preparer.py": "main", "boot/diagnostic-5f/observateur.py": "db_tierce",
            "boot/diagnostic-5m/supports.py": "preparer", "boot/diagnostic-5o/magasin.py": "preparer",
            "boot/diagnostic-5r/banc.py": "preparer", "boot/diagnostic-5w/supports.py": "preparer",
            "boot/preparation-a8/magasin.py": "creer", "tests/ethernet_pci/secure_boot.py": "qualifier",
            "tests/ethernet_v1/port_qemu.py": "main", "tests/ethernet_v1/port_q35_stockage.py": "main",
        }
        for fichier, nom in cibles.items():
            with self.subTest(fichier=fichier):
                mod = ast.parse((NOVA/fichier).read_text())
                fn, = [f for f in mod.body if isinstance(f,ast.FunctionDef) and f.name == nom]
                appels = [n for n in ast.walk(fn) if isinstance(n,ast.Call)]
                garde, = [n.lineno for n in appels if ast.unparse(n.func) == "verifier_accord"]
                effets = [n.lineno for n in appels if ast.unparse(n.func).split(".")[-1] in
                          {"write_varstore","bytes_varstore","mkdir","support","Popen","run","write_bytes","add_hash","add_cert"}]
                self.assertTrue(effets and garde < min(effets))
        # Une nouvelle écriture directe ou un nouveau consommateur du constructeur
        # historique doit entrer dans la revue des accords avant qualification.
        sites = set()
        motif = re.compile(r"\.(?:write_varstore|bytes_varstore|sigdb\.add_hash|add_cert)\s*\("
                           r"|(?:from|import) virtio_net_relais_q35\b|['\"]--set-pk['\"]")
        for racine in ("boot", "tests", "scripts"):
            for fichier in (NOVA/racine).rglob("*.py"):
                if fichier.name.startswith("test_"):
                    continue
                if motif.search(fichier.read_text()):
                    sites.add(fichier.relative_to(NOVA).as_posix())
        self.assertEqual(sites, set(cibles))

if __name__ == "__main__":
    unittest.main()
