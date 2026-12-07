"""Contrôle du PE figé sur une deuxième taille USB, et du refus de configuration altérée."""

import argparse
import tempfile
from pathlib import Path
from qualification import (
    NOVA,
    boot,
    entree,
    garder,
    journal,
    live,
    observer,
    variables,
    variation,
    verifier,
    verifier_support,
)


def essai(python, media, grand, petit, sortie):
    racine = (NOVA.parent.parent / "OS-build").resolve()
    verifier(racine in sortie.parents, "Répertoire privé sous OS-build requis")
    sortie.mkdir(mode=0o700, exist_ok=False)
    sha = verifier_support(grand, media / "stage")
    verrou = {}
    with (
        tempfile.TemporaryDirectory(dir=sortie) as dossier,
        live.qualification(
            NOVA.parent.parent / "OS-worktrees",
            verrou,
            action="Géométrie exacte du support A8 Q35",
        ),
    ):
        p = Path(dossier)
        copie = p / "admission.fd"
        politique = variables(python, "preparer", media / "stage", p)
        conf = (media / "stage/limine.conf").read_bytes()
        variation(petit, p / "config.img", conf, conf.index(b"NovaOS diagnostic"))
        with boot(p / "refus", p / "config.img", copie) as q:
            q.call("cont")
            s = journal(q)
            regs = live.hmp(q, "info registers")
            verifier(
                b"CHECKSUM MISMATCH FOR CONFIG FILE" in s
                and b"NOVA8 EFI entree=" not in s
                and b"A8 VERDICT" not in s
                and "HLT=1" in regs,
                "Configuration non refusée",
            )
            garder(
                sortie,
                "configuration",
                dict(serie=s.decode("ascii", "replace"), sata=q.stats(), halt=True),
            )
        with boot(p / "cal", grand, copie) as q:
            q.call("cont")
            pc = entree(journal(q))
        row = observer(p / "grand", media, grand, copie, pc, b"A8 VERDICT PASSIF OK")
        row.update(sha256=sha, octets=grand.stat().st_size, politique={})
        for cas in ("refus", "cal", "grand"):
            etat = variables(python, "comparer", copie, p / cas / "variables.fd")
            verifier(all(etat.values()), "Politique source différente")
            row["politique"][cas] = etat
        verifier(
            live.digest(copie) == politique["comparaison"]["copie"],
            "Copie de référence modifiée",
        )
        garder(sortie, "capacite", row)
    garder(sortie, "cloture", dict(verrou=verrou, temporaires_supprimes=not p.exists()))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for n in ("python", "media", "grand", "petit", "sortie"):
        p.add_argument(n, type=Path)
    a = p.parse_args()
    essai(
        a.python.absolute(),
        a.media.resolve(),
        a.grand.resolve(),
        a.petit.resolve(),
        a.sortie.resolve(),
    )
