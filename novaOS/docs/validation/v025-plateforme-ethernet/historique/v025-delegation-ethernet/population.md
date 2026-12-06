> [Original / original](https://github.com/NaviStorm/NovaOS/blob/4489e7b1ba67b9b61fd5ced264c0ab71a651b5c4/novaOS/docs/validation/v025-delegation-ethernet/population.md). Archive documentaire. Commandes, empreintes et résultats se rapportent au dépôt source. Documentation snapshot. Commands, checksums and results refer to the source tree. A8 fermé / closed.

# Observations par fonction · Observations by function

Mots de 32 bits disponibles depuis +00 dans le QR antérieur, sur les 16 premiers. Les titres mémoire EFI donnent l’indice de requête, la base et la longueur en hexadécimal. Un tiret indique une donnée absente de la collecte. Les ressources Windows restent séparées.

Count of available 32-bit words from +00 in the earlier QR, out of the first 16. EFI memory records list the query index, base and length in hex. A dash means no record in the collection. Windows resources are kept separate.

## MSI

| BDF | VID:DID | Classe + rév. / Class + rev. | QR | EFI | Windows MMIO / ports |
|---|---|---|---:|---|---|
| 0000:00:00.0 | 8086:1910 | 06000007 | 16 | – | 0 / 0 |
| 0000:00:01.0 | 8086:1901 | 06040007 | 16 | – | 2 / 1 |
| 0000:00:02.0 | 8086:191b | 03000006 | 16 | 0=dd000000+1000000, 1=b0000000+10000000 | 2 / 1 |
| 0000:00:14.0 | 8086:a12f | 0c033031 | 16 | 0=df310000+10000 | 1 / 0 |
| 0000:00:14.2 | 8086:a131 | 11800031 | 16 | 0=df32e000+1000 | 1 / 0 |
| 0000:00:16.0 | 8086:a13a | 07800031 | 16 | 0=df32d000+1000 | 1 / 0 |
| 0000:00:17.0 | 8086:a103 | 01060131 | 16 | 0=df328000+2000, 1=df32c000+1000, 5=df32b000+1000 | 3 / 3 |
| 0000:00:1c.0 | 8086:a110 | 060400f1 | 16 | – | 1 / 0 |
| 0000:00:1c.3 | 8086:a113 | 060400f1 | 4 | – | 1 / 1 |
| 0000:00:1f.0 | 8086:a14e | 06010031 | 0 | – | 0 / 2 |
| 0000:00:1f.2 | 8086:a121 | 05800031 | 0 | – | 0 / 0 |
| 0000:00:1f.3 | 8086:a170 | 04030031 | 0 | – | 2 / 0 |
| 0000:00:1f.4 | 8086:a123 | 0c050031 | 0 | – | 1 / 1 |
| 0000:01:00.0 | 10de:139b | 030200a2 | 16 | 0=de000000+1000000, 1=c0000000+10000000, 2=d0000000+2000000 | 3 / 0 |
| 0000:02:00.0 | 8086:3165 | 02800081 | 16 | 0=df200000+2000 | 1 / 0 |
| 0000:03:00.0 | 1969:e0a1 | 02000010 | 0 | – | 1 / 1 |

## DYNABOOK

| BDF | VID:DID | Classe + rév. / Class + rev. | QR | EFI | Windows MMIO / ports |
|---|---|---|---:|---|---|
| 0000:00:00.0 | 8086:9a14 | 06000001 | 16 | – | 0 / 0 |
| 0000:00:02.0 | 8086:9a49 | 03000001 | 16 | 0=603c000000+1000000, 1=4000000000+2000000000 | 2 / 1 |
| 0000:00:07.0 | 8086:9a23 | 06040001 | 16 | – | 2 / 0 |
| 0000:00:07.1 | 8086:9a25 | 06040001 | 16 | – | 2 / 0 |
| 0000:00:0d.0 | 8086:9a13 | 0c033001 | 16 | 0=603d150000+10000 | 1 / 0 |
| 0000:00:0d.2 | 8086:9a1b | 0c034001 | 16 | 0=603d100000+40000, 1=603d171000+1000 | 2 / 0 |
| 0000:00:14.0 | 8086:a0ed | 0c033020 | 16 | 0=603d140000+10000 | 1 / 0 |
| 0000:00:14.2 | 8086:a0ef | 05000020 | 16 | 0=603d168000+4000, 1=603d170000+1000 | 0 / 0 |
| 0000:00:14.3 | 8086:a0f0 | 02800020 | 16 | 0=603d164000+4000 | 1 / 0 |
| 0000:00:15.0 | 8086:a0e8 | 0c800020 | 16 | 0=603d16f000+1000 | 1 / 0 |
| 0000:00:15.2 | 8086:a0ea | 0c800020 | 16 | 0=603d16e000+1000 | 1 / 0 |
| 0000:00:16.0 | 8086:a0e0 | 07800020 | 16 | 0=603d16d000+1000 | 1 / 0 |
| 0000:00:1c.0 | 8086:a0bf | 06040020 | 16 | – | 1 / 0 |
| 0000:00:1d.0 | 8086:a0b0 | 06040020 | 16 | – | 1 / 0 |
| 0000:00:1f.0 | 8086:a082 | 06010020 | 5 | – | 0 / 0 |
| 0000:00:1f.3 | 8086:a0c8 | 04010020 | 0 | – | 2 / 0 |
| 0000:00:1f.4 | 8086:a0a3 | 0c050020 | 0 | – | 1 / 1 |
| 0000:00:1f.5 | 8086:a0a4 | 0c800020 | 0 | – | 1 / 0 |
| 0000:00:1f.6 | 8086:15fc | 02000020 | 0 | – | 1 / 0 |
| 0000:57:00.0 | 10ec:522a | ff000001 | 16 | 0=84300000+1000 | 1 / 0 |
| 0000:58:00.0 | 1e0f:0001 | 01080200 | 16 | 0=84200000+4000 | 1 / 0 |

## Complément physique / Physical supplement · bbc3949a

Seuls ces champs proviennent de la campagne bbc3949a. Les corps VC et leurs successeurs restent simulés dans le rejeu.

Only these fields come from the bbc3949a campaign. VC bodies and their successors are simulated during replay.

```text
# SHA-256 bbc3949a1d737a494e2404e037a4f2a96656c1c4b0f7627ff274ecb54e1969e7
# MOA · STANDARD + QR · hex. Seuls ces champs sont observés sur ce candidat.
# vc BDF déplacement en-tête
vc 0000:00:01.0 100 14010002
vc 0000:58:00.0 150 26010002
# exclusion BDF identité commande bas haut base_EFI octets
exclusion 0000:00:15.0 a0e88086 0004 00000004 00000000 603d16f000 1000
exclusion 0000:00:15.2 a0ea8086 0004 00000004 00000000 603d16e000 1000
```

## Observations MOA / Owner observations · fab25cc7

Les identités antérieures sont recoupées par fonction. Les retraits comptent des mappings temporaires, sans droit DMA.
Earlier identities are matched by function. Removal counts refer to temporary mappings and confer no DMA permission.

```text
# Image fab25cc799538383d247565a44d93d64ce562435a12bf805c097ec2265d23c43
# Transcription MOA, deux écrans par machine. Mode de chaque photo non communiqué.
# MOA transcript, two screens per machine. Per-photo menu selection not reported.
# IMG pair | BDF | position | header | next DWORD | verified | uncertain | drivers | DRHD | refusal
5681/5682 0000:01:00.0 600 9001000b 02410001 247 0 0 0/2 VSEC 000b | profil constructeur inconnu
5679/5680 0000:00:07.0 a00 0001001d 00000020 55 0 0 0/4 DPC | journal RP non borne
# MSI 10de:139b A2. Dynabook 8086:9a23 rev 01 from the earlier PCI/QR inventory.
# PCIe flags, paths to these headers, all bodies and simulated VT-d replies are NOT observations.
```
