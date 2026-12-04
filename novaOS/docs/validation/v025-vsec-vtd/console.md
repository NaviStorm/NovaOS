# Spleen · Trois générations / Three generations

[Rapport](README.md) · [Report](README.en.md) · [Licence](../../../licenses/Spleen.txt)

Ouvrir les PNG originaux à 100 %. Les trois premières lignes viennent des témoins HHDM de chaque génération sous Q35. La deuxième montre le refus attendu avec le calcul historique. La dernière montre le démarrage STANDARD sur le candidat de chaque génération. La taille des vignettes dépend du lecteur.

Open the original PNGs at 100%. The first three rows are the corresponding Q35 HHDM controls for each generation. The second shows the expected failure with the historical calculation. The last shows STANDARD on each candidate. Thumbnail scaling depends on the viewer.

| Initiale / Original · dce5dc0e | Compacte / Compact · 37432fca | Fine / Fine · 9ea4c34f |
|---|---|---|
| [![Full HD · 1](../v025-bar-vtd-natif/hhdm-corrigee.png)](../v025-bar-vtd-natif/hhdm-corrigee.png) | [![Full HD · 2](../v025-sriov-vtd/hhdm-corrigee.png)](../v025-sriov-vtd/hhdm-corrigee.png) | [![Full HD · 3](hhdm-corrigee.png)](hhdm-corrigee.png) |
| [![R02 Full HD · 1](../v025-bar-vtd-natif/hhdm-ancienne.png)](../v025-bar-vtd-natif/hhdm-ancienne.png) | [![R02 Full HD · 2](../v025-sriov-vtd/hhdm-ancienne.png)](../v025-sriov-vtd/hhdm-ancienne.png) | [![R02 Full HD · 3](hhdm-ancienne.png)](hhdm-ancienne.png) |
| [![1024 × 768 · 1](../v025-bar-vtd-natif/hhdm-compacte.png)](../v025-bar-vtd-natif/hhdm-compacte.png) | [![1024 × 768 · 2](../v025-sriov-vtd/hhdm-compacte.png)](../v025-sriov-vtd/hhdm-compacte.png) | [![1024 × 768 · 3](hhdm-compacte.png)](hhdm-compacte.png) |
| [![STANDARD 2048 × 2048 · 1](../v025-bar-vtd-natif/standard.png)](../v025-bar-vtd-natif/standard.png) | [![STANDARD 2048 × 2048 · 2](../v025-sriov-vtd/standard.png)](../v025-sriov-vtd/standard.png) | [![STANDARD 2048 × 2048 · 3](standard.png)](standard.png) |

| Écran / Display | Colonnes × lignes / Grid 1 | 2 | 3 | Glyphe et cellule / Glyph and cell 3 |
|---|---|---|---|---|
| 640 × 480 | 71×26 | 71×26 | 71×26 | 8×16 · 9×18 |
| 1024 × 768 | 113×42 | 113×42 | 113×42 | 8×16 · 9×18 |
| 1280 × 720 | 142×40 | 142×40 | 142×40 | 8×16 · 9×18 |
| **1920 × 1080** | **147×41** | **174×49** | **192×54** | **9×18 · 10×20** |
| 1920 × 1200 | 147×46 | 174×54 | 174×54 | 10×20 · 11×22 |
| 2048 × 2048 | 113×56 | 157×78 | 186×93 | 10×20 · 11×22 |
| 2560 × 1440 | 142×40 | 196×55 | 196×55 | 12×24 · 13×26 |
| 3840 × 2160 | 147×41 | 174×49 | 192×54 | 18×36 · 20×40 |

## Français

En Full HD les glyphes passent de 12×24 à 10×20 puis 9×18, les cellules de 13×26 à 11×22 puis 10×20. La grille finale réserve une ligne au verdict, soit 53 autres lignes. La largeur et la hauteur diminuent chacune de 10 % par rapport au dessin compact. Le [moteur commun](../../../kernel/src/hardware/framebuffer/font.rs) choisit le plus grand dessin entier laissant au moins 160 colonnes et 54 lignes lorsque possible, avec repli 8×16. La résolution reste celle du framebuffer. Le [générateur](../../../kernel/src/hardware/framebuffer/fine.py) retire une colonne vide et deux rangées en préservant les fûts du 10×20. Il corrige notamment la ponctuation, les diagonales et le rond de Å. Contraste conservé, aucun lissage, aucune interpolation. À haute résolution les répétitions sont entières sur les deux axes.

La table donne les géométries calculées. Les images ci-dessus identifient les résolutions effectivement capturées. Les [tests hôtes](../../../tests/console_rapport/tests.rs) comparent les pixels des 195 caractères, accents compris, contrôlent les sentinelles, les retours, le défilement, la pagination, le signalement d'un journal plein et le curseur. Le premier contrôle du curseur attendait encore 11 pixels à 1080 lignes. Il vérifie désormais 10 ici et 11 à 1200 lignes. Les deux espaces partagent le seul dessin vide. Le fichier de 7 020 octets est reproductible. Lecture sur les dalles physiques à confirmer.

## English

At Full HD the glyphs progress from 12×24 to 10×20 to 9×18, and cells from 13×26 to 11×22 to 10×20. One final row is reserved for the verdict, leaving 53 other rows. Each glyph dimension falls 10% from the compact design. The linked shared renderer selects the largest integer drawing leaving 160 columns and 54 rows when possible, falling back to 8×16. Framebuffer resolution stays unchanged. The generator removes one empty column and two rows while preserving stems, with corrections including punctuation, diagonals and the ring on Å. Contrast is preserved without smoothing or interpolation. Larger displays use integer replication on both axes.

The table gives calculated geometry. The images identify actual captures. The linked host tests compare pixels for all 195 characters including accents and check sentinels, wrapping, scrolling, pagination, full-log indication and cursor placement. The initial cursor check still expected 11 pixels at 1080 lines. It now checks 10 there and 11 at 1200 lines. Only the two spaces share a blank glyph. The 7,020-byte file is reproducible. Physical panel legibility remains to be confirmed.
