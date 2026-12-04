# Console Spleen · Comparaison / Comparison

[Rapport](README.md) · [Report](README.en.md) · [Notice et licence / License](../../../licenses/Spleen.txt)

**Full HD** · 41 → 49 lignes, dont 40 → 48 lignes de texte hors pied de page. Les glyphes perdent 16,7 % sur chaque axe. La hauteur de cellule baisse de 15,4 %. Ouvrir les PNG à 100 % pour examiner les pixels.

**Full HD** · 41 → 49 rows, including 40 → 48 text rows above the footer. Glyphs shrink by 16.7% on both axes. Cell height falls by 15.4%. Open the PNG files at 100% to inspect the pixels.

| Avant / Before · dce5dc0e | Après / After · 37432fca |
|---|---|
| [![Full HD initial](../v025-bar-vtd-natif/hhdm-corrigee.png)](../v025-bar-vtd-natif/hhdm-corrigee.png) | [![Full HD compact](hhdm-corrigee.png)](hhdm-corrigee.png) |
| [![R02 initial](../v025-bar-vtd-natif/hhdm-ancienne.png)](../v025-bar-vtd-natif/hhdm-ancienne.png) | [![R02 compact](hhdm-ancienne.png)](hhdm-ancienne.png) |

Ces quatre captures proviennent des témoins Q35 HHDM avec résolution imposée. Chaque colonne emploie le noyau de la livraison correspondante. Le chargeur de contre-épreuve provoque volontairement le refus de la deuxième ligne. La sélection de résolution de l'image livrée reste automatique.

These four captures come from Q35 HHDM controls with a requested display mode. Each column uses the corresponding delivery kernel. The control loader intentionally triggers the refusal in the second row. The delivered image still selects resolution automatically.

| Pixels | Glyphe avant / Previous glyph | Cellule / Cell | Colonnes × lignes / Grid | Glyphe actuel / New glyph | Cellule / Cell | Colonnes × lignes / Grid | Preuve / Evidence |
|---|---|---|---|---|---|---|---|
| 640 × 480 | 8×16 | 9×18 | 71×26 | 8×16 | 9×18 | 71×26 | Hôte / host |
| 1024 × 768 | 8×16 | 9×18 | 113×42 | 8×16 | 9×18 | 113×42 | [Q35 avant](../v025-bar-vtd-natif/hhdm-compacte.png) · [après](hhdm-compacte.png) |
| 1280 × 720 | 8×16 | 9×18 | 142×40 | 8×16 | 9×18 | 142×40 | Hôte / host |
| 1920 × 1080 | 12×24 | 13×26 | 147×41 | 10×20 | 11×22 | 174×49 | Q35 + hôte / host |
| 2048 × 2048 | 16×32 | 18×36 | 113×56 | 12×24 | 13×26 | 157×78 | [Q35 avant](../v025-bar-vtd-natif/standard.png) · [après](standard.png) |
| 2560 × 1440 | 16×32 | 18×36 | 142×40 | 12×24 | 13×26 | 196×55 | Hôte / host |
| 3840 × 2160 | 24×48 | 26×52 | 147×41 | 20×40 | 22×44 | 174×49 | Hôte / host |

La grille compte la ligne de verdict. Les matrices discrètes imposent parfois un écart à la cible. Le minimum reste 8×16. À 1440 lignes et en mode carré, la hauteur du glyphe diminue de 25 %. Le [moteur commun](../../../kernel/src/hardware/framebuffer/font.rs) choisit la plus grande taille entière compatible avec les seuils d'espace, privilégie le dessin le plus détaillé à égalité et conserve le rapport 1:2. La [variante 10×20](../../../kernel/src/hardware/framebuffer/compacte.py) est une adaptation NovaOS de Spleen sous la même licence. Le générateur ajuste les fûts, diagonales, signes et accents hors du noyau. Les 195 matrices sont embarquées en un bit par pixel, avec remplissage d'octet. Le fichier supplémentaire représente 7 800 octets. Aucune interpolation au rendu. Blanc sur RVB (5,12,22), séparation et bande de curseur conservées.

Les [tests](../../../tests/console_rapport/tests.rs) vérifient les lignes repliées, le retour de page, le défilement, le curseur, les sentinelles de mémoire et le signalement explicite d'un journal plein. La taille du journal reste bornée. Le changement de grille n'enlève aucun champ. La dernière page et le verdict restent accessibles dans ce modèle. La comparaison optique reconstruit les pixels depuis la série et les matrices. Le refus précoce utilise aussi un texte attendu indépendant. La lisibilité sur dalle physique et la photographie restent à confirmer.

The grid includes the verdict row. Discrete sizes sometimes miss the target. The smallest strike stays 8×16. At 1440 lines and in square mode glyph height drops by 25%. The [shared renderer](../../../kernel/src/hardware/framebuffer/font.rs) selects the largest integral size meeting the space thresholds, favors the more detailed drawing on ties and preserves the 1:2 aspect ratio. The [10×20 strike](../../../kernel/src/hardware/framebuffer/compacte.py) is a local NovaOS adaptation under the Spleen license. Its generator adjusts stems, diagonals, punctuation and accents offline. All 195 glyphs are stored as byte-padded one-bit rows. The extra file is 7,800 bytes. Rendering uses no interpolation. White on RGB (5,12,22), spacing and the caret band remain.

[Tests](../../../tests/console_rapport/tests.rs) cover wrapping, previous page, scrolling, cursor, guard pixels and explicit journal exhaustion. The journal remains bounded. The grid change removes no fields. The last page and verdict remain available in this model. Optical comparison reconstructs pixels from serial output and bitmaps. The early refusal also uses independent expected text. Physical panel and camera readability remain to be confirmed.
