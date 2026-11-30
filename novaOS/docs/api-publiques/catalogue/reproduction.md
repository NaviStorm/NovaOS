# Reproduction et portes de livraison · Reproduction and release gates

## Qualification du 29 novembre 2026 · Qualification on 29 November 2026

**20 contrôles sur 20** ont donné le résultat attendu à la révision `340d6a7da95d9226642c96ae11f1c21256b1ab55`. La recette inclut 15 tests du catalogue, cinq du registre transversal et neuf de l’ABI. Les témoins ont produit six succès et quatre refus attendus sur Darwin. Les deux refus de niveau commande portent sur la pré-stable sans corpus et une édition SDK inconnue. Les temps mesurés par contrôle, l’interpréteur et la réserve disque observée figurent dans le rapport structuré. [Résultats](qualification.json)

**All 20 checks** produced the expected outcome at the recorded revision. The suite includes 15 catalogue tests, five register tests and nine ABI tests. The Darwin workloads produced six successes and four expected refusals. The two command-level refusals cover a release without its historical corpus and an unknown SDK edition. Per-check wall time, interpreter and observed free disk space are recorded. [Evidence](qualification.json)

## Relecture locale · Offline inspection

Depuis la racine du dépôt, la relecture utilise uniquement la bibliothèque standard Python. Le verrou de 198 entrées contient URL, longueur et SHA-256. Les données publiques, témoins, licences et schémas sont couverts par `empreintes.json`. Les dénominateurs et les écarts sont conservés séparément par édition et module. La vérification Git attend le SHA complet de la dernière édition acceptée. Sur cette première livraison utiliser la référence de l’audit.

From the repository root, offline inspection needs only the Python standard library. The 198-entry lock records URL, length and SHA-256. The seal covers public data, workloads, notices and schemas. Keep each previous accepted Git revision as an immutable evidence anchor. The initial comparison uses the audit base.

```sh
catalogue=novaOS/scripts/inventaire_externe
python3 -B novaOS/scripts/catalogue_api_externes.py
python3 -B "$catalogue/controle.py" --against cc4f80099881c580d7c8d3632b55a0ee641fa7be
python3 -B novaOS/tests/cycles_catalogue.py -v
python3 -B novaOS/tests/registre_api_publiques.py -v
python3 -B novaOS/scripts/generate_abi.py --check
python3 -B novaOS/tests/abi_registre.py -v
```

## Reconstruction depuis les sources · Rebuilding from source

Appliquer les consignes du dépôt pour `NOVAOS_TMPDIR`, le temporaire de campagne et la réserve de 30 Gio. Utiliser un répertoire de cache dédié dans ce temporaire. Les sources marquées `authorized-local-copy` sont à fournir depuis des copies dont l’opérateur dispose des droits. Le mode fetch obtient les autres entrées, vérifie les empreintes, puis signale les sources à fournir. Les preuves locales peuvent aussi être vérifiées avec une collection intégralement fournie hors ligne. Un écart de hash sur une référence mobile exige un nouveau relevé et une nouvelle édition identifiée. [Conditions et mentions](licences/README.md)

Follow repository rules for `NOVAOS_TMPDIR`, campaign cleanup and the 30 GiB reserve. Use a dedicated input cache. Supply authorized inputs marked `authorized-local-copy` from the operator’s existing access. Fetch obtains other inputs, verifies hashes and reports any restricted inputs still needed. A complete authorized cache permits offline reconstruction. A changed mutable source must receive a new snapshot identity. [Input conditions](licences/README.md)

```sh
catalogue=novaOS/scripts/inventaire_externe
cache="$NOVAOS_TMPDIR/catalogue-api-sources"
python3 -B "$catalogue/collecte.py" fetch "$cache"
python3 -B "$catalogue/collecte.py" verify "$cache"
python3 -B "$catalogue/sdk_windows.py" verify "$cache"
python3 -B "$catalogue/natif.py" verify
RUSTDOC="$(rustup which rustdoc)" python3 -B "$catalogue/sdk_nova.py" verify
python3 -B "$catalogue/sdk_apple.py" verify "$cache"
for edition in 14.5 15.2 26.5; do
  python3 -B "$catalogue/sdk_apple.py" verify "$cache" \
    --sdk "/Library/Developer/CommandLineTools/SDKs/MacOSX${edition}.sdk" || break
done
RUSTC="$(rustup which rustc)" python3 -B "$catalogue/temoins.py"
```

Les cibles Rust requises sont `aarch64-unknown-none-softfloat`, `x86_64-unknown-none`, `aarch64-apple-darwin` et `x86_64-apple-darwin`. La liaison Darwin utilise les SDK Apple déjà installés. Les six exécutions des témoins exigent Darwin ARM64 avec Rosetta. Vérifier les empreintes de toutes les entrées transitives du SDK indiquées dans les preuves. Un même numéro de SDK peut désigner deux constructions différentes.

The native SDK collector compiles rustdoc metadata for both bare targets from the official archive. Darwin linkage needs installed SDKs and Apple clang. Executing both Darwin workload slices requires ARM64 and Rosetta. Check the recorded compiler and transitive SDK fingerprints when comparing environments.

