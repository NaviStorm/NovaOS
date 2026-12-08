# Référence locale des API · Offline API reference

Les chemins `novaFS/…` des profils historiques `audit-cc4f800` sont relatifs à [leur arbre publié](https://github.com/NaviStorm/NovaOS/tree/cc4f80099881c580d7c8d3632b55a0ee641fa7be/novaFS). Le [registre actuel](registre.csv) désigne les preuves par révision. Voir les [contrôles et limites du lot 02C](../../../components/raccordement/novafs/retrait/README.md).

Resolve `novaFS/…` in historical `audit-cc4f800` profiles against [that edition](https://github.com/NaviStorm/NovaOS/tree/cc4f80099881c580d7c8d3632b55a0ee641fa7be/novaFS). The [current registry](registre.csv) pins the evidence. See [02C checks and limitations](../../../components/raccordement/novafs/retrait/README.en.md).

[Catalogue étendu et couverture](catalogue/inventaire-integral.fr.md) · [Expanded catalogue and coverage](catalogue/inventaire-integral.en.md)

Les deux accueils présentent le catalogue intégral. Le générateur compte une fois chaque identifiant et additionne les observations des fiches historiques et des collectes étendues. Les favoris des anciennes éditions conservent leur fiche, leur observation et leurs filtres. Le tableau de couverture ci-dessous décrit la livraison historique `8692d831`.

Both homepages open the full catalogue. The generator counts each identifier once and adds the observations in the historical entries and the expanded collections. Earlier bookmarks retain the entry, observation and filters. The coverage table below describes the historical release `8692d831`.

[Français — HTML](reference/index.html) · [English — HTML](reference/index.en.html) · [Manuel natif](reference/manuel.fr.md) · [Native manual](reference/manuel.en.md)

Le site et les manuels reproduisent le catalogue publié au commit `e64ab128`. Les opérations natives intégrées ultérieurement figurent dans le [registre courant](registre.csv) et ses [fiches FR/EN](fiches/). [Périmètres et unités](README.md)

The website and manuals reproduce the catalogue published at `e64ab128`. Later native operations are documented in the [current register](registre.csv) and its [French/English reference sheets](fiches/). [Scope and counting units](README.en.md)

## Consultation en français

Ouvrir `reference/index.html` dans un navigateur et conserver le dossier `reference/` entier pour le déplacer. La recherche accepte un nom ou un identifiant stable. L’index alphabétique classe les noms affichés. Les filtres fournisseur, système, composant, module, domaine, architecture et édition portent ensemble sur une même observation. Le lien d’un résultat ouvre précisément cette observation. Le sélecteur de la fiche donne accès aux autres éditions et architectures. Le changement de langue conserve la sélection.

Les fiches, la recherche, les exemples, les licences et les manuels fonctionnent sans serveur. JavaScript local est nécessaire pour les fiches HTML. Les références des éditeurs sont indiquées en clair et leur consultation en ligne est facultative. Chaque fiche présente les lacunes propres à l’observation choisie. Une version du SDK, du manuel fournisseur ou de la métadonnée garde son axe de version. Les retraits et les cibles planifiées restent consultables. Les indications d’implémentation et de qualification d’une API externe concernent son adaptation dans NovaOS.

## Reading in English

Open `reference/index.en.html` in a browser. Copy the entire `reference/` directory to move the documentation. Search by name or stable ID. The alphabetical index uses displayed names. Provider, system, component, module, domain, architecture and edition filters must all match the same observation. Following a result opens that observation. The entry selector lists other editions and architectures. Switching languages preserves the selection.

Entries, search, examples, licences and both manuals work without a server. HTML entries require local JavaScript. Official references remain visible offline and can optionally be opened online. Each entry lists the gaps for its selected observation. SDK editions, vendor manual releases and metadata versions retain their own version axes. Withdrawn entries and planned targets remain accessible. External implementation and qualification fields describe the corresponding NovaOS adapter.

## Couverture · Coverage

Base du catalogue / catalogue baseline · `d53030fd6349511f66208e7585a07aa1e30f1be4`.

| Mesure / Measure | Identifiants / IDs |
|---|---:|
| Fiches dans chaque langue / Entries in each language | 9 257 |
| API externes / External APIs | 8 778 |
| API natives dans chaque manuel / Native APIs in each manual | 479 |
| Signature ou déclaration / Signature or declaration | 7 985 |
| Description ou intitulé fonctionnel / Functional description or register summary | 197 |
| Paramètres ou entrées documentés / Documented parameters or inputs | 6 312 |
| Type, valeur de retour ou sorties / Return type, value or outputs | 6 050 |
| Informations sur les erreurs / Error information | 117 |
| Exemple issu d’une fiche, d’un témoin ou du SDK / Example from a reference sheet, workload or SDK | 24 |

Les 22 379 observations alimentent les deux éditions HTML. Les manuels reprennent leurs observations natives. Les 197 descriptions disponibles comprennent les intitulés bilingues des familles du registre natif. Pour chaque ligne du tableau, un identifiant compte une fois dès qu’au moins une de ses observations porte le champ. Une déclaration peut décrire un type, une constante ou une fonction. Une liste d’exports ABI et un numéro de message IPC sont rendus comme notations. Un type de retour documenté laisse ouverte la sémantique des valeurs lorsque la source l’omet. Les métadonnées, noms et déclarations conservent le texte de la source. Les résumés bilingues de portage sont identifiés séparément des descriptions fonctionnelles.

All 22,379 observations feed both HTML editions. The manuals include their native observations. The 197 available descriptions include bilingual family summaries from the native register. Each table row counts an ID once if any observation contains the field. Declarations can describe types, constants or functions. ABI exports and IPC message numbers are displayed as source notation. Documented return types can still lack value semantics. Metadata, names and declarations retain source wording. Bilingual porting notes are labelled separately from functional descriptions.

## Régénération et vérification · Regeneration and verification

Depuis la racine du dépôt / From the repository root, with Python 3.11+.

```sh
python3 -B novaOS/scripts/inventaire_externe/reference_api.py build
python3 -B novaOS/scripts/catalogue_api_externes.py
python3 -B novaOS/tests/reference_api.py -v
```

Le générateur lit le catalogue versionné, le registre, les fiches bilingues, les témoins et l’archive verrouillée du SDK. Les nouveaux identifiants entrent automatiquement dans l’index et les fiches. Les identifiants natifs entrent également dans les manuels. Le contrôle ordinaire du catalogue compare les sorties attendues aux octets distribués. `build --out DOSSIER` reconstruit une copie indépendante et `verify --out DOSSIER` la contrôle. Les deux langues partagent la feuille de style, le moteur de recherche et les lecteurs de fiches.

The generator reads the versioned catalogue, register, bilingual sheets, workloads and pinned SDK archive. New IDs enter the index and entries automatically. Native IDs also enter the manuals. The ordinary catalogue check compares the expected output with the distributed bytes. Use `build --out DIRECTORY` for an independent build and `verify --out DIRECTORY` to check it. Both languages share the stylesheet, search engine and entry readers.

### Qualification de la référence historique · Historical reference qualification

- Les huit contrôles documentaires rapprochent tous les identifiants et observations de la source, les ancres des manuels et les liens internes. Ils vérifient la parité FR/EN, les inconnues, les exemples, l’historique et l’arrivée d’une API fictive. Les 15 contrôles historiques du catalogue ont réussi. / Eight documentation checks reconcile every ID and observation with the source, verify manual anchors and internal links, and exercise language parity, unknowns, examples, history and a synthetic future ID. All 15 historical catalogue checks passed.
- Deux générations avec Python 3.15 et 3.12 ont produit les mêmes 273 fichiers, comparés par SHA-256. La distribution locale occupe 26 605 229 octets. / Two builds with Python 3.15 and 3.12 produced the same 273 files, compared by SHA-256. The local distribution contains 26,605,229 bytes.
- Chrome 157 sur macOS a ouvert les fichiers par `file:` avec le réseau désactivé. L’essai a exercé recherche, alphabet, pagination, cinq filtres combinés, absence de résultat, sélection historique, remplacement, exemple et bascule FR/EN. La trace du document contient zéro requête HTTP(S) et zéro exception JavaScript. / Chrome 157 on macOS opened the files over `file:` with networking disabled. The test exercised search, alphabet, pagination, five combined filters, empty results, historical selection, replacement, an example and language switching. The document trace contained zero HTTP(S) requests and zero JavaScript exceptions.
- La qualification porte sur les lecteurs et les données de référence. Les programmes témoins et les profils noyau/QEMU conservent leurs preuves d’origine. / Qualification covers the readers and reference data. Workload binaries and kernel/QEMU profiles retain their original evidence.

Le test navigateur utilise Node et Chromium déjà installés sur l’hôte. Définir `CHROMIUM` au chemin du binaire et `NOVAOS_TMPDIR` au répertoire temporaire de campagne. Le profil privé est supprimé à la fin de l’essai. / The browser test uses an existing host installation of Node and Chromium. Set `CHROMIUM` to the browser executable and `NOVAOS_TMPDIR` to the campaign’s temporary directory. The private profile is removed after the test.

```sh
node novaOS/tests/reference_api_navigateur.mjs
```


Après publication, le même parcours peut vérifier les deux accueils HTTPS de `docs.novaos.fr` et les favoris des éditions précédentes. Le mode par défaut continue à exercer les fichiers locaux hors connexion.

After deployment, the same browser checks both HTTPS entry points on `docs.novaos.fr` and bookmarks from previous releases. The default test still exercises local files offline.

```sh
node novaOS/tests/reference_api_navigateur.mjs --public
```
