"""Construit le lecteur hors ligne autonome avec Python standard, sans métadonnées hôtes."""
import argparse
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
MAIN = b"""from nova_diagnostics.lecture import main
import sys
try:
    sys.exit(main())
except (ValueError, OSError) as exc:
    sys.exit(str(exc))
"""


def construire(destination):
    fichiers = {"__main__.py": MAIN, "nova_diagnostics/__init__.py": b"",
                "nova_diagnostics/lecture.py": (HERE/"lecture.py").read_bytes(),
                "nova_diagnostics/relire.py": (HERE.parent/"collecte-pci/relire.py").read_bytes(),
                "LICENSE": (HERE.parents[1]/"LICENSE").read_bytes()}
    with ZipFile(destination, "x") as archive:
        for nom, corps in sorted(fichiers.items()):
            info = ZipInfo(nom, (2000,1,1,0,0,0))
            info.external_attr = 0o100644 << 16
            archive.writestr(info, corps, ZIP_DEFLATED)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("destination", type=Path)
    construire(cli.parse_args().destination)
