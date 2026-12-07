"""Chemins du banc hôte. Le verrou reste sous OS-worktrees."""

from pathlib import Path


ARCHIVE = Path("OS-archives/historique-worktrees-20261207")


def construction(temporaire):
    """Séparer les constructions du répertoire qui identifie le verrou partagé."""
    temporaire = Path(temporaire).resolve(strict=True)
    racine = temporaire.parent
    if racine.name != "OS-worktrees":
        return temporaire
    return (racine.parent / "OS-build").resolve(strict=True)


def historique(racine):
    """Les anciennes distributions autonomes regroupaient preuves et témoins."""
    racine = Path(racine).resolve(strict=True)
    if racine.name != "OS-worktrees":
        return racine
    return (racine.parent / ARCHIVE).resolve(strict=True)


def arbres(repertoire):
    """Retrouver le worktree témoin même après résolution du lien vers les preuves."""
    repertoire = Path(repertoire).resolve(strict=True)
    if repertoire.parts[-2:] == ARCHIVE.parts:
        return (repertoire.parents[1] / "OS-worktrees").resolve(strict=True)
    return repertoire
