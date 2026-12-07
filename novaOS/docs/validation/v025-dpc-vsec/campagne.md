# Fiche opérateur · Operator record

**Quatre démarrages passifs en attente de décision MOE. A8 réseau fermé.** Four passive boots await approval. Physical networking remains closed.

Image x86_64 commune / shared image `novaos-passif.img`, 4 005 560 320 octets / bytes. SHA-256 intégral / full digest

```text
fa8940c9962d0048f68580106bce46b9dea74eece9cefec3d86a1b502ecde441
```

## Préparation sur macOS · macOS preparation

Ne procéder qu'après accord distinct. Depuis la racine du dépôt, identifier visuellement la Kingston dédiée, vérifier sa capacité et l'empreinte du fichier. Une différence arrête la procédure. Conserver les réglages, clés et protections du propriétaire. Ne brancher aucun câble réseau. Une éventuelle préparation du support relève de l'opérateur autorisé. Les commandes ci-dessous lisent le fichier privé, sans écriture sur la clé.

Proceed only after separate approval. From the repository root, identify the dedicated Kingston, verify capacity and file digest. Stop on mismatch. Retain owner settings, keys and protections. Leave networking disconnected. Only an authorized operator may prepare the medium. These checks read the private image without writing the stick.

```sh
(
  set -eu
  cd ../OS-archives/v025-dpc-vsec
  test "$(stat -f %z novaos-passif.img)" = 4005560320
  printf '%s  novaos-passif.img\n' 'fa8940c9962d0048f68580106bce46b9dea74eece9cefec3d86a1b502ecde441' | shasum -a 256 -c -
)
```

Utiliser le menu UEFI ponctuel. Photographier l'entrée choisie et l'écran final portant le mode. STANDARD est la première entrée `NovaOS diagnostic passif`. Pour la seconde, `NovaOS diagnostic passif + collecte QR`, commencer l'enregistrement **avant** de sélectionner l'entrée. Filmer l'intégralité du défilement jusqu'au verdict, écran net et fixe. Conserver les photos finales même si l'export est incomplet. Après arrêt local, éteindre manuellement, retirer la clé hors tension et ne redémarrer Windows que volontairement. En cas de repli involontaire, changement de protection demandé, blocage ou activité inattendue, arrêter la série et consigner le dernier état. Les accès firmware antérieurs restent possibles.

Use the one-time UEFI menu. Photograph selection and final mode. STANDARD is the first entry above. For QR, start recording **before** selecting the second entry and capture every page through the verdict in focus. Keep the final photos even if export fails. After local halt, power off manually, remove the stick while powered down and return to Windows deliberately. Stop the series and record the last state on unexpected fallback, requested protection change, stall or unexpected activity. Earlier firmware access remains possible.

## Quatre lignes à remplir · Four records to complete

Recopier le SHA complet sur **chaque** fiche avec date, support, machine, état Secure Boot observé, entrée choisie et mode affiché. Identifier les fichiers par ligne. Distinguer vérifié, omis, non communiqué, non observé et refusé. La relecture du support et le retour Windows sont facultatifs. Le SHA du flux QR identifie le relevé de ce démarrage. Consigner séparément le SHA de l'image.

Copy the full image digest to **each** record with date, medium, machine, observed Secure Boot state, selected entry and displayed mode. Label files by row. Distinguish verified, omitted, unknown, unobserved and rejected. Media readback and Windows return are optional. Record the QR stream hash separately from the image hash.

| Essai / Run | Mode | SHA image, clé / medium | FED91000 | FED90000 | FED84000 | FED85000 | Autres / Other |
|---|---|---|---|---|---|---|---|
| MSI-S | STANDARD | … | … | … | — | — | … |
| MSI-Q | QR | … | … | … | — | — | … |
| DYN-S | STANDARD | … | … | … | … | … | … |
| DYN-Q | QR | … | … | … | … | … | … |

