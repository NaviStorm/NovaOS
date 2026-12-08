# Assemblage hors ligne de NovaCoreUtils, NovaFS, NovaSDK, NovaKernel, NovaDrivers, NovaShell, NovaNet, NovaAuth et NovaKeyStore

[Consolidation, propriété de nova-cli et objets historiques](../consolidation/README.md)

[NovaKeyStore 09C](novakeystore/retrait/index.md) · [Contrat public FR](https://github.com/NaviStorm/NovaOS/blob/86942c20123ca37da584fd06e4e4466c6173f367/novaOS/docs/novakeystore/contrat.fr.md) · [EN](https://github.com/NaviStorm/NovaOS/blob/86942c20123ca37da584fd06e4e4466c6173f367/novaOS/docs/novakeystore/contrat.en.md) · [Verrou](../novakeystore.lock.json). Les deux contrats sont disponibles ensemble dans l’assemblage depuis le fournisseur privé. NovaSDK fournit la notice MIT. Pour les preuves antérieures, consulter le [guide 09B](https://github.com/NaviStorm/NovaOS/blob/86942c20123ca37da584fd06e4e4466c6173f367/components/raccordement/README.md).

Aux révisions 09B et 09C, la vérification des pages générées avec `--catalogue` échouait. Les rapports de ces révisions conservent cet échec. La consolidation a [corrigé le tri des éditions et les renvois au registre](../consolidation/catalogue.md). La [procédure de vérification](../consolidation/offline.md) contrôle les pages localement sans les publier sur GitHub Pages.

[NovaAuth 08C](novaauth/retrait/README.md) · [Verrou](../novaauth.lock.json) · [Rejeu](novaauth/retrait/replay.md) · [Index historique](novaauth/retrait/index.md). Créer un assemblage neuf à neuf fournisseurs. Seuls les objets verrouillés de NovaAuth fournissent les 113 chemins retirés. Garder les sorties Cargo et Python hors du répertoire partagé. Pour les preuves et commandes à sept fournisseurs, ouvrir [la base 07C](https://github.com/NaviStorm/NovaOS/tree/af302a9b0b63df88b9b808914c21ad4ffd4691de/components/raccordement).

[NovaNet 07C](novanet/retrait/README.md) · [Verrou](../novanet.lock.json) · [Index historique](novanet/retrait/index.md) · [Contrôles](novanet/retrait/replay.md). Recréer les anciens assemblages. Les 71 chemins retirés du checkout proviennent de NovaNet dans l’assemblage. Les documents de campagne gardent leurs liens d’origine. Pour vérifier le manifeste 07B, consulter les [preuves et guides à leur révision](https://github.com/NaviStorm/NovaOS/tree/cebbfd50aafe000a883280943764f1b243cb7ea3/components/raccordement).

[NovaShell 06C](novashell/retrait/README.md) a retiré les 40 copies du shell. Pour consulter les preuves et les anciennes commandes à six fournisseurs, utiliser le [guide à sa révision historique](https://github.com/NaviStorm/NovaOS/blob/18148241348f8cff5bb464efe467b39a5eb64349/components/raccordement/README.md).

[Retrait NovaDrivers 05C](novadrivers/retrait/README.md) · [Index historique et liens corrigés](novadrivers/retrait/index.md) · [Verrou NovaDrivers](../novadrivers.lock.json). Les 165 chemins proviennent du dépôt verrouillé. La notice MIT commune vient du SDK. Recréer tout assemblage antérieur. Pour les preuves et les commandes de [05B](https://github.com/NaviStorm/NovaOS/tree/9ac2510853d98149863b2eb6079dd919a4e34ca8/components/raccordement/novadrivers), utiliser cette révision exacte.

[Retrait Kernel 04C et commandes 5I/5U/5W](novakernel/retrait/README.md) · [Index des pièces historiques](novakernel/retrait/historique.md) · [Verrou Kernel](../novakernel.lock.json). NovaKernel fournit les 252 fichiers. Pour rejouer [04B](https://github.com/NaviStorm/NovaOS/tree/05f1e7351da45de46abeb91574fc68f985ae815c/components/raccordement/novakernel), utiliser sa révision. Conserver localement la livraison, la projection et leur ascendance.

Recréer les assemblages antérieurs pour cette révision. Le contrôle vérifie désormais aussi le schéma et l’empreinte locale du reçu. Garder ensemble les deux fichiers cachés dans components. Une empreinte locale détecte une substitution accidentelle. La confiance repose toujours sur un espace privé et un seul écrivain.

[Retrait NovaSDK 03C, décisions et rejeu](novasdk/retrait/README.md). Les chemins relatifs du SDK, les contrats et les clients existent dans l’assemblage. Pour les commandes directes courantes, employer `python3 -B components/novacoreutils.py run -- commande arguments` dans cet arbre privé. Les anciennes recettes qui exportent Git exigent leur révision originale.

[English](README.en.md) · [NovaSDK 03B, preuves et limites](https://github.com/NaviStorm/NovaOS/blob/ee372d682aa18fe2322f0659c8d142e2ecc3adb9/components/raccordement/novasdk/README.md) · [Verrou SDK](../novasdk.lock.json) · [Qualification et inventaire](bilan.md) · [Verrou](../novacoreutils.lock.json)

NovaCoreUtils fournit les commandes migrées. Cette branche propose aussi le [raccordement NovaFS](novafs/README.md) par [verrou distinct](../novafs.lock.json). Le [bilan 01B](bilan.md) décrit la qualification antérieure. Le [lot 02C](novafs/retrait/README.md) retire la copie historique. Les commandes qui lisent `novaFS/` partent de l’assemblage. Les recettes figées gardent leur révision d’origine.

### Construction hors ligne

Partir de la racine de cette révision de NovaOS. Prévoir Python 3.12 ou ultérieur avec le filtre d’extraction `data`, Git, Make, Rust stable, les deux cibles bare metal et les dépendances Cargo déjà en cache. Les neuf dépôts Foundation doivent être disponibles localement avec les objets verrouillés. Les dépôts Foundation nus conviennent à l’assemblage. Après un clonage superficiel limité à main, CUT peut manquer. Toute récupération réseau préalable est une action explicite de l’opérateur.

```sh
set -eu
os=$(pwd -P)
utils=$(cd ../OS-Foundation/repos/NovaCoreUtils && pwd -P)
fs=$(cd ../OS-Foundation/repos/NovaFS && pwd -P)
sdk=$(cd ../OS-Foundation/repos/NovaSDK && pwd -P)
kernel=$(cd ../OS-Foundation/repos/NovaKernel && pwd -P)
drivers=$(cd ../OS-Foundation/repos/NovaDrivers && pwd -P)
shell_repo=$(cd ../OS-Foundation/repos/NovaShell && pwd -P)
net_repo=$(cd ../OS-Foundation/repos/NovaNet && pwd -P)
auth_repo=$(cd ../OS-Foundation/repos/NovaAuth && pwd -P)
keys_repo=$(cd ../OS-Foundation/repos/NovaKeyStore && pwd -P)
mkdir -p ../OS-build/assemblage
build=$(cd ../OS-build/assemblage && pwd -P)
work=$(mktemp -d "$build/assemblage.XXXXXXXX")
export CARGO_NET_OFFLINE=true CARGO_INCREMENTAL=0 PYTHONDONTWRITEBYTECODE=1
export TMPDIR="$work/" NOVAOS_TMPDIR="$work"
unset CARGO_TARGET_DIR
git rev-parse HEAD
python3 -B components/test_novacoreutils.py "$utils" "$work" --novafs "$fs" --novasdk "$sdk" --novakernel "$kernel" --novadrivers "$drivers" --novashell "$shell_repo" --novanet "$net_repo" --novaauth "$auth_repo" --novakeystore "$keys_repo"
make -C novaOS assemble COREUTILS_REPO="$utils" NOVAFS_REPO="$fs" NOVASDK_REPO="$sdk" NOVAKERNEL_REPO="$kernel" NOVADRIVERS_REPO="$drivers" NOVASHELL_REPO="$shell_repo" NOVANET_REPO="$net_repo" NOVAAUTH_REPO="$auth_repo" NOVAKEYSTORE_REPO="$keys_repo" ASSEMBLY="$work/os"
cd "$work/os"
make -C novaOS sources-check
# Registre sur macOS avec Apple Clang. Conserver Python 3.12+ pour les scripts.
py=$(command -v python3)
PATH="/usr/bin:$PATH" "$py" -B components/check_sdk_registry.py "$os"
make -j8 -C novaOS ARCH=aarch64 kernel
make -j8 -C novaOS ARCH=x86_64 kernel
```

Les variables de chemin peuvent désigner d’autres répertoires. Utiliser des chemins compatibles avec les anciens outils de liaison, sans espaces ni virgules. L’export prend les fichiers **committés** de HEAD. Les modifications locales restent sur place. La destination doit être neuve, hors des neuf dépôts. En cas d’échec, examiner le dossier incomplet et repartir dans un autre emplacement. Aucun écrasement ni mise à jour en place.

Pour reconstituer aussi les sources du laboratoire CUT, remplacer la commande `make ... assemble` par la première commande ci-dessous, avant de changer de répertoire. La seconde contrôle aussi CUT.

```sh
python3 -B "$os/components/novacoreutils.py" assemble "$utils" "$work/os" --novafs-repo "$fs" --novasdk-repo "$sdk" --novakernel-repo "$kernel" --novadrivers-repo "$drivers" --novashell-repo "$shell_repo" --novanet-repo "$net_repo" --novaauth-repo "$auth_repo" --novakeystore-repo "$keys_repo" --with-cut
python3 -B "$work/os/components/novacoreutils.py" check --with-cut
```

### Frontière de confiance

Le verrou revu dans NovaOS fixe pour chaque import le commit, l’arbre Git et une empreinte SHA-256 de la liste triée des chemins et empreintes de fichiers. Pour NovaFS, NovaSDK, NovaKernel, NovaDrivers, NovaShell, NovaNet, NovaAuth et NovaKeyStore, chaque entrée inclut également le mode Git. L’assembleur lit les objets locaux de ces commits avec les remplacements Git et les transports désactivés. Il ignore les modifications des checkouts Foundation. Il exclut les anciennes copies de l’export NovaOS et refuse liens, modes inattendus et contenus divergents. Le reçu local n’est écrit qu’après les contrôles. Il indique la provenance de construction et ne constitue pas une signature.

Les modèles `vi-memoire-test`, `materiel-modeles-test`, `mount-progress-test` et `instances-modele-test` contrôlent eux aussi les sources avant rustc. Les cibles Make `kernel`, `cli-image`, `threads-test`, `materiel-pilote-test` et `vtd-edu-test` exigent le reçu conforme au verrou et recalculent l’empreinte avant leur recette Cargo, même en parallèle. Un assemblage absent ou modifié bloque la construction. Pour une invocation directe actuelle, utiliser `python3 -B components/novacoreutils.py run -- commande arguments` à la racine de l’assemblage. Cargo seul n’appelle pas cette porte Make. Protéger le répertoire contre les modifications concurrentes. Une recette historique modifiant les sources doit rester sur sa révision instrumentée et déclarer son écart.

Le flux est à sens unique. NovaOS importe les sources des commandes et les compile dans son workspace `nova-cli` avec son propre verrou Cargo, ses bibliothèques, les sources et contrats importés de NovaSDK et son éditeur de liens. Le constructeur historique assemble les ELF avec le shell et les services. Il n’exécute ni le constructeur autonome de Foundation ni son pont de retour vers l’ancien monorepo. Le moteur unique provient du dépôt NovaFS. Les tests croisés retrouvent les modules du service par leurs chemins relatifs. MIT et MPL-2.0 conservent leurs périmètres.

Pour changer de version, revoir le nouveau commit et son contenu, renouveler tous les identifiants et manifestes concernés et comparer un assemblage neuf sur les deux architectures. Ne jamais suivre automatiquement une branche mobile.
