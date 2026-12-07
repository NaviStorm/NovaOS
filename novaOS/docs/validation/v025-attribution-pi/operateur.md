# Prochain essai soumis à décision · Proposed next trial

[FR](README.md) · [EN](README.en.md) · [Lecture des résultats / Interpreting results](materiel.md)

**A8 fermé.** Cette fiche ne donne aucune autorisation de préparer un support ou de démarrer. Aucun essai de ce candidat sur PC dans ce lot. / **A8 closed.** This checklist grants no permission to write media or boot. No physical trial of this candidate in this delivery.

## Préparation / Preparation

Depuis la racine du dépôt, sur le Mac de construction. Ces commandes vérifient l'archive sans toucher à une clé. / From the repository root on the build Mac. These commands check the archive without accessing a USB device.

```sh
set -eu
p=../OS-archives/v025-attribution-pi/novaos-passif.img
test -f "$p" && test "$(stat -f %z "$p")" = 4005560320
printf '%s  %s\n' 4f137611c538f00e427e73c88cae11fe36476df90d67fe7eb37d32cd306e4676 "$p" | shasum -a 256 -c -
```

Après accord distinct seulement, identifier la Kingston dédiée de même taille, vérifier la sauvegarde et la possibilité de récupération Windows. Employer la procédure de préparation déjà validée. Ne modifier ni clés, ni paramètres UEFI, ni protections Windows. Utiliser le menu ponctuel. Interrompre en cas d'identité ou de taille incertaine, refus de démarrage, récupération inattendue, régression R02/R05, retrait incertain ou activation signalée. Consigner les contrôles effectués ou omis, notamment relecture du support et retour Windows. Des lectures firmware, un éventuel repli et du DMA antérieur restent possibles.

Only after separate approval, identify the dedicated same-size Kingston and ensure Windows backup and recovery are available. Use the previously approved preparation procedure and one-time boot menu. Preserve firmware settings, keys and Windows protections. Stop for uncertain media identity or size, refused boot, unexpected recovery, R02/R05 regression, uncertain unmap or reported activation. Record performed and omitted checks including readback and Windows return. Firmware reads, fallback and early DMA remain possible.

## Six démarrages proposés / Six proposed boots

Sur chacun des deux PC, consigner le modèle, le SHA complet et le choix exact à chaque démarrage. Photographier l'écran fixe avec tous ses bords. Prendre des gros plans si nécessaire. Ne pas mélanger les pages de deux démarrages. Aucune vidéo. Après le verdict, extinction locale selon le scénario autorisé. Retour volontaire à Windows. / Record model, full image hash and exact choice for each boot on both PCs. Photograph the still display including all edges. Take close-ups if needed. Keep boots separate. No video. After the verdict, power off under the approved scenario and return to Windows deliberately.

| Menu | Vérifier / Check |
|---|---|
| NovaOS diagnostic passif | SMP, inventaire, retraits, premier refus et arrêt / SMP, inventory, unmaps, first refusal and halt |
| NovaOS diagnostic passif + collecte QR | Planche comprimée fixe, chaque symbole lisible / readable static compressed sheet |
| NovaOS diagnostic passif + QR brut sans compression | Planche brute et comparaison indépendante / raw sheet and independent comparison |

Utiliser le lecteur de **cette révision**. L'enveloppe optique NVP2 reste identique. Le rapport enrichi `NovaOS/PCI/1+natif2` requiert un lecteur qui connaît ses nouveaux enregistrements. Les anciens rapports restent lisibles. Choisir une sortie privée neuve par démarrage. Pour plusieurs clichés d'une même planche, les passer ensemble. / Use **this revision** of the reader. The NVP2 wire format is unchanged. The expanded report needs the updated parser. Older reports remain readable. Use a fresh private output per boot. Pass multiple photographs of the same sheet together.

```sh
set -eu
F=novaOS/boot/collecte-pci
O="$(cd ../OS-build && pwd -P)/lecteurs-pi"
# Une fois si le répertoire est absent / Once if absent
if test ! -e "$O"; then sh "$F/construire-lecteurs.sh" "$O"; fi
python3 -B "$F/photos.py" --lecteur "$O/lire-qr" --sortie "${RAPPORT_PRIVE:?}" "${PHOTO:?}"
```

**Critères.** Atteindre le verdict avec zéro pilote, aucun retrait incertain, toutes les fonctions attendues et aucun nouveau refus inexpliqué. Décoder tous les indices sans épuisement de budget, vérifier les SHA et expliquer toute différence entre démarrages, notamment une carte firmware variable. Noter par unité le décodeur, les deux lectures éventuelles, les exclusions, le code PI et le premier obstacle. Priorité FED91000. Sur Dynabook attendre 21 fonctions, DPC et VC franchis, quatre décisions distinctes. Relever le producteur MCH et le chemin du support parmi les deux xHCI. Sur MSI attendre 16 fonctions et deux refus NVIDIA si les mêmes observations persistent. Un rapport complet avec veto peut valider la collecte. Il laisse l'accès matériel refusé. Toute admission inattendue exige examen. Soumettre les résultats à la MOE avant intégration.

**Criteria.** Reach the verdict with zero active drivers, no uncertain unmap, complete function coverage and no unexplained new refusal. Recover every index within budget, check hashes and account for any differences between boots, including changing firmware maps. Record decoder, both readings when available, exclusions, PI code and first blocker per unit. Start with FED91000. Expect 21 functions on Dynabook, both DPC ports and VC passed, four unit decisions. Record the MCH allocator evidence and which xHCI is declared. On MSI expect 16 functions and two NVIDIA refusals if the evidence stays the same. A complete veto report can validate collection while access stays denied. Investigate any unexpected admission. Submit results before integration.
