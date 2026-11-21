# OD — audit initial, incomplet — 21 novembre 2026

**État historique de l’audit initial.** Le développement ultérieur et le Mach-O
sont décrits dans [AVANCEMENT.md](AVANCEMENT.md). Les mentions d’absence de
code ci-dessous décrivent uniquement le commit initial.

Base distante vérifiée : a3efdbb70d652f2687e7bbf31e27872fbe05c3a1.
Branche : codex/od-natif-0240. Le checkout principal est préservé.

## Référence

Oracle /opt/homebrew/bin/god, GNU coreutils 9.12, SHA-256
d2a6fc516ec0745eded51099914c5ed51fd006c9251a086b90bf914611ace71d.
Dépôt officiel https://git.savannah.gnu.org/git/coreutils.git ; tag v9.12,
objet d71f03761e55d88272bbc3c04261b517a630210e, commit
c0f8514d989184921d9b12a4d103a7b23abc5af8.
Sources conservées localement dans build/od-reference/coreutils (ignorées).
Manuel officiel téléchargé dans build/od-reference/coreutils.html.
Empreintes calculées en lisant les fichiers : references.sha256.

Examen initial : table des options, aide, types et conversions de src/od.c ;
tests/od/od-float.sh et tests/od/od-multiple-t.sh. Les autres tests sont
inventoriés et empreintés mais leur analyse reste à faire. Le manuel téléchargé
reste à analyser. Ce relevé ne constitue pas la matrice exhaustive demandée.
Sources et tests GNU GPLv3+ : aucune copie incorporée dans un composant MIT.
Aucune dépendance de production choisie ou auditée à ce stade.

## Prérequis natif identifié

components/exec-client/README.md et src/io.rs décrivent le transport existant :
32 arguments UTF-8 maximum, 2 560 octets encodés. GNU accepte des opérandes
non UTF-8 sur macOS et des listes plus grandes. La compatibilité exhaustive
sur ces entrées nécessite un arbitrage distinct du lanceur/transport.
Aucun changement partagé effectué. Lecture stdin, fichiers et écriture des
flux sont disponibles ; leur qualification OD reste à réaliser.

## Couverture à développer

- Options A/j/N/t/v/S/w, leurs formes longues, endian, traditional, help/version.
- Formats traditionnels a/b/c/d/f/i/l/o/s/x, cumul et alignement.
- Types a/c/d/o/u/x/f, tailles numériques et C/S/I/L/F/D/H/B, suffixe z.
- Bases, suffixes multiplicateurs, offsets et labels historiques.
- Répétitions, chaînes terminées par NUL, limites, EOF partiels et multifichiers.
- Diagnostics, précédences, locales, erreurs E/S et fermeture précoce.

oracle-types-macos.json contient les sorties, erreurs et statuts de quinze
sondes GNU sur 32 octets nuls, LC_ALL=C. Il ne compare aucun binaire Nova.

## État réel

Aucun moteur OD, Mach-O ou ELF produit. Aucun test différentiel, fuzzing,
benchmark, essai QEMU ou lancement nsh exécuté. Aucune revendication de
performance ou de conformité. Aucun verrou de qualification acquis.
Les scripts tests-options-od.sh et benchmark-od.sh restent à développer.
Aucune archive de livraison ni publication. Ce commit conserve seulement
l'audit initial et les observations de l'oracle ; le mandat reste incomplet.
