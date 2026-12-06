> [Original / original](https://github.com/NaviStorm/NovaOS/blob/4489e7b1ba67b9b61fd5ced264c0ab71a651b5c4/novaOS/docs/validation/v025-delegation-ethernet/capacites.md). Archive documentaire. Commandes, empreintes et résultats se rapportent au dépôt source. Documentation snapshot. Commands, checksums and results refer to the source tree. A8 fermé / closed.

# Identifiants étendus PCIe · PCIe extended IDs

[Lecture et limites / Key and scope](catalogue.md) · [TSV](https://github.com/NaviStorm/NovaOS/blob/4489e7b1ba67b9b61fd5ced264c0ab71a651b5c4/novaOS/boot/preparation-a8/rejeu_bar/capacites.tsv) · [Sources](references.md)

| ID | Nom / Name | Fam. | Doc. | Analyse / Parser | Décision / Policy | FR | EN |
|---|---|---|---|---|---|---|---|
| 0000 | Null | I | 0..15 | 0,1 | H | Version libre selon la norme, lecteur limité à 0 et 1 | Any version by specification, reader restricted to 0 and 1 |
| 0001 | AER | IS | 1,2,3 | 1,2 | B | Réserver racine et préfixe selon capacités, sans journal Flit | Bound root and prefix fields, exclude Flit logging |
| 0002 | VC | T | 1 | 1 | V | Sans MFVC sur ce périphérique | No device MFVC |
| 0003 | DSN | I | 1 | 1 | B | Réserver sans lire le numéro | Reserve serial, never read it |
| 0004 | Power Budgeting | P | 1 | 1 | B | Aucune sélection de donnée | No data selection |
| 0005 | RCLD | R | 1 | 1 | X | Liens, exclure les pages RCRB sans suivre | Bound links, exclude RCRB pages without following |
| 0006 | RCILC | T | 1 | 1 | B | Contrôle et statut internes | Internal link control and status |
| 0007 | RCEC Association | IQ | 1,2 | 1,2 | B | Bitmap et bus supplémentaires en v2 | Bitmap and extra buses in v2 |
| 0008 | MFVC | T | 1 | 1 | V | Fonction zéro multifonction | Multifunction function zero |
| 0009 | VC with MFVC | T | 1 | 1 | V | Exiger MFVC sur zéro | Require MFVC on zero |
| 000a | RCRB Header | R | 1 | - | F | Autre espace de registres | Different register space |
| 000b | VSEC | OR | 1 | 1 | X | Seulement DevIdle documenté et borné | Only bounded documented DevIdle |
| 000c | CAC | OS | ? | - | F | Ancien TCS retiré | Obsolete TCS |
| 000d | ACS | SD | 1 | 1 | B | Vecteur de contrôle borné, isolation distincte | Bound control vector, separate isolation |
| 000e | ARI | D | 1 | 1 | B | Aucun routage aval ARI admis | No downstream ARI forwarding admitted |
| 000f | ATS | DS | 1 | 1 | B | Aucune délégation de traduction | No translation grant |
| 0010 | SR-IOV | RDQ | 1 | 1 | X | PF inactive et réservations VF établies | Inactive PF profile with proven VF reservations |
| 0011 | MR-IOV | RD | ? | - | F | Plusieurs racines | Multiple roots |
| 0012 | Multicast | TR | 1 | - | F | Redirections non bornées | Unbounded redirections |
| 0013 | PRI | DQ | 1 | 1 | B | Aucune demande de page | No page requests |
| 0014 | AMD reservation | O | n/a | - | F | Affectation réservée | Reserved assignment |
| 0015 | Resizable BAR | R | 1 | 1 | X | Taille actuelle et titre concordants | Current size must match title |
| 0016 | DPA | P | 1 | 1 | B | Compter les sous-états | Count substates |
| 0017 | TPH Requester | TDQ | 1 | 1 | B | Borner la table locale, ne pas suivre MSI-X | Bound local table, never follow MSI-X |
| 0018 | LTR | P | 1 | 1 | B | Tolérance de latence | Latency tolerance |
| 0019 | Secondary PCIe | T | 1 | 1 | B | Largeur maximale du lien | Maximum link width |
| 001a | PMUX | TR | ? | - | F | Multiplexage non attribué | Unattributed multiplexing |
| 001b | PASID | DS | 1 | 1 | B | Aucun espace délégué | No delegated address space |
| 001c | LN Requester | TQ | 1 | - | F | Notifications non analysées | Notifications not analysed |
| 001d | DPC | SQ | 1 | 1 | B | Taille selon support FLIT, journal jamais lu, suffixe opaque Intel sous conditions | Size gated by FLIT support, no log reads, conditional opaque Intel tail |
| 001e | L1 PM Substates | P | 1,2 | 1 | B | v2 avec statut refusée, aucune transition | Reject v2 with status, no power transition |
| 001f | PTM | I | 1 | 1 | B | Aucune synchronisation | No synchronisation |
| 0020 | M-PCIe | T | ? | - | F | Transport M-PHY | M-PHY transport |
| 0021 | FRS Queuing | IQ | 1 | - | F | File non analysée | Queue not analysed |
| 0022 | Readiness Time Reporting | I | 1 | 1 | B | Deux mots de délai | Two timing words |
| 0023 | DVSEC | OR | 1 | 1 | F | Enveloppe et désignation seulement, aucun corps admis | Envelope and designation only, no accepted payload |
| 0024 | VF Resizable BAR | R | 1 | 1 | X | Lier au SR-IOV de cette PF | Bind to this PF's SR-IOV |
| 0025 | Data Link Feature | T | 1 | 1 | B | Deux mots après en-tête | Two words after header |
| 0026 | Physical Layer 16 GT/s | T | 1 | 1 | B | Bornes par voie | Per-lane bounds |
| 0027 | Lane Margining | T | 1 | 1 | B | Réserver les voies sans lancer de mesure | Reserve lanes without measurements |
| 0028 | Hierarchy ID | I | 1 | - | F | Hiérarchie non analysée | Unparsed hierarchy |
| 0029 | NPEM | IQ | 1 | - | F | Gestion du boîtier | Enclosure management |
| 002a | Physical Layer 32 GT/s | T | 1 | 1 | B | Bornes par voie | Per-lane bounds |
| 002b | Alternate Protocol | TR | 1 | - | F | Route alternative inconnue | Unknown alternate route |
| 002c | SFI | SO | 1 | - | F | Médiation du firmware | Firmware intermediary |
| 002d | Shadow Functions | RD | 1 | - | F | Identités supplémentaires | Additional identities |
| 002e | DOE | SO | 1,2 | - | F | Aucune lecture de boîte de données | No mailbox reads |
| 002f | Device 3 | TI | 1 | - | F | Contrôles supplémentaires | Extra controls |
| 0030 | IDE | S | 1 | - | F | Chiffrement de lien non qualifié | Unqualified link encryption |
| 0031 | Physical Layer 64 GT/s | T | 1 | - | F | Géométrie non qualifiée | Unqualified layout |
| 0032 | Flit Logging | I | 1 | - | F | Journal non analysé | Unparsed log |
| 0033 | Flit Performance Measurement | I | 1 | - | F | Compteurs non analysés | Unparsed counters |
| 0034 | Flit Error Injection | S | 1 | - | F | Injection interdite | Injection forbidden |
| 0035 | Streamlined VC | T | ? | - | F | Format distinct de VC classique | Distinct from classic VC |
| 0036 | MMIO Register Block Locator | R | ? | - | F | Localisateur non attribué | Unattributed locator |
| 0037 | NOP Flit | T | ? | - | F | Format non analysé | Unparsed format |
| 0038 | Scalable IOV | RDQ | ? | - | F | Identités et ressources supplémentaires | Additional identities and resources |
| 0039 | Physical Layer 128 GT/s | T | 1 | - | F | Géométrie non qualifiée | Unqualified layout |
| 003a | Captured Data | I | ? | - | F | Contenu non lu | Payload not read |