* Relever **toutes** les déclarations, même différentes de cette grille. Pour chaque unité consigner accord de décodage, attribution passive, registres effectivement visibles ou motif exact. Priorité à FED91000. Noter fonctions observées/attendues, BDF et mots de chaque refus, fonctions sans observation, éventuel arrêt de parcours, compteurs de retrait, pilotes et verdict. Sur QR relever aussi nombre de pages, SHA et éventuel repli EFI seul.
* MSI, confirmer le refus VSEC et relever la suite accessible, notamment ALX 03:00.0. Ne pas tenter de lire le corps. Dynabook, relever identité, Flags, +a00, +a04, taille annoncée, fin d'exclusion et motif. Vérifier VC du NVMe 58:00.0 à +150 et la suite à +260 seulement si accessibles. Relever aussi les deux exclusions Serial IO et TGP 00:1f.6. Conserver chaque divergence entre les modes.
* Un diagnostic exploitable atteint le verdict passif avec zéro pilote actif, aucun retrait incertain, sans écriture NovaOS ni reprogrammation. Séparer le résultat de collecte, l'attribution de chaque unité et la qualification Ethernet. Un refus bien documenté reste un refus. Une photo seule ne mesure ni DMA ni E/S. Aucun démarrage actif, aucune fusion sur cette seule fiche.

* Record every actual declaration, including deviations. For each unit record decoder match, passive attribution, visible registers or exact refusal, starting with FED91000. Count observed/expected functions, record BDF and words for all failures, missing observations, traversal stop, teardown counts, drivers and final outcome. For QR add page count, hash and any EFI-only fallback.
* On MSI check VSEC rejection and accessible later functions including ALX 03:00.0. Leave the payload untouched. On Dynabook record identity, Flags, +a00, +a04, reported size, exclusion end and any refusal. Check NVMe 58:00.0 VC at +150 and the +260 successor if accessible, both Serial IO exclusions and TGP 00:1f.6. Preserve differences between modes.
* A useful diagnostic reaches the passive verdict with zero active drivers, no uncertain unmap and no NovaOS writes or reprogramming. Score collection, each unit and Ethernet separately. A documented rejection remains a rejection. A photo cannot measure DMA or I/O. This sheet authorizes neither active boot nor integration.

## Récupération privée · Private recovery

[Format du rapport, statuts et restitution du préfixe EFI / Report format, states and EFI prefix recovery](format.md)

Sur macOS avec Xcode, depuis le dépôt, définir `FILM` (chemin absolu du film) et `ESSAI` (MSI-Q ou DYN-Q). Un répertoire neuf par démarrage. Le lecteur accepte aussi plusieurs photographies. Ne jamais mélanger les démarrages ni publier les données brutes. Une page manquante, un doublon contradictoire ou un SHA divergent invalide le flux. Rechercher d'abord les images manquantes dans le même film. Le champ `schema` attendu est `NovaOS/PCI/1+natif1`. Un relevé EFI seul reste utile mais incomplet.

On macOS with Xcode, set `FILM` to the absolute movie path and `ESSAI` to MSI-Q or DYN-Q. Use a fresh directory per boot. Multiple stills are also accepted. Keep raw records private and separate. Missing pages, conflicting duplicates or digest mismatch invalidate the stream. Recover missing frames from the same recording first. Expect the schema above. EFI-only evidence is partial.

```sh
(
  set -eu
  umask 077
  case "$ESSAI" in MSI-Q|DYN-Q) ;; *) exit 2 ;; esac
  test -f "$FILM"
  F=novaOS/boot/collecte-pci
  B=../OS-build/v025-lecture-qr
  O=../OS-archives/v025-dpc-vsec/"$ESSAI"
  mkdir "$O"
  mkdir -p "$B"
  xcrun swiftc -module-cache-path "$B/cache" "$F/lire-qr.swift" -o "$B/lire-qr"
  "$B/lire-qr" "$FILM" >"$O/pages.txt"
  python3 -B "$F/relire.py" "$O/rapport.json" <"$O/pages.txt"
  python3 -B "$F/relire.py" "$O/rapport.bin" --depuis-json "$O/rapport.json"
  shasum -a 256 "$O/rapport.bin"
  python3 -B - "$O/rapport.json" <<'PY'
import json,sys
d=json.load(open(sys.argv[1]))
print(d["schema"],d["sha256"],"EFI",d.get("sha256_efi"),"budget_epuise",d["budget_epuise"])
for r in d["enregistrements"]:
    if r["type"] in ("bilan_natif","fonction_native","unite_native"):
        print({k:v for k,v in r.items() if k!="brut"})
PY
)
```

Nettoyer les seuls intermédiaires de lecture après conservation des résultats. La fiche et les quatre résultats sont à soumettre à la MOE. Remove only the reader's temporary products after preserving results. Submit all four records to the engineering lead.
