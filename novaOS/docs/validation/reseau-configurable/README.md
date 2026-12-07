# Qualification du réseau IPv4/IPv6 configurable

Le 30 novembre 2026, le service utilisateur et la commande `netctl` ont été exercés sur Q35 x86_64 et ArmVirt AArch64. La base TCP intégrée est `396b6ae51be8f6557d9b080a284404fd081cbac6`. Chaque résultat identifie l’ELF exécuté. Les entrées du dossier couvrent le candidat de la branche `codex/reseau-configurable`. [English](README.en.md) · [Manuel et contrats FR](../../architecture-ethernet/reseau-configurable.md) · [Mesures par scénario](resultats.json)

## Ce qui a été exécuté

| Scénario | Observations sur chacune des deux architectures |
|---|---|
| `config4`, `config6` | Deux processus applicatifs possèdent chacun leurs canaux vers le même service. Le client Rust et le serveur C++ avec appels C11 utilisent TCP et UDP simultanément. Les rôles TCP directs IPv4/IPv6 sont inversés entre les deux essais. Chaque démarrage contient aussi deux connexions TCP sortantes et des datagrammes IPv4 et IPv6 derrière la passerelle. |
| Attribution et retrait | Une liaison au port zéro rend un port délégué. Dix-sept réservations et fermetures TCP avant exposition font réutiliser un port dans la plage de seize. La révocation des deux capacités du processus B laisse progresser le transfert de A. Les appels de configuration sans droit et un commit avec socket vivante sont refusés. |
| `config-shell` | Onze commandes saisies dans le véritable `nsh`, dont changement d’adresse dans chaque famille, installation et suppression de routes, aide et version. Le second processus dispose seulement du droit d’observation. Le lien reste silencieux. |
| `config-shell-fr` | Le même ELF, sans reconstruction, exécute un autre fichier de douze commandes. Le manuel s’affiche en français. L’adresse incorrecte rend le statut 3 et la passerelle non déléguée le statut 5. La génération reste à 1 après les refus. Deux changements admis la font passer à 3. |
| `config-shell-icmp` | Sur ce même ELF, après confirmation des deux changements d’adresse par `netctl show`, le pair émet quatre Echo. Les deux adresses nouvellement choisies répondent. Les deux anciennes restent silencieuses. Les quatre requêtes et les deux réponses sont conservées en PCAP. |
| `reseau`, `udp`, `tcp4`, `historique-88b5` | Les captures des profils historiques sont relues avec leurs oracles respectifs. Le cas double pile couvre Echo, ARP, NDP et les rejets. Le cas Ethernet historique conserve son filtre. |

Au total, **18 démarrages QEMU** et **38 tests hôtes sur chacune des deux ISA Darwin**. Les suites hôtes couvrent le contrôle de configuration (8), les datagrammes (9), les flux (14) et le socle IP (7). Deux autorités concurrentes sont exercées dans le test de génération côté hôte. Les profils invités attribuent le droit de configuration à un seul titulaire.

## Mesures et confinement

Dans chaque démarrage de données, le premier lien porte 226 trames et le second 24. L’oracle indépendant rapproche adresses MAC, séquences TCP, contenu des datagrammes, checksums et décrément du TTL ou Hop Limit entre les deux PCAP. Le pair aval tourne dans son propre processus sur une seconde liaison Unix privée. `tcpdump` relit les huit captures de routage. Il relève la mauvaise somme de contrôle injectée dans chaque capture amont et aucune en aval. [Oracle des captures](../../../tests/ethernet_v1/relire_config.py) · [Archives](preuves.tar.gz)

| Invité | Profil | RTT UDP direct (µs) | RTT UDP routé (µs) | Requêtes applicatives | Mémoire des sessions (octets) |
|---|---|---:|---:|---:|---:|
| Q35 x86_64 | `config4` | 67–120 | 109–186 | 370 | 14 760 |
| Q35 x86_64 | `config6` | 74–112 | 110–171 | 370 | 14 760 |
| ArmVirt AArch64 | `config4` | 64–122 | 127–164 | 370 | 14 760 |
| ArmVirt AArch64 | `config6` | 63–98 | 130–163 | 370 | 14 760 |

Les RTT UDP sont mesurés sur le lien du pair pour six transactions par démarrage. Les compteurs IPC détaillent séparément SEND, RECEIVE, PUT, TAKE, FEATURES et les autres appels par acteur. Les mêmes interactions sont observées à plusieurs frontières. La mémoire indiquée couvre les objets du service dédiés aux sessions et à leur configuration. Les manifestes de construction donnent aussi les tailles des segments ELF et les pages de chaque application.

Sous Q35, le témoin SATA conserve la même empreinte, avec zéro lecture et zéro écriture. La trace VT-d vérifie les feuilles directionnelles pendant le trafic, la fin du bus mastering et le retrait avec racine vide. Sous ArmVirt, le volume de démarrage est relu à l’identique. Les lectures du démarrage sont comptées et les écritures sont nulles. Les pages RX encore incertaines restent en quarantaine. Les huit crédits Ethernet sont rendus dans chaque essai de données. A8 reste fermé.

## Relire ou reproduire

À la racine du dépôt, la première commande vérifie hors ligne le manifeste, les membres d’archive, les captures, les séquences de console, les résultats hôtes et les sources. Elle nécessite Python et tcpdump. La seconde rejoue les qualifications dans un répertoire temporaire privé de `OS-build` et écrit dans une destination neuve.

```sh
python3 -B novaOS/tests/ethernet_v1/preuves_config.py --sources --tcpdump
sh novaOS/tests/ethernet_v1/reproduire_config.sh ../OS-build/preuves-reseau-configurable
```

La reproduction complète utilise Darwin ARM64 avec Rosetta, Rust stable et les deux cibles NovaOS, Clang, QEMU, les témoins et chargeurs existants dans `OS-worktrees`. Chaque invité acquiert le verrou commun. Les paramètres, versions de compilateur et empreintes du noyau, du service et des applications figurent dans chaque `construction.json`. L’entropie TCP et les horodatages sont propres à chaque démarrage. [Empreintes SHA-256](SHA256SUMS) · [SDK source et instructions de compilation autonome](sdk-source.tar.gz)

Pour saisir votre propre séquence, fournir à `qualifier_ipv4.py` un répertoire de sortie neuf sous `OS-build`, `--arch q35` ou `--arch arm`, `--cas config-shell` et `--commandes FICHIER`. Le fichier contient des commandes ASCII de laboratoire, une par ligne, avec `exit` à la fin. `--elf-qualifie CHEMIN/observation/novaos.elf` réutilise un binaire précédemment vérifié avec son manifeste voisin. La transcription de cette console de test est conservée. [Exemple français](../../../tests/ethernet_v1/commandes_config_fr.txt)

## Portée

La délégation de laboratoire comprend une interface VirtIO-net, deux titulaires, un voisin direct, une passerelle et un hôte aval. La plage 49152–49167 appartient au profil du banc. Les bornes de l’allocateur sont des paramètres. La configuration est volatile. L’intégration dans `main` attend la validation MOE.
