# Protocole de la campagne terminée · Completed campaign procedure

[FR](README.md) · [EN](README.en.md) · [Lecture des résultats / Interpreting results](qualification.md)

**A8 fermé.** Les six essais sont terminés. Cette fiche historique ne donne aucune autorisation supplémentaire. [Résultats et portée réelle du contrôle SMP](physique.md). / **A8 closed.** All six trials are complete. This historical checklist grants no further permission. [Results and actual SMP coverage](physical.md).

## Préparation / Preparation

Depuis la racine du dépôt, sur le Mac de construction. Ces commandes vérifient l'archive sans toucher à une clé. / From the repository root on the build Mac. These commands check the archive without accessing a USB device.

```sh
set -eu
p=../OS-archives/v025-r05-msi/novaos-passif.img
test -f "$p" && test "$(stat -f %z "$p")" = 4005560320
printf '%s  %s\n' e4b568fcaa4b6bf960d6c04398a7d28a43cfcc818b69cc63f34f14ee5404a9b5 "$p" | shasum -a 256 -c -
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
O="$(cd ../OS-build && pwd -P)/lecteurs-r05-msi"
# Une fois si le répertoire est absent / Once if absent
if test ! -e "$O"; then sh "$F/construire-lecteurs.sh" "$O"; fi
python3 -B "$F/photos.py" --lecteur "$O/lire-qr" --sortie "${RAPPORT_PRIVE:?}" "${PHOTO:?}"
```

## Décision demandée à la MOE

Autoriser séparément la préparation de la clé et les six démarrages passifs. Photographier le mode et le verdict. Chronométrer, depuis « Ordonnanceur actif », le délai avant résultat. Conserver les pages QR complètes, vérifier leur SHA et comparer le contenu entre les deux modes d'une même machine. Examiner tout écart par type et BDF. Relever les temps inclusifs visibles en STANDARD.

- **MSI**. Exiger quatre CPU et le rendez-vous complet. Photographier la ligne « R05 ancien seuil » en STANDARD si présente, avec les cycles, le dernier retrait, les compteurs et les verdicts FED91000 et FED90000. Une IRQ au-delà de 2³⁵ cycles pendant la progression atteste que l'ancien calcul aurait expiré sur ce nouveau parcours. En son absence, garder l'origine physique ouverte. Conserver le veto matériel GM107 même si les lectures sont attribuées. Un refus de lecture motivé reste un obstacle à examiner.
- **Dynabook**. Exiger huit CPU, les quatre lectures et leurs versions brutes. Attendre 10 hexadécimal sur FED91000, FED84000 et FED85000, 40 sur FED90000. Vérifier les fonctions inventoriées et les éventuels écarts entre modes.
- **Les deux**. Verdict passif, zéro retrait incertain et zéro pilote actif. En cas de R05, arrêter le parcours et photographier le bas de l'écran avec cause, retrait, cycles depuis l'entrée BSP, vecteur et PC ou fichier et ligne si disponibles. Conserver l'image exacte pour la résolution des symboles. Un arrêt empêchant le traitement de faute ou l'accès à la console peut empêcher cet affichage.

La fusion exige les six succès, l'examen de la cause et la décision MOE. Toute activation exige un autre accord.

## Decision requested from MOE

Seek separate approval for media preparation and six passive boots. Photograph the mode and verdict. Time the interval from “Ordonnanceur actif” to the result. Keep complete QR sheets, verify their hashes and compare decoded contents across the two optical modes per machine. Investigate differences by record type and BDF. Record inclusive timings visible in STANDARD.

- **MSI**. Require four CPUs and complete rendezvous. Capture the “R05 ancien seuil” line in STANDARD when available, cycles, last withdrawal, counters and the two FED91000/FED90000 decisions. An interrupt after 2³⁵ cycles while progressing establishes that the former decision would have expired on this new run. Without that witness keep physical attribution open. Retain the GM107 device veto even on successful reads. Investigate any justified read refusal.
- **Dynabook**. Require eight CPUs and four passive reads. Expect raw versions 0x10 on FED91000, FED84000 and FED85000, and 0x40 on FED90000. Check inventory completeness and any cross-mode discrepancies.
- **Both**. Require a passive verdict, zero uncertain withdrawals and zero active drivers. On R05 stop the run and photograph the lower lines including reason, last withdrawal, BSP elapsed cycles, vector and PC or file and line when available. Retain the exact image for symbol lookup. A fault disabling exception delivery or display can prevent reporting.

Integration requires six successes, causal review and MOE approval. Activation requires separate consent.
