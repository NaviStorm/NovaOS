# Prochain essai soumis à décision · Proposed next trial

[FR](README.md) · [EN](README.en.md) · [Lecture des résultats / Interpreting results](preuve.md)

**A8 fermé.** Cette fiche ne donne aucune autorisation de préparer un support ou de démarrer. Aucun essai de ce candidat sur PC dans ce lot. / **A8 closed.** This checklist grants no permission to write media or boot. No physical trial of this candidate in this delivery.

## Préparation / Preparation

Depuis la racine du dépôt, sur le Mac de construction. Ces commandes vérifient l'archive sans toucher à une clé. / From the repository root on the build Mac. These commands check the archive without accessing a USB device.

```sh
set -eu
p=../OS-archives/v025-lecture-isolee/novaos-passif.img
test -f "$p" && test "$(stat -f %z "$p")" = 4005560320
printf '%s  %s\n' 668323329c3b28e3a227fbe0ffd3bd964879ffcc1df4cbb04507f69f785f9135 "$p" | shasum -a 256 -c -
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

Utiliser le lecteur de **cette révision**. L'enveloppe optique NVP2 reste identique. Le rapport enrichi `NovaOS/PCI/1+natif3` requiert un lecteur qui connaît ses nouveaux enregistrements. Les anciens rapports restent lisibles. Choisir une sortie privée neuve par démarrage. Pour plusieurs clichés d'une même planche, les passer ensemble. / Use **this revision** of the reader. The NVP2 wire format is unchanged. The expanded report needs the updated parser. Older reports remain readable. Use a fresh private output per boot. Pass multiple photographs of the same sheet together.

```sh
set -eu
F=novaOS/boot/collecte-pci
O="$(cd ../OS-build && pwd -P)/lecteurs-lecture-isolee"
# Une fois si le répertoire est absent / Once if absent
if test ! -e "$O"; then sh "$F/construire-lecteurs.sh" "$O"; fi
python3 -B "$F/photos.py" --lecteur "$O/lire-qr" --sortie "${RAPPORT_PRIVE:?}" "${PHOTO:?}"
```

## Relevé demandé et décision / Requested evidence and decision

- Sur les deux machines, conserver le choix de menu, la photo complète du verdict et les originaux des planches fixes. Aucun film. Exiger tous les indices, SHA correct, budget non épuisé et comparaison binaire brut/comprimé. En cas de différence garder chaque rapport et comparer les enregistrements par type et BDF. Les temps apparaissent à l'écran seulement. Les reporter s'ils sont visibles, sans démarrage supplémentaire. Un point d'interrogation indique une mesure indisponible. Zéro appel donne un temps nul sans observation matérielle.
- Sur Dynabook, relever séparément les quatre unités. Il manque spécifiquement le DWORD VER de FED90000. Photographier le couple brut en cas de refus. Relever sur FED91000 la racine, les indicateurs de traduction et IRQ, la portée TGP/xHCI, le partage avec le stockage et le premier refus de remise. Vérifier les deux unités iTBT. Conserver le refus si attribution ou stabilité échouent.
- Sur MSI, relever CAP et CTL des ports 00:1c.0 et .3 (DWORD +148 hex si lisible), le pont 00:01.0, le veto GM107, la portée ALX/xHCI et les deux verdicts. Un refus motivé reste un résultat exploitable.
- Exiger zéro pilote, zéro retrait incertain, 16 ou 21 fonctions selon la machine, arrêt local stable et aucune régression inexpliquée. Les nombres de retraits peuvent changer avec le regroupement. Éteindre manuellement après relevé et revenir volontairement à Windows. Soumettre les six résultats. Refuser toute intégration ou activation automatique.

- On both machines record the selected entry, full verdict and original still sheets. No video. Require complete indices, valid SHA, no exhausted budget and byte comparison across raw and compressed reports. Preserve differences and compare records by type and BDF. Record visible on-screen timings without a separate boot. Question marks mean unavailable. Zero calls provide no hardware observation.
- On Dynabook record each engine separately. The missing value is FED90000 VER. Photograph both raw samples on denial. Record FED91000 root presence, translation and interrupt indicators, TGP/xHCI scope, shared storage and first handover denial. Check both iTBT units. Retain denials on missing attribution or stability.
- On MSI record CAP and CTL for 00:1c.0 and .3 (DWORD +148 hex if available), bridge 00:01.0, GM107 veto, ALX/xHCI scope and both decisions. An explained denial is useful evidence.
- Require no driver, no uncertain removal, 16 or 21 functions respectively, stable local halt and no unexplained regression. Removal counts can change with batching. Power off manually after capture and return deliberately to Windows. Submit all six results. No automatic merge or activation.

## MSI · Lecture seule / Read only

Priorité à FED91000 puis FED90000. Pour chaque unité consigner base, admission ou premier motif précis, VER, état et stabilité si lus. Relever les deux fenêtres PEG, le contrôle de pont +3C, le mot réellement présent à +900 et la suite si accessibles. Ne jamais substituer la terminaison simulée. Avec VSEC opaque, même une lecture réussie exige veto matériel conservé, aucune remise USB et aucune activation. Une perte de preuve commune invalide les lectures. Le mode de secours brut peut produire davantage de pages. Photographier les planches fixes de chaque démarrage séparément.

Record FED91000 first and then FED90000, with base, outcome or first precise denial, VER, state and stability where observed. Record both PEG windows, bridge control +3C, actual +900 and subsequent entries when accessible. Never substitute the simulated terminator. With opaque VSEC the veto must remain even on successful observation, with no USB takeover or activation. Lost common evidence invalidates the observations. Raw fallback may use more pages. Photograph the fixed sheets separately per boot.
