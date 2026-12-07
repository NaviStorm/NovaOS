# Intégration documentaire indépendante · Separate documentation import

[FR](README.md) · [EN](README.en.md) · [Sources](sources.md)

**Proposition sans fusion.** Base GitHub `main` vérifiée pour cette préparation, `05fcadaa11474f43954bbcfbf7c67c2c33f7fd98`. La lignée de travail comprend du code de démarrage non validé physiquement. Aucun fast-forward de cette lignée. Le correctif ajoute au sommaire de cette base les quatre documents de l’étude et une projection datée de seize rapports antérieurs. Les projections restent sous `historique/` pour laisser libres les chemins techniques. Les liens vers les sources, essais, manifestes et preuves utilisent la révision GitHub figée. Les commandes historiques restent à lire dans le contexte de cette révision. Aucun changement de statut de qualification.

Après accord MOE spécifique, vérifier de nouveau les SHA et l’empreinte du correctif. Si la base diffère, reconstruire et revoir le correctif. Examiner les 21 chemins Markdown, appliquer uniquement cette sélection sur une base propre autorisée, contrôler le diff indexé et créer un commit documentaire indépendant. Vérifier le SHA GitHub après publication autorisée. Lors de l’intégration technique ultérieure, conserver la provenance et distinguer les archives du rapport courant. Aucun de ces actes d’intégration n’est exécuté ici.

**Proposal only.** The development ancestry includes boot changes awaiting physical validation. The patch indexes four current documents and sixteen historical Markdown projections on the pinned GitHub main above. Separate archive paths preserve future technical paths. Source, test and evidence links point to immutable revisions. Historical commands and manifests apply there. No qualification status changes.

After specific approval, verify both tips and the patch digest again. Rebuild and review if the base moved. Inspect all 21 Markdown paths, apply just that selection to the approved clean base, inspect the staged diff and make a separate documentation commit. Verify the GitHub tip after authorized publication. Preserve provenance at later technical integration. No integration performed here.

## Reproduction hors index courant · Reproduction without the live index

Depuis la racine, exécuter ce bloc avec Python 3, le SHA complet du commit de cette étude en argument et la sortie standard vers un nouveau fichier privé. Le programme lit les objets Git et émet le correctif. / From the repository root, pass the full study commit as the Python 3 script argument and redirect stdout to a fresh private patch file. This reads Git objects and emits the patch.

```python
from difflib import unified_diff
from pathlib import PurePosixPath as Path
from posixpath import normpath, relpath
from subprocess import check_output
from urllib.parse import quote
import re, sys

base = '05fcadaa11474f43954bbcfbf7c67c2c33f7fd98'
snapshot = '4489e7b1ba67b9b61fd5ced264c0ab71a651b5c4'
tip = sys.argv[1]
root = 'novaOS/docs/validation/'
current = root + 'v025-plateforme-ethernet/'
web = 'https://github.com/NaviStorm/NovaOS/blob/' + snapshot + '/'
def git(*args):
    return check_output(['git', *args]).decode()
def read(rev, path):
    return git('show', rev + ':' + path)
def paths(rev, directory):
    return git('ls-tree', '-r', '--name-only', rev, '--', directory).splitlines()
if git('rev-parse', tip + '^').strip() != snapshot:
    raise ValueError('Unexpected source parent')
files = {p: read(tip, p) for p in paths(tip, current) if p.endswith('.md')}
if len(files) != 4:
    raise ValueError('Unexpected report set')
archive = {}
for name in ('delegation-ethernet', 'arbitrage-autorite', 'faisabilite-reprise'):
    for p in paths(snapshot, root + 'v025-' + name):
        if p.endswith('.md'):
            archive[p] = current + 'historique/' + p[len(root):]
if len(archive) != 16:
    raise ValueError('Unexpected archive set')
for p, target in archive.items():
    def pin(m):
        ref = m[1]
        if ref.startswith(('#', 'https://', 'http://')):
            return m[0]
        path, sep, fragment = ref.partition('#')
        full = normpath(str(Path(p).parent / path))
        git('cat-file', '-e', snapshot + ':' + full)
        dest = web + quote(full)
        if full in archive:
            dest = relpath(archive[full], str(Path(target).parent))
        return '](' + dest + sep + fragment + ')'
    note = ('> [Original / original](' + web + p + '). Archive documentaire. '
            'Commandes, empreintes et résultats se rapportent au dépôt source. '
            'Documentation snapshot. Commands, checksums and results refer to the source tree. '
            'A8 fermé / closed.\n\n')
    files[target] = note + re.sub(r'\]\(([^)]+)\)', pin, read(snapshot, p))
if any(paths(base, p) for p in files):
    raise ValueError('Path collision')
old = read(base, 'README.md')
anchor = '## État du projet\n'
if old.count(anchor) != 1:
    raise ValueError('Review main')
index = ('\n**Études Ethernet v0.25.0 · A8 fermé.** '
         '[Décision proposée](' + current + 'README.md) · '
         '[English](' + current + 'README.en.md). '
         'Archives documentaires sans intégration technique · ')
index += ' · '.join('[' + Path(src).parent.name + '](' + dest + ')'
                    for src, dest in archive.items() if src.endswith('/README.md'))
files['README.md'] = old.replace(anchor, anchor + index + '\n')
for path, body in sorted(files.items()):
    before = old if path == 'README.md' else ''
    if not body.endswith('\n') or (before and not before.endswith('\n')):
        raise ValueError('Review EOF ' + path)
    print('diff --git a/' + path + ' b/' + path)
    if not before:
        print('new file mode 100644')
    sys.stdout.writelines(unified_diff(before.splitlines(True), body.splitlines(True),
                                       'a/' + path if before else '/dev/null', 'b/' + path))
```

Contrôle sans intégration, avec `PATCH` chemin absolu du fichier et `IDX` chemin neuf dans un répertoire temporaire privé de `OS-build`. Retirer uniquement cet index temporaire après contrôle. / Check without integration using the absolute patch path and a fresh index inside private temporary build space. Discard only that temporary index afterwards.

```sh
git apply --numstat "$PATCH"
GIT_INDEX_FILE="$IDX" git read-tree 05fcadaa11474f43954bbcfbf7c67c2c33f7fd98
GIT_INDEX_FILE="$IDX" git apply --cached --check --whitespace=error "$PATCH"
shasum -a 256 "$PATCH"
```