| Contrôle / Check | Preuve observée / Observed evidence |
|---|---|
| Comparaison de sources / Source verification | Les modes `verify` reconstruisent et comparent les octets. Les certificats de distribution ou une signature physique restent hors de ce contrôle. / Verification rebuilds the data and compares exact bytes. These checks establish input identity within the catalogue. |
| Inventaires natifs / Native evidence | Quatre révisions Git, l’archive officielle nova-system 0.2.0 et deux documentations rustdoc générées hors ligne. / Four Git revisions, released SDK archive and two independently generated rustdoc target profiles. |
| Témoins / Workloads | Objets et exécutables Mach-O identifiés par architecture, imports contrôlés par nm, sorties vérifiées sur réussite et refus. / Architecture-checked Mach-O artifacts, object imports and successful/refused workload outcomes. |
| Dossiers WinMD / Windows metadata | Comparaison des index Learn avec toutes les assemblies du paquet, contrôles des tables, noms, portées et signatures. Les attributs de disponibilité par architecture restent à décoder. / Learn directories are joined against every packaged assembly. Per-ISA availability attributes remain an open scope. [Format ECMA-335](https://ecma-international.org/publications-and-standards/standards/ecma-335/) |
| Changements de périmètre / Scope drift | Le différentiel distingue module ajouté, module non recollecté, nouvelle observation, absence à examiner, modification de signature, contrainte, empreinte ou statut. / Diff reports scope drift, new observations, omissions for review and field changes. |

## Calendrier et corpus binaires · Calendar and binary corpus

Tous les composants actuels et futurs utilisent le même format de dossier. Le fichier `cycles-natifs.json` conserve les annonces, les dates de livraison étayées et la liste croissante des références binaires. Les dates calendaires sont en ISO 8601. Une annonce est reliée au TOML du registre public. La date promise et le retrait effectif sont contrôlés indépendamment. Un retrait anticipé exige la décision prévue par le contrat. À partir de 0.30.0, l’admission exige le maintien de chaque contrat binaire historique.

The same release dossier applies to all public components. The ledger retains notices, evidenced release dates and the ordered history of binary baselines. Notice and actual retirement dates are checked independently. The registry’s explicit MOA exception procedure applies. From 0.30.0 onward a source withdrawal still requires preservation of all older binary contracts.

| Objet du dossier / Dossier object | Données vérifiées / Checked data |
|---|---|
| `notices[]` | `id`, chemin `notice`, empreinte `notice_sha256`, `removal_planned`, `removed`, `removed_date`. Le TOML contient annonce, première échéance, remplacement et preuves FR/EN. / The hashed TOML binds the announcement, earliest retirement, replacement and paired notices. |
| `delivery_dates[]` | `version`, `date`, preuve publique contenant les mêmes valeurs. Autorise aussi les contrôles avant 0.30.0. / Dated evidence covers deliveries before the binary baseline as well. |
| `releases[]` | Version, date, copie du registre par identifiant et ISA (`register`), empreintes des images AArch64/x86_64, inventaire indépendant des paquets, contrats extraits, clients et traces de rejeu. Les artefacts sont référencés par `path` relatif à l’archive et `sha256`. / Versioned public register, immutable image and artifact descriptors, package scope, extracted contracts, client corpus and replay evidence. |
| `inventory`, `contracts` | Même ensemble de triplets composant, ISA et contrat versionné. Les identifiants `covers` doivent rendre compte de chaque interface du registre livré sur ses ISA. Les facettes décrivent encodage, disposition, appel, comportement et autorité. / The package and contract lists must reconcile and cover the versioned public register by ISA. Versioned facts cover encoding, layout, calling convention, behavior and authority. |
| `clients`, `replays` | Chaque surface est couverte sur son ISA. Le client historique garde ses octets ELF et ses oracles. Chaque image candidate doit avoir une trace liée aux empreintes de ce client et de l’image avec les résultats attendus. / Every historical client must have a matching replay, including error and capability outcomes described by the oracle. Older versions accumulate. |
| Autorité / Authority | L’équipe de livraison produit et approuve indépendamment l’inventaire, les clients, les références et les traces. Le vérificateur contrôle leur cohérence, leurs empreintes et la couverture. Les tests synthétiques du vérificateur ne remplacent pas une campagne d’exécution réelle. / The release authority owns provenance and the actual runs. The checker tests evidence integrity, coverage and comparisons. Synthetic verifier tests exercise the gate itself. |

```sh
python3 -B novaOS/scripts/inventaire_externe/controle.py --release 0.30.0
```

Dans l’état livré cette commande doit échouer avec `qualification binaire absente pour 0.30.0`. Lors d’une livraison, fournir le répertoire des pièces acceptées avec `--artifacts`. Une livraison officielle déclarée dans les manifestes de distribution déclenche également le contrôle. Les anciennes exécutions 0.1.0/0.2.0 sont conservées avec leur domaine de validité. [Preuve historique NovaOS](../../validation/compat-rust-sdk-v0.20.0.json)

The current expected result is refusal because a 0.30.0 baseline does not exist. Supply the approved evidence root with `--artifacts` for an actual release. Official distribution entries are also checked automatically. Historical SDK 0.1.0/0.2.0 runs retain their original qualification scope.

## Actualisation · Updates

1. Identifier l’édition et les droits, puis verrouiller octets, taille et référence. Établir le dénominateur avant le rapprochement. / Identify edition and rights, lock bytes, size and reference, establish the denominator.
2. Ajouter un nouveau profil ou une nouvelle édition. Pour le SDK NovaOS actuel la source est le manifeste 0.20.0. Conserver ses fichiers et donner au prochain SDK un nom d’instantané distinct. / Append profiles and editions. Preserve the current native SDK files and allocate a distinct snapshot name for its successor.
3. Régénérer avec `build` en worktree isolé, comparer les éditions et rattacher les différences sémantiques à des sources précises. Conserver les symboles retirés et les références immuables. / Rebuild in isolation, review version diffs and attribute semantic changes. Retain withdrawn records.
4. Exécuter `controle.py --seal --against SHA`, puis les modes `verify` et les tests avant commit. Archiver les preuves indispensables selon leurs droits. / Seal after review, reproduce from inputs, run tests, then commit. Archive essential evidence within its rights.
