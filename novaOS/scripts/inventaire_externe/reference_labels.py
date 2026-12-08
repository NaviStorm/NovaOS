"""Libellés des deux éditions de la référence locale."""
TEXT = {}


def labels(text):
    for line in text.strip().splitlines():
        key, fr, en = line.split("|")
        TEXT[key] = (fr, en)


labels("""
title|Référence des API|API reference
local|Documentation locale|Offline documentation
search|Rechercher un nom ou un identifiant|Search by name or identifier
system|Système ou plateforme|System or platform
component|Composant|Component
domain|Domaine|Domain
version|Source et édition|Source and edition
all|Tous|All
reset|Effacer les filtres|Clear filters
alphabet|Index alphabétique|Alphabetical index
results|Résultats|Results
previous|Précédent|Previous
next|Suivant|Next
page|Page|Page
of|sur|of
empty|Aucune API ne correspond aux critères.|No APIs match these filters.
manual|Manuel Markdown des API natives|Native API manual in Markdown
licences|Licences et provenance|Licences and provenance
back|Retour à l’index|Back to index
record|Observation|Observation
records|Observations par édition et architecture|Observations by edition and architecture
milestones|Jalons attestés dans les éditions recensées|Milestones evidenced across indexed editions
events|Événements commentés|Reviewed events
noneEvents|Aucun événement supplémentaire consigné.|No additional event recorded.
unknown|Non documenté dans le catalogue|Not documented in the catalogue
noargs|Aucun paramètre déclaré|No declared parameters
noerrors|Aucun code d’erreur énuméré|No error codes listed
missing|Informations non documentées pour cette observation|Information not documented for this observation
absent|Identifiant introuvable dans cette édition du catalogue.|Identifier not found in this catalogue edition.
unreadable|Fichier local illisible. Conserver le dossier de référence complet.|Local file unavailable. Keep the entire reference directory together.
loading|Chargement de la fiche…|Loading entry…
noscript|La recherche et les fiches HTML nécessitent JavaScript local. Le manuel natif est aussi disponible en Markdown.|Search and HTML entries require local JavaScript. The native manual is also available in Markdown.
guide|Filtrez les observations par édition. Le statut décrit les preuves de cette édition. Une cible planifiée et une disponibilité livrée ont des champs distincts.|Filter observations by edition. Status describes the evidence for that edition. Planned targets and delivered availability have separate fields.
indexed|identifiants|identifiers
native|API natives|Native APIs
observations|observations|observations
identity|Identification|Identity
contract|Contrat de l’interface|Interface contract
lifetime|Cycle de vie|Lifecycle
port|Correspondance avec NovaOS|NovaOS mapping
sources|Références et preuves|References and evidence
id|Identifiant stable|Stable identifier
symbol|Symbole public|Public symbol
platform|Système ou plateforme|System or platform
module|Module du catalogue|Catalogue module
library|Bibliothèque ou framework attesté|Documented library or framework
kind|Nature de l’entrée|Entry kind
architecture|Architectures du profil documenté|Architectures in the documented profile
edition_axis|Source de l’édition|Edition source
edition|Édition observée|Observed edition
status|Niveau de preuve de disponibilité|Availability evidence
declaration|Signature ou déclaration documentée|Documented signature or declaration
notation|Notation du catalogue ou du protocole|Catalogue or wire notation
description|Description fonctionnelle|Functional description
parameters|Paramètres ou entrées déclarés|Declared parameters or inputs
returns|Type, valeur de retour ou sorties documentées|Documented return type, value or outputs
errors|Codes d’erreur documentés|Documented error codes
example|Exemple d’utilisation|Usage example
example_source|Exemple du SDK distribué (source complète)|Released SDK example (full source)
availability|Profil et conditions de disponibilité|Availability profile and conditions
limits|Restrictions ou métadonnées de la source|Source restrictions or metadata
since|Disponibilité indiquée dans la fiche de référence|Availability stated on the reference sheet
lifecycle_axis|Axe de version du cycle de vie|Lifecycle version axis
introduced|Version d’introduction|Introduction version
first_available|Première disponibilité effective|First effective availability
stabilized|Version de stabilisation|Stabilization version
deprecated|Version de dépréciation|Deprecation version
deprecated_date|Date de dépréciation|Deprecation date
removal_planned|Version de suppression prévue|Planned removal version
removed|Version de suppression effective|Actual removal version
replacement|API de remplacement|Replacement API
planned_target|Cible planifiée|Planned target
lifecycle|État du cycle de vie|Lifecycle state
registry_only|Registre à la révision liée, sans fiche historique correspondante. Le statut de cette ligne ne date pas la disponibilité dans cette édition.|Registry at the linked revision, with no corresponding historical card. The row status does not establish availability in this edition.
native_ids|API native correspondante ou candidate|Corresponding or candidate native API
assessment|Équivalence évaluée|Equivalence assessment
difference|Différences du contrat de portage|Porting contract differences
implementation|Implémentation native ou de l’adaptateur NovaOS|NovaOS native or adapter implementation
qualification|Qualification native ou de l’adaptateur NovaOS|NovaOS native or adapter qualification
reference|Référence officielle|Official reference
evidence|Provenance de l’observation|Observation provenance
behavior_digest|Empreinte du comportement documenté|Documented behavior digest
authority|Autorité requise|Required authority
hardware|Matériel|Hardware
memory|Mémoire|Memory
ownership|Propriété des ressources|Resource ownership
concurrency|Concurrence|Concurrency
execution|Exécution|Execution
performance|Performances|Performance
deprecation|Avis de dépréciation|Deprecation notice
usage|Exemple du catalogue|Catalogue example
sourceText|Les déclarations et les métadonnées techniques conservent la langue de la source.|Declarations and technical metadata retain their source language.
""")

