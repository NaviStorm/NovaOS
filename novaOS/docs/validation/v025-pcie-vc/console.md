# Spleen à l'échelle native · Native Spleen

[FR](README.md) · [EN](README.en.md) · [Moteur / Renderer](../../../kernel/src/hardware/framebuffer/font.rs) · [Tests](../../../tests/console_rapport/tests.rs) · [Licence BSD-2-Clause](../../../licenses/Spleen.txt)

À 1 920 × 1 080, le tracé commun utilise les 8 × 16 pixels de chaque dessin Spleen, puis un pixel d'espacement horizontal et deux verticaux. Les cellules de 9 × 18 donnent 213 colonnes, 59 lignes utiles et le pied sur la 60e. Les trois pixels restants à droite gardent la couleur de fond. La page corrigée contient 27 961 pixels blancs et 2 045 639 pixels de fond #050C16, dont une marge droite intacte. Le pied contient 191 pixels blancs. Le rapport de luminance relative sRGB est de 19,61 pour 1. Cette mesure porte sur les couleurs numériques.

At 1,920 × 1,080 the shared renderer draws each native 8 × 16 Spleen bitmap with one horizontal and two vertical spacing pixels. The 9 × 18 cells yield 213 columns, 59 body rows and the footer on row 60. The three spare rightmost pixels on each row retain the background. The corrected screen has 27,961 white pixels and 2,045,639 #050C16 background pixels, including the intact right margin. The footer has 191 white pixels. Digital sRGB relative luminance contrast is 19.61 to 1.

## Captures Q35 à ouvrir à 100 % · Open Q35 captures at 100%

| Cas / Case | Précédent / Previous | Candidat / Candidate |
|---|---|---|
| HHDM corrigé, Full HD / Corrected loader | [213 × 60](../v025-bar-inactives/hhdm-corrigee.png) | [213 × 60](hhdm-corrigee.png) |
| Témoin R02 Missing, Full HD / Fault control | [Témoin précédent / Previous control](../v025-bar-inactives/hhdm-ancienne.png) | [Refus lisible / Readable denial](hhdm-ancienne.png) |
| 1 024 × 768 | [Référence / Reference](../v025-bar-inactives/hhdm-compacte.png) | [Compact](hhdm-compacte.png) |
| Choix automatique du framebuffer / Automatic framebuffer | [STANDARD](../v025-bar-inactives/standard.png) | [STANDARD](standard.png) · [QR](qr.png) |

Les témoins HHDM imposent le mode vidéo et utilisent le même ELF candidat avec leurs variantes de chargeur. L'image de livraison laisse le choix automatique. L'oracle [R02](../../../boot/preparation-a8/verifier_hhdm.py) reconstruit les pixels attendus du refus précoce. Le [lecteur du rapport](../../../boot/preparation-a8/pixels_regression.py) compare le tracé des pages terminales au journal, y compris le pied. Le décodage optique QR vérifie séparément les octets du rapport. Le journal reste borné et signale un dépassement. La pagination s'ajuste à la grille. Aucun redimensionnement fractionnaire ni découpe de la dernière cellule.

The HHDM controls request their video modes and use the same candidate ELF with loader variants. The shipped image selects the mode automatically. The early R02 oracle reconstructs expected failure pixels. The report reader compares terminal page text and footer with the log. Optical QR reconstruction checks report bytes separately. The bounded log signals overflow. Pagination follows the grid. No fractional scaling or clipped final cell.

## Tests du répertoire de 195 glyphes · Host tests of all 195 glyphs

| Résolution / Resolution | Dessin × facteur entier / Bitmap × integer scale | Cellule / Cell | Grille avec pied / Grid including footer |
|---|---|---|---|
| 1280 × 720 | 8 × 16 × 1 | 9 × 18 | 142 × 40 |
| 1920 × 1080 | 8 × 16 × 1 | 9 × 18 | 213 × 60 |
| 1920 × 1200 | 10 × 20 × 1 | 11 × 22 | 174 × 54 |
| 2560 × 1440 | 12 × 24 × 1 | 13 × 26 | 196 × 55 |
| 3840 × 2160 | 9 × 18 × 2 | 20 × 40 | 192 × 54 |

Le choix intermédiaire revient à 8 × 16 quand le 9 × 18 non agrandi laisserait moins de 60 lignes. Les autres tailles conservent les matrices entières. Les hôtes Darwin vérifient aussi accents, marges, sentinelles, retour à la ligne, défilement, curseur et pagination. La lisibilité à distance et sur photographie reste à valider sur les deux dalles.

The intermediate case selects 8 × 16 when unscaled 9 × 18 would leave fewer than 60 rows. Other sizes retain whole bitmaps. Darwin tests also check accents, margins, sentinels, wrapping, scrolling, cursor and pagination. Viewing distance and photographic readability remain to be assessed on both panels.
