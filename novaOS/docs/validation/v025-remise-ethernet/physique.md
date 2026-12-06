# Clôture physique passive du 6 décembre 2026

[English](physical.md) · [Comparaison Linux](linux.md) · [Solution à arbitrer](strategie.md) · [Empreintes](preuves-physiques.json) · [Reproduction](relecture-physique.md)

**Six succès confirmés par la MOA. Aucune régression visible.** La condition de démarrage préalable à la fusion est satisfaite. La décision de fusion reste à la MOE. A8 fermé. Aucun échange Ethernet physique.

* Git `03dfee8f0aca644e2e1f4aa158b734be9ac60ec1`
* SHA-256 `2ad2632e149232cf88723e0bd3e1388b7161437a272aba1d23af9283ff9dde7f`

| PC | STANDARD | Zstd | Brut / Raw | PCIe | VT-d | Retraits / Removals |
|---|---|---|---|---|---|---|
| MSI GE62 6QC | 5728 | 5729 · 3/3 | 5730 · 21/21 | 16/16 | 2/2 | 4 999 |
| Dynabook TECRA A50-J | 5731 | 5732 · 3/3 | 5734 · 26/26 | 21/21 | 4/4 | 8 860 |

| PC | Zstd → NVPCID01 (octets / bytes) | SHA-256 NVPCID01 |
|---|---:|---|
| MSI | 4 231 → 16 369 | `3f7edcfead95ccf2adcff815226bb607e4474f0e4e259b36e0412f64733bf925` |
| Dynabook | 5 167 → 20 773 | `8e18d3b1f909de71c012ce5d9b1ee33e78ac859c3d0715823defb5aa749a2edd` |

Les numéros désignent les originaux IMG_….HEIC. Les quatre pieds optiques indiquent le succès, avec le bord gauche partiellement coupé sur certaines prises. Les deux écrans STANDARD donnent le verdict passif, zéro pilote actif et aucun DMA attribué. Les deux relevés de chaque PC concordent avec sa synthèse sur les champs communs. Aucun retrait incertain. Les 53 indices attendus sont présents une seule fois par planche. Longueurs, décompression, empreinte embarquée, structure, partie EFI et absence d’épuisement du budget vérifiées. Les deux reconstructions par PC sont identiques octet par octet. Les durées et l’encodage des écrans peuvent différer hors du rapport.

Image archivée de 4 005 560 320 octets relue intégralement. Le lien des photos à cette image repose sur la MOA. Identité de la clé, relecture du support physique et retour Windows non communiqués. Originaux et rapports complets conservés en privé. Les essais de laboratoire du [même binaire](README.md) restent applicables. Aucun nouveau démarrage, aucune nouvelle image, aucun changement fonctionnel.

## Preuve SMP

Le [chemin exécuté](../../../kernel/src/main.rs#L147) et le [contrôle terminal](../../../kernel/src/admission_a8.rs#L1107) imposent pour les six succès tous les bits ONLINE des CPU découverts, étape de calibrage 5, erreur 0, au moins deux IRQ locales puis retour à ONLINE=1 après stationnement. Voir les [acquittements des secondaires](../../../kernel/src/sched/mod.rs#L649). Sur 5728, l’IRQ dépasse l’ancien seuil R05 à **34 365 628 190 cycles**, dernier retrait 4 742, puis le total atteint 4 999. Ce compteur ne mesure pas le délai de l’ancien incident.

Les pages visibles sont 2/3 et 3/4. Aucun relevé direct du nombre de CPU, du masque initial ni du nombre exact d’IRQ. Les effectifs historiques 4 et 8 donneraient 000F et 00FF s’ils étaient inchangés. Les QR ne contiennent pas ces compteurs. Le [test distinct des travailleurs](../../../kernel/src/main.rs#L333) n’est pas exécuté. Aucun masque ARRIVED ou DONE à certifier.

## Effet des nouvelles observations

Le type 17 établit deux refus précis. Sur MSI, le veto GM107 empêche la lecture du BAR ALX. Sur Dynabook, la configuration TGP est lisible mais la fenêtre PI empêche la lecture du MAC. Trois retraits supplémentaires par rapport à R05 ne prouvent aucune lecture du BAR. Les six unités sont lisibles par le CPU. FSTS nul aux instants observés ne démontre aucun drainage. Racines préservées par le chemin passif. Aucun accès aux tables héritées ni preuve indépendante d’immuabilité de leur contenu.
