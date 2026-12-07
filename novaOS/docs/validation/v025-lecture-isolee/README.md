# NovaOS v0.25.0 · Observer VT-d tout en maintenant le veto matériel

[English](README.en.md) · [Séquence Linux](linux.md) · [Preuve et chemin critique](preuve.md) · [Qualification](qualification.md) · [Reproduction](reproduire.md) · [Fiche opérateur](operateur.md)

**Candidat passif soumis à la MOE. A8 fermé.** Aucun démarrage physique de cette image, aucune écriture USB physique, aucune modification du BIOS ou de `main`. Aucune qualification d'Ethernet physique.

## Décision

Les deux chemins ont désormais des critères distincts. Le noyau peut lire une unité lorsque la route CPU exclut la feuille opaque et que toutes les preuves locales de l'unité tiennent. Le refus GPU reste opposable à toute remise matérielle. Le test sur mémoire simulée passe de deux refus à deux lectures possibles pour les mêmes entrées complétées. La preuve tombe dès que la route devient ambiguë.

| Question MSI | Réponse établie |
|---|---|
| Pourquoi Linux peut-il lire les unités ? | Il utilise DMAR très tôt, avant le pilote graphique. Il peut ensuite programmer les redirections ACS, constituer les groupes et installer ses tables. L'usage réel de la traduction sur ce MSI sous Linux reste inconnu. |
| Que prouve le dernier relevé physique ? | FED90000 est déclarée pour l'iGPU. FED91000 couvre les quinze autres fonctions dont ALX, xHCI, SATA et le GPU discret. Les deux lectures ont été refusées sur `4f137611`. |
| Que manque-t-il ? | Contrôle actuel du pont, terminaison PCIe réelle à partir de +900, stabilité des fenêtres, titres et registres par unité. Pour ACS sur A110/A113, CAP=000F mais le vrai CTL à +148 reste inconnu. |
| Quand activer ? | Après preuves distinctes de propriété, séparation ou arrêt des demandeurs liés, isolation et révocation DMA/IRQ, protection du stockage et décision MOE. Aucune activation par simple succès de lecture. |

## Candidat commun au MSI et au Dynabook

Une seule image x86_64 de **4 005 560 320 octets**, deux constructions identiques. Archive privée à côté du dépôt, `OS-archives/v025-lecture-isolee/novaos-passif.img`. SHA-256 intégral

```text
668323329c3b28e3a227fbe0ffd3bd964879ffcc1df4cbb04507f69f785f9135
```

Le précédent candidat `99d5bb00` reste archivé. Aucun essai intermédiaire requis. La [dernière validation physique communiquée](../v025-confinement/materiel.md) porte sur `4f137611`. Pour cette nouvelle image, soumettre ensemble les trois entrées sur chaque PC, après autorisation. Conserver les photographies fixes et utiliser le lecteur de cette révision. Sur le Dynabook, vérifier en priorité FED91000 et le mot VER de FED90000.

[Construction et révisions](construction.json) · [Sources vérifiées](sources.md) · [Simulation uniquement](peg-simulation.bin) · [Empreintes des preuves](SHA256SUMS)
