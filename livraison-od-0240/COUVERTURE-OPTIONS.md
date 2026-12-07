# OD — liaison explicite des options aux tests

Les identifiants ci-dessous renvoient à `results.json` dans `od-options-1796667853540578000`. Le manifeste [couverture-options.json](couverture-options.json) donne les SHA, le binaire, les cas détaillés et les liaisons aux 1 621 comparaisons de base. Les options viennent des sources et du manuel GNU examinés ; ce tableau relie leurs exigences aux observations. Une liste de cas n’est pas une preuve mathématique de tous les octets possibles.

| Option | Cas positifs | Combinaisons | Cas négatifs |
|---|---|---|---|
| `-a` | [0] | [1, 60] | [2] |
| `-B` | [3] | [4, 60] | [5] |
| `-b` | [6] | [7, 60] | [8] |
| `-c` | [9] | [10, 60] | [11] |
| `-D` | [12] | [13, 60] | [14] |
| `-d` | [15] | [16, 60] | [17] |
| `-e` | [18] | [19, 60] | [20] |
| `-F` | [21] | [22, 60] | [23] |
| `-f` | [24] | [25, 60] | [26] |
| `-H` | [27] | [28, 60] | [29] |
| `-h` | [30] | [31, 60] | [32] |
| `-I` | [33] | [34, 60] | [35] |
| `-i` | [36] | [37, 60] | [38] |
| `-L` | [39] | [40, 60] | [41] |
| `-l` | [42] | [43, 60] | [44] |
| `-o` | [45] | [46, 60] | [47] |
| `-s` | [48] | [49, 60] | [50] |
| `-O` | [51] | [52, 60] | [53] |
| `-X` | [54] | [55, 60] | [56] |
| `-x` | [57] | [58, 60] | [59] |
| `-A / --address-radix` | [61] | [63] | [62] |
| `-j / --skip-bytes` | [64] | [66] | [65] |
| `-N / --read-bytes` | [67] | [69] | [68] |
| `-t / --format` | [70] | [72] | [71] |
| `-S / --strings` | [73] | [] | [74] |
| `-w / --width` | [75] | [] | [76] |
| `--endian` | [77] | [79] | [78] |
| `-v / --output-duplicates` | [84] | [] | [80] |
| `--traditional` | [85] | [] | [81] |
| `--help` | E/S [96, 97, 98, 99, 100] | [] | [82] |
| `--version` | E/S [101, 102, 103, 104] | [] | [83] |

Les alias sans argument sont testés seuls, cumulés et dans un groupe contenant une option inconnue. Les paramètres numériques ont aussi des cas de zéro, signe, suffixe, débordement et EOF dans le différentiel de base. Les options sans paramètre refusent `=1`. Les identités --help/--version et leurs langues sont contrôlées séparément des sorties GNU. Les erreurs E/S injectées et les divergences GNU documentées figurent dans les suites dédiées ; elles ne sont pas renommées en réussites.
