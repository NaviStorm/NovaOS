"""Chemins de travail OD : sources, constructions et preuves séparées."""
from pathlib import Path
import shutil, os
ROOT = Path(__file__).resolve().parent.parent
FAMILY = ROOT.parent.parent if ROOT.parent.name == 'OS-worktrees' else ROOT.parent
BUILD = FAMILY / 'OS-build' / 'od'
ARCHIVES = FAMILY / 'OS-archives' / 'od'
HISTORICAL = FAMILY / 'OS-archives' / 'historique-worktrees-20261207'
def prepare():
    if shutil.disk_usage(FAMILY).free < 35 * 2**30:
        raise RuntimeError('Réserve de 30 Gio et marge de campagne de 5 Gio indisponibles')
    (BUILD / 'tmp').mkdir(parents=True, exist_ok=True)
    os.environ['NOVAOS_TMPDIR'] = str(BUILD / 'tmp')
    os.environ['TMPDIR'] = str(BUILD / 'tmp') + '/'
