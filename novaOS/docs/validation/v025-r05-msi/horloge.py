# SPDX-License-Identifier: MIT
"""Même PEG et mêmes interruptions simulées dans trois révisions, sans VM."""
from pathlib import Path
import argparse
import hashlib
import os
import shutil
import subprocess
import tempfile

NOVA = Path(__file__).resolve().parents[3]
A = NOVA / "boot/preparation-a8"
BUILD = (NOVA.parent.parent / "OS-build").resolve()
VERSIONS = (
    ("court", "ccd78628b0c2e969dd0606ac6e4ce4157172b581"),
    ("isole", "5ed7763da0ae53bf3a82e5e6f6cda0a43cb09c06"),
    ("corrige", "4b918caca3f00981efab436a09b8ca5dd5549698"),
)


def executer(*cmd, **kw):
    subprocess.run(cmd, check=True, cwd=NOVA.parent, **kw)


def remplacer(source, motif, valeur):
    if source.count(motif) != 1:
        raise ValueError("Point d'observation ambigu " + motif)
    return source.replace(motif, valeur)


def comparer(racine, arch, fixture):
    compiler = ["rustup", "run", "stable", "rustc", "--edition", "2024",
                "--target", arch + "-apple-darwin", "--test"]
    aide = (A / "suivi_inventaire_tests.rs").read_text()
    for cas, rev in VERSIONS:
        d = racine / cas
        d.mkdir()
        with (d / "sources.tar").open("xb") as f:
            executer("git", "archive", rev, "novaOS/boot/preparation-a8", "novaOS/kernel/src",
                     "novaOS/boot/diagnostic-5u", stdout=f)
        executer("tar", "-xf", d / "sources.tar", "-C", d)
        a = d / "novaOS/boot/preparation-a8"
        shutil.copyfile(fixture, a / "fixture.rs")
        # Le bus du banc et les horloges sont les seuls doubles. Exécuter
        # les vrais lecteurs, les vrais retraits logiques et le vrai watchdog.
        bus = (a / "parcours_natif_tests.rs").read_text().split("fn fonction(devfn:")[0]
        bus = remplacer(bus, "mod smp {", "mod smp { pub fn index()->usize{0} "
                        "pub fn shutdown(m:&str,_:core::fmt::Arguments<'_>)->!{std::panic::panic_any(m.to_owned())}")
        bus = remplacer(bus, "let p=self.presente.take().ok_or(Error::Missing)?;",
                        "let p=self.presente.take().ok_or(Error::Missing)?; N.fetch_add(1,Relaxed);")
        bus = remplacer(bus, "M.with_borrow_mut(f)", """
            let avant=N.load(Relaxed);
            let resultat=M.with_borrow_mut(f);
            if N.load(Relaxed)>avant {
                TSC.fetch_add(COUT.load(Relaxed),Relaxed);
                live_smp::watchdog(false);
            }
            resultat""")
        stubs = aide[aide.index("use std::sync::atomic"):aide.index("mod smp {")]
        source = a / "contre_epreuve.rs"
        source.write_text(bus + stubs + Path(__file__).with_name("horloge.rs").read_text())
        cfg = ['--cfg', 'feature="live-admission-a8"'] if cas == "corrige" else ["--cfg", "r05_historique"]
        executer(*compiler, *cfg, str(source), "-o", d / "test")
        sortie = subprocess.check_output(
            [d / "test", "comparaison", "--nocapture"], text=True,
            env={**os.environ, "CAS": cas, "ISA": arch})
        lignes = [s for s in sortie.splitlines() if s.startswith(arch + " " + cas + " ")]
        if len(lignes) != 2:
            raise ValueError("Contre-épreuve absente")
        print(*lignes, sep="\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("fixture", type=Path)
    args = p.parse_args()
    if hashlib.sha256(args.fixture.read_bytes()).hexdigest() != (
        "9a03639a4d1cf41df63a76926f30bf797634b6ab2a70e676d62d1ad094a5f902"
    ):
        raise ValueError("Stimulus PEG différent")
    if shutil.disk_usage(BUILD).free < 32 << 30:
        raise ValueError("Réserve")
    for arch in ("aarch64", "x86_64"):
        with tempfile.TemporaryDirectory(dir=BUILD) as d:
            comparer(Path(d), arch, args.fixture)
