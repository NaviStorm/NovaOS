# NovaCoreUtils · Lot 01B

[English](README.en.md) · [Qualification et inventaire](bilan.md) · [Verrou](../novacoreutils.lock.json)

La MOA désigne [NovaCoreUtils](https://github.com/NovaOS-Foundation/NovaCoreUtils/tree/543aeb997dc2edca011e4ed5123c615a3c9eeb27) comme référence des utilitaires migrés. Cette branche propose le raccordement de NovaOS. La décision de fusion reste distincte. Les mentions antérieures du monorepo comme référence décrivent le lot 01 avant cette décision.

### Construction hors ligne

Partir de la racine de cette révision de NovaOS. Prévoir Python 3.12 ou ultérieur avec le filtre d’extraction `data`, Git, Make, Rust stable, les deux cibles bare metal et les dépendances Cargo déjà en cache. Le dépôt privé NovaCoreUtils doit être disponible localement avec les objets verrouillés. Un dépôt nu convient. Après un clonage superficiel limité à main, CUT peut manquer. Toute récupération réseau préalable est une action explicite de l’opérateur.

```sh
set -eu
os=$(pwd -P)
utils=$(cd ../OS-Foundation/repos/NovaCoreUtils && pwd -P)
mkdir -p ../OS-build/NovaCoreUtils
work=$(mktemp -d "$os/../OS-build/NovaCoreUtils/assemblage.XXXXXXXX")
export CARGO_NET_OFFLINE=true CARGO_INCREMENTAL=0 PYTHONDONTWRITEBYTECODE=1
export TMPDIR="$work/" NOVAOS_TMPDIR="$work"
unset CARGO_TARGET_DIR
git rev-parse HEAD
python3 -B components/test_novacoreutils.py "$utils" "$work"
make -C novaOS assemble COREUTILS_REPO="$utils" ASSEMBLY="$work/os"
cd "$work/os"
make -j8 -C novaOS ARCH=aarch64 kernel
make -j8 -C novaOS ARCH=x86_64 kernel
```

Les deux variables de chemin peuvent désigner d’autres répertoires. Utiliser des chemins compatibles avec les anciens outils de liaison, sans espaces ni virgules. L’export prend les fichiers **committés** de HEAD. Les modifications locales restent sur place. La destination doit être neuve, hors des deux dépôts. En cas d’échec, examiner le dossier incomplet et repartir dans un autre emplacement. Aucun écrasement ni mise à jour en place.

Pour reconstituer aussi les sources du laboratoire CUT, remplacer la commande `make ... assemble` par la première commande ci-dessous. La seconde contrôle les deux arbres.

```sh
python3 -B components/novacoreutils.py assemble "$utils" "$work/os" --with-cut
python3 -B "$work/os/components/novacoreutils.py" check --with-cut
```

### Frontière de confiance

Le verrou revu dans NovaOS fixe pour chaque import le commit, l’arbre Git et une empreinte SHA-256 de la liste triée des chemins et empreintes de fichiers. L’assembleur lit les objets locaux de ces commits avec les remplacements Git et les transports désactivés. Il ignore le checkout de NovaCoreUtils. Il exclut les anciennes copies de l’export NovaOS et refuse liens, modes inattendus et contenus divergents. Le reçu local n’est écrit qu’après les contrôles. Il indique la provenance de construction et ne constitue pas une signature.

Les cibles Make `kernel`, `materiel-pilote-test` et `vtd-edu-test` exigent le reçu conforme au verrou et recalculent l’empreinte avant leur recette Cargo, même en parallèle. Un assemblage absent ou modifié bloque la construction. Pour une invocation directe de Cargo ou un script ancien, exécuter préalablement `python3 -B components/novacoreutils.py check` à la racine de l’assemblage. Cargo seul n’appelle pas cette porte Make. Protéger le répertoire contre les modifications concurrentes. Une recette historique modifiant les sources doit rester sur sa révision instrumentée et déclarer son écart.

Le flux est à sens unique. NovaOS importe les sources des commandes et les compile dans son workspace `nova-cli` avec son propre verrou Cargo, ses bibliothèques, son SDK, son ABI et son éditeur de liens. Le constructeur historique assemble les ELF avec le shell et les services. Il n’exécute ni le constructeur autonome de Foundation ni son pont de retour vers l’ancien monorepo. Les dépendances de test sur NovaFS restent locales. MIT et MPL-2.0 conservent leurs périmètres.

Pour changer de version, revoir le nouveau commit et son contenu, renouveler les trois identifiants du verrou et comparer un assemblage neuf sur les deux architectures. Ne jamais suivre automatiquement une branche mobile.
