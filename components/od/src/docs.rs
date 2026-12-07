//! Texte original MIT, distinct de l’aide GNU.
pub fn help(fr: bool) -> &'static str {
    if fr {
        r#"Usage : od [OPTION]... [FICHIER]...
        od [OPTION]... [FICHIER] [[+]DÉCALAGE[.][b]]
        od --traditional [OPTION]... [FICHIER] [DÉCALAGE [ÉTIQUETTE]]

Afficher les octets de fichiers concaténés. Sans fichier, ou avec -, lire stdin.
Les adresses sont octales et les valeurs sont des mots octaux de deux octets
par défaut. Les lignes identiques consécutives sont remplacées par *.

  -A, --address-radix=BASE     Adresse : d décimal, o octal, x hexadécimal, n aucune
  -j, --skip-bytes=N          Ignorer N octets au début de l’entrée concaténée
  -N, --read-bytes=N          Convertir au plus N octets après le saut
  -t, --format=TYPE           Ajouter un ou plusieurs formats
  -v, --output-duplicates     Afficher aussi les lignes répétées
  -S N, --strings[=N]         Chaînes imprimables terminées par NUL (défaut long : 3)
  -w[N], --width[=N]          Octets par ligne (défaut sans valeur : 32)
      --endian=big|little     Ordre des octets des valeurs numériques
      --traditional          Accepter les offsets et étiquettes historiques
      --help                 Afficher cette aide
      --version              Afficher la version et la licence NovaOS

Formats : a noms ASCII, c caractères, d entiers signés, u entiers non signés,
o octal, x hexadécimal, f flottants. d/o/u/x acceptent une taille en octets
ou C/S/I/L. f accepte 2/4/8 ou H/B/F/D/L sur macOS ARM64. Le suffixe z ajoute
une colonne de caractères. Les formats successifs s’accumulent.
Raccourcis : -a -b -c -d -f -i -l -o -s -x.
Alias historiques : -B=o2, -D=u4, -e/-F=fD, -H/-X=x4,
-I/-L=dL, -O=o4, -h=x2.
Quantités : préfixe 0x hexadécimal ; b=512, K=1024, KB=1000, KiB=1024 ;
les puissances suivantes sont M/G/T/P/E/Z/Y/R/Q, sous réserve de débordement.
Offsets historiques : octal, point final pour décimal, b pour blocs de 512.

Version de développement : la qualification exhaustive demeure incomplète.
"#
    } else {
        r#"Usage: od [OPTION]... [FILE]...
       od [OPTION]... [FILE] [[+]OFFSET[.][b]]
       od --traditional [OPTION]... [FILE] [OFFSET [LABEL]]

Display bytes from concatenated inputs. No file, or -, selects standard input.
The default layout uses octal addresses and two-byte octal values.
Consecutive identical rows are represented by * unless -v is supplied.

  -A, --address-radix=BASE     Address base: d decimal, o octal, x hexadecimal, n none
  -j, --skip-bytes=N          Skip N bytes across the combined inputs
  -N, --read-bytes=N          Convert at most N bytes after skipping
  -t, --format=TYPE           Append one or more output formats
  -v, --output-duplicates     Keep repeated rows
  -S N, --strings[=N]         NUL-terminated printable strings (long default: 3)
  -w[N], --width[=N]          Bytes per row (32 when no value is attached)
      --endian=big|little     Numeric byte order
      --traditional          Enable historical offsets and labels
      --help                 Display this help
      --version              Display the NovaOS version and license

Types: a ASCII names, c characters, d signed integers, u unsigned integers,
o octal, x hexadecimal, f floating-point values. Integer sizes accept byte
counts or C/S/I/L. Floating sizes on macOS ARM64: 2/4/8 or H/B/F/D/L.
Append z to include a character column. Multiple formats accumulate.
Shortcuts: -a -b -c -d -f -i -l -o -s -x.
Historical aliases: -B=o2, -D=u4, -e/-F=fD, -H/-X=x4,
-I/-L=dL, -O=o4, -h=x2.
Quantities accept 0x hexadecimal and b=512, K=1024, KB=1000, KiB=1024;
further powers use M/G/T/P/E/Z/Y/R/Q and are checked for overflow.
Historical offsets are octal; a trailing dot selects decimal, b scales by 512.

Development build: exhaustive qualification remains incomplete.
"#
    }
}

pub fn version(fr: bool) -> &'static str {
    if fr {
        "od (NovaOS) 0.24.0\nLicence MIT. Auteur : contributeurs NovaOS.\n"
    } else {
        "od (NovaOS) 0.24.0\nMIT License. Written by NovaOS contributors.\n"
    }
}
