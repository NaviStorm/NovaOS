"""Teste les fixtures publiques sur les deux hôtes Darwin avec le résolveur du noyau."""
import argparse
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from contexte_temp import repertoire


def qualifier(out, prive):
    repo = HERE.parents[3]
    source = repo / "novaOS/boot/diagnostic-5u/lib.rs"
    rust = subprocess.check_output(["rustup", "which", "--toolchain", "stable", "rustc"],
                                   text=True).strip()
    before = out / "avant"
    base = "b059a592b88d9802997c30c235afc4982ed69d8e"
    for nom in ("diagnostic-5u/lib.rs", "diagnostic-5u/permissions.rs", "diagnostic-5e/topologie5i.rs"):
        dest = before / nom
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(subprocess.check_output(["git", "show", base + ":novaOS/boot/" + nom], cwd=repo))
    outil_avant = before / "rejouer.rs"
    outil_avant.write_bytes(subprocess.check_output(
        ["git", "show", "6b9137432d2ba43148b45e1258833d9cb6aaba37:novaOS/tests/ethernet_pci/vtd_collectes/rejouer.rs"], cwd=repo))
    for arch in ("aarch64", "x86_64"):
        dossier = out / arch
        dossier.mkdir()
        rustc = [rust, "--edition=2024", "-Dwarnings", "--target", arch + "-apple-darwin"]
        for nom, src in (("avant", before / "diagnostic-5u/lib.rs"), ("apres", source)):
            lib = dossier / ("lib" + nom + ".rlib")
            subprocess.run([*rustc, "--crate-name", "novaos_vtd_multi", "--crate-type=rlib",
                            src, "-o", lib], check=True)
            subprocess.run([*rustc, outil_avant if nom == "avant" else HERE / "rejouer.rs", "--extern", f"novaos_vtd_multi={lib}",
                            "-o", dossier / nom], check=True)
        options = ["--archives-privees", prive.resolve(strict=True)] if prive else []
        with (dossier / "resultat.txt").open("xb") as log:
            subprocess.run([sys.executable, "-B", HERE / "rejouer.py", dossier / "apres",
                            "--avant", dossier / "avant", *options], stdout=log, check=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("sortie", type=Path)
    cli.add_argument("--archives-privees", type=Path)
    args = cli.parse_args()
    qualifier(repertoire(args.sortie, neuf=True), args.archives_privees)