GROUPS = {
    "identity": "platform component module domain library kind architecture edition_axis edition status",
    "contract": "description symbol declaration notation parameters returns errors example example_source since authority hardware memory ownership concurrency execution performance availability limits",
    "lifetime": "lifecycle_axis introduced first_available stabilized deprecated deprecated_date removal_planned removed replacement planned_target lifecycle deprecation",
    "port": "native_ids assessment difference implementation qualification",
    "sources": "reference evidence behavior_digest",
}
GROUPS = {key: fields.split() for key, fields in GROUPS.items()}

# Terms outside this vocabulary retain their source spelling.
TERMS = {}
for line in """
documented|Documenté|Documented
documented-name-only|Nom seul documenté|Name only documented
linked|Liaison vérifiée|Link verified
abi-listed|Export recensé dans l’ABI|ABI export listed
manual-reference|Référence examinée manuellement|Manually reviewed reference
dispatched|Pris en charge par le répartiteur|Dispatched
delivered|Livré|Delivered
proposed|Proposé|Proposed
planned|Planifié|Planned
partial|Partiel|Partial
excluded|Exclu|Excluded
lab|Laboratoire|Laboratory
removed|Retiré|Removed
unimplemented|Non implémenté|Unimplemented
not-run|Non testé|Not tested
released-sdk|SDK distribué|Released SDK
historical-profile|Profil historique|Historical profile
historical-sdk|SDK historique|Historical SDK
historical-session|Session historique|Historical session
qemu-x86-lab|Laboratoire QEMU x86|QEMU x86 laboratory
unassessed|Non évalué|Unassessed
missing|Fonctionnalité manquante|Missing functionality
incompatible|Incompatible|Incompatible
adaptation|Adaptation nécessaire|Adaptation required
direct|Équivalence directe|Direct equivalence
cross-platform|Multiplateforme|Cross-platform
active|Actif|Active
deprecated|Déprécié|Deprecated
design|En conception|In design
experimental-unversioned|Expérimental sans version publiée|Experimental without a published version
prestable|Pré-stable|Pre-stable
sdk-declared|Déclaré dans le SDK|Declared in the SDK
unreviewed|Non examiné|Unreviewed
abi-export|Export ABI|ABI export
constant|Constante|Constant
contract|Contrat|Contract
field|Champ|Field
fn|Fonction Rust|Rust function
function|Fonction|Function
index-entry|Entrée d’index|Index entry
method|Méthode|Method
operator|Opérateur|Operator
property|Propriété|Property
protocol|Protocole|Protocol
struct|Structure|Structure
syscall|Appel système|System call
""".strip().splitlines():
    key, fr, en = line.split("|")
    TERMS[key] = (fr, en)
