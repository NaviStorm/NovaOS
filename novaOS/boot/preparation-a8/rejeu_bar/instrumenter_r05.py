# SPDX-License-Identifier: MIT
"""Réserver l'instrumentation à une extraction jetable du noyau dans OS-build."""
from pathlib import Path
import shutil
import sys

ICI = Path(__file__).resolve().parent
BUILD = ICI.parents[4] / "OS-build"


def remplacer(chemin, ancien, nouveau):
    texte = chemin.read_text()
    if texte.count(ancien) != 1:
        raise ValueError(f"Point d'instrumentation ambigu dans {chemin.name}")
    chemin.write_text(texte.replace(ancien, nouveau))


def instrumenter(racine, donnees):
    racine = racine.resolve(strict=True)
    if BUILD.resolve(strict=True) not in racine.parents or (racine / ".git").exists():
        raise ValueError("Extraction privée requise")
    noyau = racine / "novaOS/kernel/src"
    memoire = noyau / "memory"
    mmio = memoire / "mmio_passif.rs"
    for source, nom in [(donnees, "fixture.rs"), (ICI / "sonde_r05.rs", "sonde_r05.rs")]:
        with (memoire / nom).open("xb") as f, source.open("rb") as entree:
            shutil.copyfileobj(entree, f)
    remplacer(mmio, "pub(crate) struct Observation<'a> {",
              '#[path="sonde_r05.rs"] pub(crate) mod sonde;\n'
              "pub(crate) struct Observation<'a> {\n"
              "    pub banc: Option<(&'a Observation<'a>, &'a Pont)>,")
    ancre = "    fn lire<T>("
    texte = mmio.read_text()
    if texte.count(ancre) != 1:
        raise ValueError("Lecteur ambigu")
    i = texte.index("    ) -> Releve<T> {\n", texte.index(ancre)) + len("    ) -> Releve<T> {\n")
    mmio.write_text(texte[:i] + "        if let Some((o,h))=self.banc {return sonde::lire(o,h,p,lecture);}\n" + texte[i:])
    admission = noyau / "admission_a8.rs"
    remplacer(admission, "Observation{traces:&traces", "Observation{banc:None,traces:&traces")
    remplacer(admission, "if inv.origines.is_some() {inventaire_natif",
              "firmware::mmio::sonde::verifier(&obs,h);\n"
              "                    if inv.origines.is_some() {inventaire_natif")


if __name__ == "__main__":
    instrumenter(Path(sys.argv[1]), Path(sys.argv[2]))
