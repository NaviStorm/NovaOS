"""Refuser un CD ArmVirt, son ELF ou un backend GIC incohérents avant la VM."""

import io
import tarfile
import tempfile
import unittest
from pathlib import Path

from regression_arm import prevol


class ProfilArmVirt(unittest.TestCase):
    def test_backend_et_identite_elf(self):
        with tempfile.TemporaryDirectory() as dossier:
            base = Path(dossier)
            elf = base / "novaos"
            image = base / "support.tar"
            entete = bytearray(64)
            entete[:6] = b"\x7fELF\x02\x01"
            entete[18:20] = (183).to_bytes(2, "little")
            elf.write_bytes(entete)
            with tarfile.open(image, "w") as archive:
                membre = tarfile.TarInfo("boot/novaos.elf")
                membre.size = len(entete)
                archive.addfile(membre, io.BytesIO(entete))
            dep = elf.with_suffix(".d")
            for version in (2, 3):
                dep.write_text(f"novaos: src/arch/aarch64/gicv{version}.rs\n")
                self.assertEqual(prevol(image, elf, version)["gic"], version)
                with self.assertRaisesRegex(ValueError, "incompatible"):
                    prevol(image, elf, 5 - version)
            dep.write_text("novaos: src/gicv2.rs src/gicv3.rs\n")
            with self.assertRaisesRegex(ValueError, "incompatible"):
                prevol(image, elf, 2)
            elf.write_bytes(entete + b"alt")
            with self.assertRaisesRegex(ValueError, "distinct"):
                prevol(image, elf, 2)


if __name__ == "__main__":
    unittest.main()
